"""Airfoil viewer & editor — coordinate plot, curve fitting, UIUC library."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os
import sys

from src.airfoil_importer import _read_raw, detect_columns
from src.spline_utils import resample_curve

DISPLAY_CURVE_PTS = 500
UIUC_DIR_EXTERNAL = r"D:\WorkFile\coord_seligFmt"


def _get_uiuc_dir():
    base = getattr(sys, "_MEIPASS", "")
    bundled = os.path.join(base, "coord_seligFmt")
    if os.path.isdir(bundled):
        return bundled
    if os.path.isdir(UIUC_DIR_EXTERNAL):
        return UIUC_DIR_EXTERNAL
    return None


def _load_uiuc_list():
    d = _get_uiuc_dir()
    if not d:
        return []
    return sorted(f for f in os.listdir(d) if f.lower().endswith(".dat"))


def _parse_2d_points(raw_rows):
    pts = []
    for parts in raw_rows:
        try:
            pts.append((float(parts[0]), float(parts[1])))
        except (ValueError, IndexError):
            continue
    return pts


def _warp_parameter(t_values, bias):
    """Warp parameter distribution toward ends (bias>50) or center (bias<50).
    Returns new t values in [0,1] with endpoints preserved exactly."""
    if len(t_values) < 3:
        return list(t_values)
    w = (bias - 50) / 50.0  # -1 .. 1
    if abs(w) < 0.005:
        return list(t_values)
    k = 3.5
    kw = k * w
    n = len(t_values)
    warped = []
    for i, t in enumerate(t_values):
        # f(t) shifts mass toward 0 and 1 when w>0
        tw = t + kw * t * (1 - t) * (2 * t - 1)
        # clamp with padding from exact 0/1 (except endpoints)
        if i == 0:
            tw = 0.0
        elif i == n - 1:
            tw = 1.0
        else:
            tw = max(0.005, min(0.995, tw))
        warped.append(tw)
    # ensure monotonic
    for i in range(1, len(warped)):
        if warped[i] <= warped[i - 1]:
            warped[i] = warped[i - 1] + 1e-6
    # re-normalize back into [0,1]
    lo, hi = warped[0], warped[-1]
    if hi > lo:
        warped = [(x - lo) / (hi - lo) for x in warped]
        warped[0] = 0.0
        warped[-1] = 1.0
    return warped


# ======================================================================
#  AirfoilViewer
# ======================================================================
class AirfoilViewer(tk.Toplevel):
    def __init__(self, parent, dat_path, lang, scale_var,
                 session_state=None, on_select=None):
        super().__init__(parent)
        self.parent_app = parent
        self.lang = lang
        self.on_select = on_select
        self.scale_var = scale_var
        self.session = session_state if session_state is not None else {}

        self.title("Airfoil Editor" if lang == "en" else "翼型编辑器")
        self.geometry("680x800")
        self.minsize(560, 650)

        # --- restore from session, or from file ---
        if self.session and self.session.get("original_pts"):
            self._restore_from_session()
        elif dat_path and os.path.isfile(dat_path):
            self._init_from_file(dat_path)
        else:
            self._init_empty()

        # Canvas state (restore or default)
        self._pan_x = self.session.get("pan_x", 0)
        self._pan_y = self.session.get("pan_y", 0)
        self._zoom = self.session.get("zoom", 1.0)
        self._drag_start = None
        self._anim_id = None

        self._build_ui()
        self._bind_canvas()
        self._update_all_ui()
        self._draw()

    def _init_empty(self):
        self.original_pts = []
        self.current_pts = []
        self.curve_x, self.curve_y = [], []
        self.header = ""
        self.source_path = None
        self.source_filename = ""
        self.bias = 50

    def _init_from_file(self, path):
        """Load data from a file on disk."""
        try:
            header, rows = _read_raw(path)
        except Exception:
            self._init_empty()
            return
        cols = detect_columns(path)
        if cols in (2, 3):
            pts = []
            for parts in rows:
                try:
                    pts.append((float(parts[0]), float(parts[1])))
                except (ValueError, IndexError):
                    continue
        else:
            pts = []
        if len(pts) < 3:
            self._init_empty()
            return
        self.original_pts = pts
        self.current_pts = list(pts)
        self._rebuild_curve()
        self.header = header
        self.source_path = path
        self.source_filename = os.path.basename(path)
        self.bias = 50

    def _restore_from_session(self):
        """Restore full state from session dict after reopen."""
        s = self.session
        self.original_pts = s.get("original_pts", [])
        self.current_pts = s.get("current_pts", [])
        self.curve_x = s.get("curve_x", [])
        self.curve_y = s.get("curve_y", [])
        self.header = s.get("header", "")
        self.source_path = s.get("source_path")
        self.source_filename = s.get("source_filename", "")
        self.bias = s.get("bias", 50)
        if not self.curve_x and self.original_pts:
            self._rebuild_curve()

    def _update_all_ui(self):
        """Sync all UI widgets to current data state."""
        self._fit_count_var.set(str(len(self.current_pts)) if self.current_pts else "")
        self._bias_var.set(self.bias)
        self._update_count_label()
        self._curve_label.configure(text=self.source_filename)

    # ================================================================== #
    #  UI
    # ================================================================== #
    def _build_ui(self):
        L = self.lang

        # Top bar
        top = ttk.Frame(self)
        top.pack(fill="x", padx=8, pady=(8, 4))
        ttk.Button(top, text="Import" if L == "en" else "导入", width=8,
                   command=self._import_menu).pack(side="left", padx=(0, 8))
        ttk.Button(top, text="Clear" if L == "en" else "清除", width=8,
                   command=self._clear).pack(side="left")
        self._curve_label = ttk.Label(top, text="")
        self._curve_label.pack(side="left", padx=12)

        # Canvas
        self.canvas = tk.Canvas(self, bg="#FFFFFF", highlightthickness=1,
                                highlightbackground="#CCCCCC")
        self.canvas.pack(fill="both", expand=True, padx=8, pady=4)

        # Fitting controls
        bot = ttk.LabelFrame(self, text="Curve Fitting" if L == "en" else "曲线拟合",
                             padding=6)
        bot.pack(fill="x", padx=8, pady=4)

        r1 = ttk.Frame(bot)
        r1.pack(fill="x")
        ttk.Label(r1, text="Points:" if L == "en" else "拟合点数：").pack(side="left")
        self._fit_count_var = tk.StringVar(value="")
        self._fit_entry = ttk.Entry(r1, textvariable=self._fit_count_var, width=8)
        self._fit_entry.pack(side="left", padx=5)
        self._fit_entry.bind("<Return>", lambda e: self._apply_fit())
        ttk.Button(r1, text="Apply" if L == "en" else "确认", width=6,
                   command=self._apply_fit).pack(side="left", padx=5)
        self._count_label = ttk.Label(r1, text="")
        self._count_label.pack(side="left", padx=10)

        # Distribution slider
        r2 = ttk.Frame(bot)
        r2.pack(fill="x", pady=(6, 0))
        ttk.Label(r2, text="Distribution:" if L == "en" else "分布：").pack(side="left")
        self._bias_var = tk.IntVar(value=50)
        self._bias_slider = ttk.Scale(
            r2, from_=0, to=100, variable=self._bias_var, orient="horizontal",
            command=lambda v: self._on_bias_change())
        self._bias_slider.pack(side="left", fill="x", expand=True, padx=8)
        ttk.Label(r2, text="LE/TE" if L == "en" else "均匀 ← → 前后缘").pack(side="left")

        # Bottom buttons
        bframe = ttk.Frame(self)
        bframe.pack(fill="x", padx=8, pady=(2, 8))
        ttk.Button(bframe, text="Save As..." if L == "en" else "另存为", width=10,
                   command=self._save_as).pack(side="right", padx=(5, 0))
        ttk.Button(bframe, text="Save" if L == "en" else "保存", width=10,
                   command=self._save_and_close).pack(side="right", padx=5)

    # ================================================================== #
    #  Load / Import (overwrite session)
    # ================================================================== #
    def _load_file(self, path):
        self.session.clear()
        self._init_from_file(path)
        self._update_all_ui()
        self._save_session()
        self._draw()

    def _import_menu(self):
        L = self.lang
        menu = tk.Menu(self, tearoff=0)
        if _load_uiuc_list():
            menu.add_command(
                label="UIUC Airfoils..." if L == "en" else "UIUC翼型…",
                command=self._open_uiuc_search)
        menu.add_command(
            label="External Import..." if L == "en" else "外部导入",
            command=self._external_import)
        menu.post(self.winfo_pointerx(), self.winfo_pointery())

    def _open_uiuc_search(self):
        AirfoilSearchDialog(self, self.lang, self._on_uiuc_select)

    def _on_uiuc_select(self, name):
        d = _get_uiuc_dir()
        if d:
            self._load_file(os.path.join(d, name))
            if self.on_select:
                self.on_select(name, os.path.join(d, name))

    def _external_import(self):
        path = filedialog.askopenfilename(
            title="Select airfoil .dat" if self.lang == "en" else "选择翼型 .dat 文件",
            filetypes=[("DAT files", "*.dat"), ("All files", "*.*")],
        )
        if path:
            self._load_file(path)
            if self.on_select:
                self.on_select(os.path.basename(path), path)

    def _clear(self):
        self._init_empty()
        self.session.clear()
        self._pan_x = self._pan_y = 0
        self._zoom = 1.0
        self.canvas.delete("all")
        self._update_all_ui()
        self._draw()
        if self.on_select:
            self.on_select("", "")

    # ================================================================== #
    #  Curve fitting — bias applied BEFORE resample so all points stay on curve
    # ================================================================== #
    def _rebuild_curve(self):
        if len(self.original_pts) < 2:
            self.curve_x, self.curve_y = [], []
            return
        xs = [p[0] for p in self.original_pts]
        ys = [p[1] for p in self.original_pts]
        self.curve_x, self.curve_y = resample_curve(xs, ys, DISPLAY_CURVE_PTS)

    def _apply_fit(self):
        L = self.lang
        if len(self.original_pts) < 2:
            return
        try:
            n = int(self._fit_count_var.get())
        except ValueError:
            return
        if n < 5:
            messagebox.showwarning(
                "Warning" if L == "en" else "提示",
                "Need at least 5 points." if L == "en" else "至少需要5个点。")
            return

        # 1. Fit a high-res spline from original data
        ox = [p[0] for p in self.original_pts]
        oy = [p[1] for p in self.original_pts]
        hx, hy = resample_curve(ox, oy, 500)

        # 2. Build warped parameter t values according to bias
        t_uni = [i / (n - 1) for i in range(n)]
        bias = self._bias_var.get()
        self.bias = bias
        t_warped = _warp_parameter(t_uni, bias)

        # 3. Sample the dense curve at warped t positions
        new_x, new_y = [], []
        m = len(hx)
        j = 0
        for tw in t_warped:
            # map tw to index in [0, m-1]
            pos = tw * (m - 1)
            idx = int(pos)
            frac = pos - idx
            if idx >= m - 1:
                new_x.append(hx[-1])
                new_y.append(hy[-1])
            else:
                new_x.append(hx[idx] + frac * (hx[idx + 1] - hx[idx]))
                new_y.append(hy[idx] + frac * (hy[idx + 1] - hy[idx]))
        self.current_pts = [(new_x[i], new_y[i]) for i in range(n)]
        self._update_count_label()
        self._draw()

    def _on_bias_change(self):
        if self.current_pts:
            self._apply_fit()

    def _update_count_label(self):
        L = self.lang
        n = len(self.current_pts)
        self._count_label.configure(
            text=f"-> {n} points" if L == "en" else f"→ {n} 个数据点")

    # ================================================================== #
    #  Canvas — stable reset (no flicker)
    # ================================================================== #
    def _draw(self):
        self.canvas.delete("all")
        w = self.canvas.winfo_width()
        h = self.canvas.winfo_height()
        if w < 50 or h < 50:
            return
        if not self.curve_x:
            self._draw_empty_axes(w, h)
            return

        px, py = self._pan_x, self._pan_y
        z = self._zoom
        margin = 0.12
        scale_x = (w * z) / (1.0 * (1 + 2 * margin))
        scale_y = (h * z) / (0.30 * (1 + 2 * margin))
        scale = min(scale_x, scale_y)
        cx, cy = w / 2 + px, h / 2 + py

        def tx(dx, dy):
            return cx + (dx - 0.5) * scale, cy - dy * scale

        # Axes
        self.canvas.create_line(tx(0, 0)[0], cy, tx(1, 0)[0], cy,
                                fill="#AAAAAA", width=1)
        le_x = tx(0, 0)[0]
        self.canvas.create_line(le_x, cy - 0.15 * scale,
                                le_x, cy + 0.15 * scale, fill="#AAAAAA", width=1)
        # Chord line
        self.canvas.create_line(*tx(0, 0), *tx(1, 0),
                                fill="#DDDDDD", width=1, dash=(4, 4))

        # Curve
        if len(self.curve_x) >= 2:
            coords = []
            for i in range(len(self.curve_x)):
                coords.extend(tx(self.curve_x[i], self.curve_y[i]))
            self.canvas.create_line(*coords, fill="#000000", width=2, smooth=True)

        # Data points
        if self.current_pts:
            r = max(2, min(4, int(scale * 0.002)))
            for pv in self.current_pts:
                sx, sy = tx(pv[0], pv[1])
                self.canvas.create_oval(sx - r, sy - r, sx + r, sy + r,
                                        fill="#FF0000", outline="")

    def _draw_empty_axes(self, w, h):
        self.canvas.create_line(40, h - 30, w - 20, h - 30, fill="#AAAAAA")
        self.canvas.create_line(40, 20, 40, h - 30, fill="#AAAAAA")
        self.canvas.create_text(w // 2, h - 10, text="x/c", fill="#888888")
        self.canvas.create_text(15, h // 2, text="y/c", fill="#888888")

    # ================================================================== #
    #  Mouse — smooth zoom, non-flicker reset
    # ================================================================== #
    def _bind_canvas(self):
        self.canvas.bind("<Button-1>", self._on_press)
        self.canvas.bind("<B1-Motion>", self._on_drag)
        self.canvas.bind("<Double-Button-1>", self._on_dbl)
        self.canvas.bind("<MouseWheel>", self._on_scroll)
        self.canvas.bind("<Configure>", lambda e: self._draw())

    def _on_press(self, e):
        self._drag_start = (e.x, e.y)
        self._stop_animation()

    def _on_drag(self, e):
        if self._drag_start:
            self._pan_x += e.x - self._drag_start[0]
            self._pan_y += e.y - self._drag_start[1]
            self._drag_start = (e.x, e.y)
            self._draw()

    def _on_dbl(self, e):
        self._stop_animation()
        self._animate_to(0, 0, 1.0)

    def _on_scroll(self, e):
        self._stop_animation()
        target = self._zoom * (1.15 if e.delta > 0 else 1 / 1.15)
        target = max(0.1, min(10.0, target))
        self._animate_to(self._pan_x, self._pan_y, target)

    def _stop_animation(self):
        if self._anim_id is not None:
            self.after_cancel(self._anim_id)
            self._anim_id = None

    def _animate_to(self, tx, ty, tz):
        """Interpolate from current to target pan/zoom coords, max ~12 frames."""
        sx, sy, sz = self._pan_x, self._pan_y, self._zoom
        dx, dy, dz = tx - sx, ty - sy, tz - sz
        if abs(dx) < 0.5 and abs(dy) < 0.5 and abs(dz) < 0.001:
            self._pan_x, self._pan_y, self._zoom = tx, ty, tz
            self._draw()
            self._anim_id = None
            return

        frames = 10
        self._anim_step(sx, sy, sz, dx, dy, dz, frames, 1)

    def _anim_step(self, sx, sy, sz, dx, dy, dz, frames, step):
        f = step / frames
        # ease-out cubic
        e = 1 - (1 - f) ** 3
        self._pan_x = sx + dx * e
        self._pan_y = sy + dy * e
        self._zoom = sz + dz * e
        self._draw()
        if step < frames:
            self._anim_id = self.after(16, self._anim_step,
                                       sx, sy, sz, dx, dy, dz, frames, step + 1)
        else:
            self._anim_id = None

    # ================================================================== #
    #  Session persistence
    # ================================================================== #
    def _save_session(self):
        d = self.session
        d["original_pts"] = self.original_pts
        d["current_pts"] = self.current_pts
        d["curve_x"] = self.curve_x
        d["curve_y"] = self.curve_y
        d["header"] = self.header
        d["source_path"] = self.source_path
        d["source_filename"] = self.source_filename
        d["bias"] = self.bias
        d["pan_x"] = self._pan_x
        d["pan_y"] = self._pan_y
        d["zoom"] = self._zoom

    def destroy(self):
        self._stop_animation()
        self._save_session()
        super().destroy()

    # ================================================================== #
    #  Save
    # ================================================================== #
    def _save_and_close(self):
        """Save to source_path (prompt if none), then close."""
        path = self.source_path
        if not path:
            path = filedialog.asksaveasfilename(
                defaultextension=".dat",
                filetypes=[("DAT files", "*.dat")],
                initialdir=os.path.expanduser("~") + "/Desktop",
            )
        if path and self._do_save_to(path):
            self.destroy()

    def _save_as(self):
        """Save to user-chosen path, stay open."""
        path = filedialog.asksaveasfilename(
            defaultextension=".dat",
            filetypes=[("DAT files", "*.dat")],
            initialdir=os.path.expanduser("~") + "/Desktop",
        )
        if path:
            self._do_save_to(path)

    def _do_save_to(self, path):
        if not path or not self.current_pts:
            return False
        with open(path, "w") as f:
            f.write((self.header or "Airfoil") + "\n")
            for x, y in self.current_pts:
                f.write(f"{x}\t{y}\n")
        self.source_path = path
        self.source_filename = os.path.basename(path)
        self._curve_label.configure(text=self.source_filename)
        self._save_session()
        if self.on_select:
            self.on_select(self.source_filename, path)
        return True


# ======================================================================
#  UIUC search dialog
# ======================================================================
class AirfoilSearchDialog(tk.Toplevel):
    def __init__(self, parent, lang, on_select):
        super().__init__(parent)
        self.lang = lang
        self.on_select = on_select
        self.title("UIUC Airfoils" if lang == "en" else "UIUC 翼型库")
        self.geometry("400x500")
        self.resizable(True, True)
        self.minsize(300, 300)

        all_files = _load_uiuc_list()
        self._all = all_files
        self._filtered = list(all_files)

        sf = ttk.Frame(self, padding=8)
        sf.pack(fill="x")
        ttk.Label(sf, text="Search:" if lang == "en" else "搜索：").pack(side="left")
        self._search_var = tk.StringVar()
        se = ttk.Entry(sf, textvariable=self._search_var)
        se.pack(side="left", fill="x", expand=True, padx=5)
        se.bind("<KeyRelease>", lambda e: self._filter())
        se.focus_set()
        se.bind("<Return>", lambda e: self._select())

        lf = ttk.Frame(self, padding=8)
        lf.pack(fill="both", expand=True)
        self._listbox = tk.Listbox(lf, font=("Consolas", 10))
        self._listbox.pack(side="left", fill="both", expand=True)
        scroll = ttk.Scrollbar(lf, command=self._listbox.yview)
        scroll.pack(side="right", fill="y")
        self._listbox.configure(yscrollcommand=scroll.set)
        self._listbox.bind("<Double-Button-1>", lambda e: self._select())
        self._populate()

        bf = ttk.Frame(self, padding=8)
        bf.pack(fill="x")
        ttk.Button(bf, text="Select" if lang == "en" else "选择",
                   command=self._select).pack(side="right", padx=5)
        ttk.Button(bf, text="Cancel" if lang == "en" else "取消",
                   command=self.destroy).pack(side="right")
        self._count_label = ttk.Label(bf, text="")
        self._count_label.pack(side="left")
        self._update_count()

    def _filter(self):
        q = self._search_var.get().lower()
        self._filtered = [f for f in self._all if q in f.lower()]
        self._populate()
        self._update_count()

    def _populate(self):
        self._listbox.delete(0, tk.END)
        for f in self._filtered[:500]:
            self._listbox.insert(tk.END, f)
        if self._filtered:
            self._listbox.selection_set(0)

    def _update_count(self):
        L = self.lang
        n = len(self._filtered)
        total = len(self._all)
        self._count_label.configure(
            text=f"{n} / {total}" if L == "en" else f"{n} / {total} 个")

    def _select(self):
        sel = self._listbox.curselection()
        if sel:
            name = self._filtered[sel[0]]
            self.on_select(name)
            self.destroy()
