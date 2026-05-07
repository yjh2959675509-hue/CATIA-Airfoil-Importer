import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import os
import threading

from src.catia_bridge import CatiaBridge
from src.airfoil_importer import AirfoilImporter, detect_columns
from src.airfoil_viewer import AirfoilViewer, _get_uiuc_dir

VERSION = "V1.53"

# ======================================================================
#  i18n
# ======================================================================
T = {
    "title":           {"zh": "CATIA 翼型导入", "en": "CATIA Airfoil Importer"},
    "header":          {"zh": "CATIA 翼型一键导入", "en": "CATIA Airfoil Importer"},
    "sec_file":        {"zh": " 1. 选择翼型文件（.dat） ", "en": " 1. Select Airfoil File (.dat) "},
    "btn_browse":      {"zh": "浏览", "en": "Browse"},
    "btn_edit":        {"zh": "详细编辑", "en": "Editor"},
    "lbl_detect":      {"zh": "检测：", "en": "Detect: "},
    "info_none":       {"zh": "未选择", "en": "None"},
    "sec_plane":       {"zh": " 2. 变换 & 投影平面 ", "en": " 2. Transform & Project Plane "},
    "plane_hint":      {"zh": "选择导入 CATIA 时的投影平面。", "en": "Project plane for CATIA import."},
    "plane_yz":        {"zh": "YZ 平面（翼展方向）", "en": "YZ Plane (spanwise)"},
    "plane_xy":        {"zh": "XY 平面（弦向方向）", "en": "XY Plane (chordwise)"},
    "sec_scale":       {"zh": " 3. 缩放系数 ", "en": " 3. Scale Factor "},
    "scale_hint":      {"zh": "(>=100, default 1000 = 1m chord)", "en": "(>=100, default 1000 = 1m chord)"},
    "sec_catpart":     {"zh": " 4. 选择目标 CATPart ", "en": " 4. Select Target CATPart "},
    "btn_import":      {"zh": "一键导入 CATIA", "en": "Import to CATIA"},
    "btn_lang":        {"zh": "EN", "en": "CN"},
    "btn_source":      {"zh": "源代码", "en": "Source"},
    "btn_devlog":      {"zh": "开发日志", "en": "Dev Log"},
    "btn_settings":    {"zh": "设置", "en": "Settings"},

    # CATIA manual path
    "catia_path_label": {"zh": "CATIA 路径", "en": "CATIA Path"},
    "catia_path_hint":  {"zh": "未自动连接, 请手动定位 CNEXT.exe", "en": "Auto-connect failed. Locate CNEXT.exe manually."},
    "catia_path_saved": {"zh": "已手动定位, 将使用此路径启动 CATIA", "en": "Manual path set. Will use this to launch CATIA."},

    "status_detect":   {"zh": "正在检测 CATIA …", "en": "Detecting CATIA..."},
    "status_first":    {"zh": "首次运行，正在检测 CATIA …", "en": "First run, detecting CATIA..."},
    "status_no_catia": {"zh": "CATIA 未安装", "en": "CATIA not installed"},
    "status_ready":    {"zh": "就绪", "en": "Ready"},
    "status_ok":       {"zh": "CATIA 已就绪 — 选择文件后点击导入", "en": "CATIA ready. Select files and click Import."},

    "msg_catia_miss":  {"zh": "未检测到 CATIA，请确认已正确安装。", "en": "CATIA not detected. Please install CATIA first."},
    "msg_catia_title": {"zh": "检测结果", "en": "Detection Result"},
    "msg_need_restart": {"zh": "语言 / 主题更改在下一次启动时生效。", "en": "Language / theme change applies on next launch."},
    "msg_restart_title":{"zh": "提示", "en": "Notice"},
    "msg_not_dat":     {"zh": "请选择 .dat 格式的二维翼型文件。", "en": "Please select a 2D .dat airfoil file."},
    "msg_3col_err":    {"zh": "文件为三列数据，请直接选择原始二维 .dat 文件。导入 CATIA 时将自动完成三维变换。", "en": "This file has 3 columns. Please select the original 2D .dat file."},

    "dlg_dat_title":   {"zh": "选择二维翼型 .dat 文件", "en": "Select 2D airfoil .dat file"},
    "dlg_catpart_title":{"zh": "选择目标 CATPart 文件", "en": "Select target CATPart file"},
    "dlg_catia_exe":   {"zh": "选择 CNEXT.exe (CATIA 主程序)", "en": "Select CNEXT.exe (CATIA executable)"},
    "ftype_dat":       {"zh": "DAT 文件", "en": "DAT files"},
    "ftype_catpart":   {"zh": "CATPart 文件", "en": "CATPart files"},
    "ftype_exe":       {"zh": "CNEXT.exe", "en": "CNEXT.exe"},
    "ftype_all":       {"zh": "所有文件", "en": "All files"},

    "col2_ok":         {"zh": "2列 — 导入时自动转换为三维", "en": "2-col -- auto 3D on import"},
    "col3_err":        {"zh": "3列 — 请选择原始二维文件", "en": "3-col -- use original 2D file"},
    "col_unknown":     {"zh": "无法识别数据格式", "en": "Unknown data format"},

    "val_no_dat":      {"zh": "请先选择翼型 .dat 文件", "en": "Please select a .dat file."},
    "val_no_file":     {"zh": "翼型 .dat 文件不存在", "en": ".dat file not found."},
    "val_no_catpart":  {"zh": "请先选择目标 CATPart 文件", "en": "Please select a CATPart file."},
    "val_catpart_miss":{"zh": "目标 CATPart 文件不存在", "en": "CATPart file not found."},
    "val_scale_min":   {"zh": "缩放系数不能小于 100", "en": "Scale must be >= 100."},
    "val_scale_bad":   {"zh": "缩放系数无效", "en": "Invalid scale factor."},
    "val_title":       {"zh": "提示", "en": "Warning"},

    "err_title":       {"zh": "错误", "en": "Error"},
    "ok_title":        {"zh": "完成", "en": "Done"},
    "err_no_catia":    {"zh": "CATIA 未安装或 COM 注册失败。请在下方面板手动定位 CNEXT.exe。", "en": "CATIA not installed or COM failed. Locate CNEXT.exe below."},

    "connecting":      {"zh": "正在连接 CATIA …", "en": "Connecting to CATIA..."},
    "opening":         {"zh": "正在打开 CATPart …", "en": "Opening CATPart..."},
    "already_open":    {"zh": "CATPart 已打开，直接导入 …", "en": "CATPart already open, importing..."},
    "transforming":    {"zh": "正在三维变换（{plane}）…", "en": "3D transforming ({plane})..."},
    "importing":       {"zh": "正在导入翼型（{plane}, x{scale}）…", "en": "Importing airfoil ({plane}, x{scale})..."},
    "success":         {"zh": "导入成功！草图: {name}", "en": "Import OK! Sketch: {name}"},
    "fail":            {"zh": "导入失败: {err}", "en": "Import failed: {err}"},

    "settings_title":  {"zh": "设置", "en": "Settings"},
    "settings_font":   {"zh": "字体大小", "en": "Font Size"},
    "settings_theme":  {"zh": "界面主题", "en": "Theme"},
    "theme_default":   {"zh": "默认", "en": "Default"},
    "theme_dark":      {"zh": "黑暗模式", "en": "Dark Mode"},

    "source_title":    {"zh": "源代码 — CATIA 翼型导入", "en": "Source Code -- CATIA Airfoil Importer"},
    "open_decl":       {"zh": (
        "#  开源声明 / Open Source Declaration\n"
        "#  作者 / Author: Karman Yuan\n"
        "#  CATIA 翼型导入工具\n"
        "# ==================================================\n\n"
    ), "en": (
        "#  Open Source Declaration\n"
        "#  Author: Karman Yuan\n"
        "#  CATIA Airfoil Importer\n"
        "# ==================================================\n\n"
    )},

    "devlog_title":    {"zh": "开发日志", "en": "Development Log"},
    "devlog_content":  {"zh": (
        "══════════════════════════════════════\n"
        "  CATIA 翼型导入 — 开发日志  (Karman Yuan)\n"
        "══════════════════════════════════════\n\n"
        "【V1.0】 初始版本\n"
        "  · CATIA COM 连接, HybridShapeFactory 创建 3D 点/样条线/草图投影\n\n"
        "【V1.1】 功能增强 · CATIA 检测+缓存, 缩放系数, 新几何体, 曲线隔离\n\n"
        "【V1.2】 结构优化 · OGS 入 Body, 全点尾缘闭合, 软件图标\n\n"
        "【V1.3】 健壮性 · 2列验证, 几何体去重, 配置路径修复\n\n"
        "【V1.4】 整合 · 2D→3D 内存中变换合并, 分区界面\n\n"
        "【V1.41】修复 · 平面切换实时刷新检测信息\n\n"
        "【V1.42】UX · 缩放输入修复, 参数记忆, 中/英切换, 开发日志\n\n"
        "【V1.43】开源 · 源码查看 + 声明\n\n"
        "【V1.5】 编辑器 · 坐标可视化, 曲线拟合, UIUC 库(1665), 字体设置\n\n"
        "【V1.51】优化 · 窗口缩放, Enter键, UIUC嵌入+搜索, 保存修正\n\n"
        "【V1.52】精调 · 500pt曲线, 分布滑块, 平滑动画, 多版CATIA兼容\n\n"
        "【V1.53】主题 & 定位\n"
        "  · 默认主题 (V1.52 原版) + 黑暗模式 (高对比度, 长时间使用护眼)\n"
        "  · 手动 CATIA 路径定位: COM 自动连接失败时显示, 可选 CNEXT.exe\n"
        "  · 主题保存至配置, 重启生效\n"
    ), "en": (
        "══════════════════════════════════════\n"
        "  CATIA Airfoil Importer — Dev Log  (Karman Yuan)\n"
        "══════════════════════════════════════\n\n"
        "--- V1.0  Initial ---\n"
        "  · CATIA COM, HybridShapeFactory: points / spline / sketch projection\n\n"
        "--- V1.1  Features ---\n"
        "  · CATIA detection + cache, scale factor, new body, curve isolate\n\n"
        "--- V1.2  Structural ---\n"
        "  · OGS inside Body, full-point TE closure, app icon\n\n"
        "--- V1.3  Robustness ---\n"
        "  · 2-col validation, body dedup naming, config path fix\n\n"
        "--- V1.4  Integration ---\n"
        "  · 2D->3D in-memory transform, sectioned UI\n\n"
        "--- V1.41 Fix ---\n"
        "  · Plane switch refreshes detection info\n\n"
        "--- V1.42 UX ---\n"
        "  · Scale input fix, preferences, CN/EN toggle, dev log\n\n"
        "--- V1.43 Open Source ---\n"
        "  · Source code viewer + declaration\n\n"
        "--- V1.5  Editor ---\n"
        "  · Coordinate plot, curve fitting, UIUC library(1665), font settings\n\n"
        "--- V1.51 Polish ---\n"
        "  · Resize, Enter key, UIUC embed+search, save logic fix\n\n"
        "--- V1.52 Refinement ---\n"
        "  · 500pt curve, bias slider, smooth animation, CATIA compat\n\n"
        "--- V1.53 Themes & Manual Locate ---\n"
        "  · Default theme (V1.52 original) + Dark mode (high contrast, eye comfort)\n"
        "  · Manual CATIA path: shown when COM auto-connect fails, browse CNEXT.exe\n"
        "  · Theme saved to config, applied on restart\n"
    )},
}


def _(key, lang="zh", **kwargs):
    s = T.get(key, {}).get(lang, key)
    if kwargs:
        s = s.format(**kwargs)
    return s


# ======================================================================
#  App
# ======================================================================
class CatiaAirfoilApp:
    def __init__(self, root):
        self.root = root
        self.root.resizable(True, True)
        self.root.minsize(480, 420)
        self.desktop = os.path.join(os.path.expanduser("~"), "Desktop")

        self.config = CatiaBridge.load_config()
        self.lang = self.config.get("lang", "zh")
        self.font_size = int(self.config.get("font_size", 10))
        self.theme = self.config.get("theme", "default")

        self.dat_path = tk.StringVar()
        self.catpart_path = tk.StringVar()
        self.plane = tk.StringVar(value="YZ")
        self.scale = tk.StringVar(value=str(self.config.get("scale", "1000")))
        self.dat_info = tk.StringVar()
        self.status_text = tk.StringVar()

        self.bridge = CatiaBridge()
        self.importer = AirfoilImporter(self.bridge)
        self.catia_ready = False

        self.viewer_session = {}

        self._build_ui()
        self._center()
        self._check_catia()

    # ================================================================== #
    #  Config
    # ================================================================== #
    def _save_prefs(self):
        self.config["scale"] = self.scale.get()
        self.config["lang"] = self.lang
        self.config["font_size"] = str(self.font_size)
        self.config["theme"] = self.theme
        CatiaBridge.save_config(self.config)

    # ================================================================== #
    #  Theme
    # ================================================================== #
    def _apply_theme(self):
        fs = self.font_size
        style = ttk.Style()
        df = ("Microsoft YaHei", fs)
        bf = ("Microsoft YaHei", fs + 2, "bold")

        if self.theme == "dark":
            style.theme_use("clam")
            bg = "#1E1E1E"
            fg = "#DCDCDC"
            entry_bg = "#2D2D2D"
            btn_bg = "#3C3C3C"
            btn_active = "#505050"
            accent = "#569CD6"
            lb_bg = "#252526"
            lb_fg = "#DCDCDC"
            trough = "#383838"

            style.configure(".", font=df, background=bg, foreground=fg)
            style.configure("TLabel", background=bg, foreground=fg)
            style.configure("TFrame", background=bg)
            style.configure("TLabelframe", background=bg)
            style.configure("TLabelframe.Label", background=bg, foreground=accent, font=bf)
            style.configure("TButton", background=btn_bg, foreground=fg,
                            relief="flat", borderwidth=4)
            style.map("TButton", background=[("active", btn_active)])
            style.configure("TEntry", font=df, fieldbackground=entry_bg, foreground=fg,
                            insertcolor=fg)
            style.configure("TRadiobutton", background=bg, foreground=fg)
            style.configure("TProgressbar", background=accent, troughcolor=trough)
            style.configure("Bold.TLabel", font=bf, background=bg, foreground=fg)
            style.configure("TCombobox", fieldbackground=entry_bg, foreground=fg,
                            background=btn_bg)
            # Listbox style for combobox dropdown
            self.root.option_add("*TCombobox*Listbox.background", entry_bg)
            self.root.option_add("*TCombobox*Listbox.foreground", fg)
            self.root.option_add("*TCombobox*Listbox.selectBackground", accent)
            self.root.option_add("*TCombobox*Listbox.selectForeground", "#000000")

        else:
            # Default: V1.52 clean look
            style.theme_use("clam")
            style.configure(".", font=df)
            style.configure("Bold.TLabel", font=bf)
            style.configure("TEntry", font=df)

    # ================================================================== #
    #  Language
    # ================================================================== #
    def _toggle_lang(self):
        self.lang = "en" if self.lang == "zh" else "zh"
        self._save_prefs()
        self._rebuild_ui()
        messagebox.showinfo(_("msg_restart_title", self.lang),
                            _("msg_need_restart", self.lang))

    # ================================================================== #
    #  Settings
    # ================================================================== #
    def _show_settings(self):
        L = self.lang
        win = tk.Toplevel(self.root)
        win.title(_("settings_title", L))
        win.geometry("340x200")
        win.resizable(False, False)
        f = ttk.Frame(win, padding=16)
        f.pack(fill="both", expand=True)

        # Font
        r1 = ttk.Frame(f); r1.pack(fill="x", pady=(0, 10))
        ttk.Label(r1, text=_("settings_font", L) + ":").pack(side="left")
        fs_var = tk.StringVar(value=str(self.font_size))
        fs_entry = ttk.Entry(r1, textvariable=fs_var, width=6)
        fs_entry.pack(side="left", padx=5)
        fs_entry.bind("<Return>", lambda e: apply_all())

        # Theme
        r2 = ttk.Frame(f); r2.pack(fill="x", pady=(0, 12))
        ttk.Label(r2, text=_("settings_theme", L) + ":").pack(side="left")
        theme_var = tk.StringVar(value=self.theme)
        cb = ttk.Combobox(r2, textvariable=theme_var, width=14, state="readonly",
                          values=["default", "dark"])
        cb.pack(side="left", padx=5)

        def apply_all():
            try:
                v = int(fs_var.get())
                if 8 <= v <= 24:
                    self.font_size = v
            except ValueError:
                pass
            self.theme = theme_var.get()
            self._save_prefs()
            self._rebuild_ui()
            win.destroy()

        ttk.Button(f, text="OK", command=apply_all).pack()

    # ================================================================== #
    #  Rebuild
    # ================================================================== #
    def _rebuild_ui(self):
        for w in self.root.winfo_children():
            w.destroy()
        self._build_ui()
        self._center()

    def _center(self):
        w, h = self._win_size()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        self.root.geometry(f"{w}x{h}+{(sw - w) // 2}+{(sh - h) // 2}")

    def _win_size(self):
        fs = self.font_size
        return (550 + fs * 3, 560 + fs * 4)

    # ================================================================== #
    #  UI
    # ================================================================== #
    def _build_ui(self):
        L = self.lang
        fs = self.font_size
        self.root.title(f"{_('title', L)}  {VERSION}")
        self._apply_theme()

        main = ttk.Frame(self.root, padding=16)
        main.pack(fill="both", expand=True)

        # Top bar
        top = ttk.Frame(main)
        top.pack(fill="x", pady=(0, 8))
        ttk.Label(top, text=f"{_('header', L)}  {VERSION}",
                  style="Bold.TLabel").pack(side="left")
        ttk.Button(top, text=_("btn_devlog", L), width=8,
                   command=self._show_devlog).pack(side="right", padx=(4, 0))
        ttk.Button(top, text=_("btn_source", L), width=8,
                   command=self._show_source).pack(side="right", padx=(4, 0))
        ttk.Button(top, text=_("btn_settings", L), width=6,
                   command=self._show_settings).pack(side="right", padx=(4, 0))
        ttk.Button(top, text=_("btn_lang", L), width=5,
                   command=self._toggle_lang).pack(side="right")

        # 1. File
        f1 = ttk.LabelFrame(main, text=_("sec_file", L), padding=6)
        f1.pack(fill="x", pady=(0, 4))
        r1 = ttk.Frame(f1); r1.pack(fill="x")
        self._dat_entry = ttk.Entry(r1, textvariable=self.dat_path, width=36)
        self._dat_entry.pack(side="left", padx=(0, 4), fill="x", expand=True)
        self._dat_entry.bind("<Return>", lambda e: self._run_import())
        ttk.Button(r1, text=_("btn_browse", L), width=5,
                   command=self._pick_dat).pack(side="left", padx=(0, 4))
        ttk.Button(r1, text=_("btn_edit", L), width=8,
                   command=self._open_viewer).pack(side="left")
        r1b = ttk.Frame(f1); r1b.pack(fill="x", pady=(2, 0))
        ttk.Label(r1b, text=_("lbl_detect", L)).pack(side="left")
        ttk.Label(r1b, textvariable=self.dat_info, foreground="#0078D4" if self.theme != "dark" else "#569CD6").pack(side="left")

        # 2. Plane
        f2 = ttk.LabelFrame(main, text=_("sec_plane", L), padding=6)
        f2.pack(fill="x", pady=4)
        ttk.Label(f2, text=_("plane_hint", L)).pack(anchor="w")
        r2 = ttk.Frame(f2); r2.pack(fill="x", pady=(4, 0))
        ttk.Radiobutton(r2, text=_("plane_yz", L), variable=self.plane,
                        value="YZ").pack(side="left", padx=(0, 16))
        ttk.Radiobutton(r2, text=_("plane_xy", L), variable=self.plane,
                        value="XY").pack(side="left")

        # 3. Scale
        f3 = ttk.LabelFrame(main, text=_("sec_scale", L), padding=6)
        f3.pack(fill="x", pady=4)
        r3 = ttk.Frame(f3); r3.pack(fill="x")
        vcmd = (self.root.register(self._validate_scale), "%P")
        self._scale_entry = ttk.Entry(r3, textvariable=self.scale, width=10,
                                      validate="key", validatecommand=vcmd)
        self._scale_entry.pack(side="left", padx=(0, 4))
        self._scale_entry.bind("<Return>", lambda e: self._run_import())
        ttk.Label(r3, text=_("scale_hint", L)).pack(side="left")

        # 4. CATPart
        f4 = ttk.LabelFrame(main, text=_("sec_catpart", L), padding=6)
        f4.pack(fill="x", pady=4)
        r4 = ttk.Frame(f4); r4.pack(fill="x")
        self._catpart_entry = ttk.Entry(r4, textvariable=self.catpart_path, width=36)
        self._catpart_entry.pack(side="left", padx=(0, 4), fill="x", expand=True)
        self._catpart_entry.bind("<Return>", lambda e: self._run_import())
        ttk.Button(r4, text=_("btn_browse", L), width=5,
                   command=self._pick_catpart).pack(side="left")

        # Import
        ttk.Button(main, text=_("btn_import", L), command=self._run_import,
                   width=18).pack(pady=10)

        # Status
        ttk.Label(main, textvariable=self.status_text,
                  foreground="gray", wraplength=500, justify="center").pack(pady=(0, 2))
        self.progress = ttk.Progressbar(main, mode="indeterminate", length=440)
        self.progress.pack(pady=(2, 0))

        # --- Manual CATIA path (hidden by default) ---
        self._catia_path_frame = ttk.LabelFrame(main, text=_("catia_path_label", L), padding=6)
        self._catia_path_var = tk.StringVar(value=self.config.get("catia_path", ""))
        rcp = ttk.Frame(self._catia_path_frame)
        rcp.pack(fill="x")
        ttk.Entry(rcp, textvariable=self._catia_path_var, width=40).pack(
            side="left", padx=(0, 4), fill="x", expand=True)
        ttk.Button(rcp, text=_("btn_browse", L), width=5,
                   command=self._pick_catia_exe).pack(side="left")
        # Hint label below
        self._catia_hint = ttk.Label(self._catia_path_frame,
                                     text=_("catia_path_hint", L), foreground="gray")
        self._catia_hint.pack(anchor="w", pady=(2, 0))
        # Start hidden
        self._catia_path_frame.pack_forget()

    # ================================================================== #
    #  Manual CATIA path
    # ================================================================== #
    def _pick_catia_exe(self):
        L = self.lang
        path = filedialog.askopenfilename(
            title=_("dlg_catia_exe", L),
            filetypes=[("CNEXT.exe", "CNEXT.exe"), (_("ftype_all", L), "*.*")],
            initialdir="C:/",
        )
        if path:
            self._catia_path_var.set(path)
            self.config["catia_path"] = path
            self._save_prefs()
            self._catia_hint.configure(text=_("catia_path_saved", L))

    def _show_catia_path_panel(self):
        self._catia_path_frame.pack(fill="x", pady=(4, 0))

    # ================================================================== #
    #  CATIA detection
    # ================================================================== #
    def _check_catia(self):
        L = self.lang
        cached = self.bridge.detected
        if cached is None:
            self.status_text.set(_("status_first", L))
            self.root.after(200, self._do_first_detect)
        elif cached is False:
            self.status_text.set(_("status_no_catia", L))
            self.catia_ready = False
            self._show_catia_path_panel()
        else:
            self.status_text.set(_("status_ready", L))
            self.catia_ready = True

    def _do_first_detect(self):
        L = self.lang
        ok = CatiaBridge.detect_catia()
        CatiaBridge.save_config({"catia_detected": ok, "lang": self.lang,
                                 "scale": self.scale.get(),
                                 "font_size": str(self.font_size),
                                 "theme": self.theme})
        self.catia_ready = ok
        if ok:
            self.status_text.set(_("status_ok", L))
        else:
            self.status_text.set(_("status_no_catia", L))
            self._show_catia_path_panel()
            messagebox.showwarning(_("msg_catia_title", L), _("msg_catia_miss", L))

    # ================================================================== #
    #  File pickers
    # ================================================================== #
    def _pick_dat(self):
        L = self.lang
        path = filedialog.askopenfilename(
            title=_("dlg_dat_title", L),
            filetypes=[(_("ftype_dat", L), "*.dat"), (_("ftype_all", L), "*.*")],
            initialdir=self.desktop,
        )
        if path:
            self._set_dat(path)

    def _set_dat(self, name_or_path, full_path=None):
        L = self.lang
        path = full_path or name_or_path
        if not path.lower().endswith(".dat"):
            messagebox.showwarning(_("val_title", L), _("msg_not_dat", L))
            return
        cols = detect_columns(path)
        if cols == 3:
            messagebox.showwarning(_("val_title", L), _("msg_3col_err", L))
            return
        self.dat_path.set(name_or_path if full_path else path)
        self._update_dat_info(path)

    def _update_dat_info(self, path=None):
        L = self.lang
        p = path or self.dat_path.get()
        if not p or not os.path.isfile(p):
            return
        cols = detect_columns(p)
        if cols == 2:
            self.dat_info.set(_("col2_ok", L))
        elif cols == 3:
            self.dat_info.set(_("col3_err", L))
        else:
            self.dat_info.set(_("col_unknown", L))

    def _pick_catpart(self):
        L = self.lang
        path = filedialog.askopenfilename(
            title=_("dlg_catpart_title", L),
            filetypes=[(_("ftype_catpart", L), "*.CATPart"), (_("ftype_all", L), "*.*")],
            initialdir=self.desktop,
        )
        if path:
            self.catpart_path.set(path)

    def _open_viewer(self):
        L = self.lang
        dp = self.dat_path.get()
        path = dp if os.path.isfile(dp) else None
        AirfoilViewer(self.root, path, L, self.scale,
                      session_state=self.viewer_session,
                      on_select=self._on_viewer_select)

    def _on_viewer_select(self, name, path):
        if name and path:
            self._set_dat(name, path)
        elif not name:
            self.dat_path.set("")
            self.dat_info.set("")

    # ================================================================== #
    #  Validate
    # ================================================================== #
    def _validate_scale(self, val):
        if val == "":
            return True
        try:
            float(val)
            return True
        except ValueError:
            return False

    def _validate(self):
        L = self.lang
        dp = self.dat_path.get()
        if not dp:
            return False, _("val_no_dat", L)
        real_path = self._resolve_path(dp)
        if not real_path:
            return False, _("val_no_file", L)
        if detect_columns(real_path) != 2:
            return False, _("msg_3col_err", L)
        if not self.catpart_path.get():
            return False, _("val_no_catpart", L)
        if not os.path.isfile(self.catpart_path.get()):
            return False, _("val_catpart_miss", L)
        try:
            if float(self.scale.get()) < 100:
                return False, _("val_scale_min", L)
        except ValueError:
            return False, _("val_scale_bad", L)
        return True, ""

    def _resolve_path(self, dp):
        if os.path.isfile(dp):
            return dp
        d = _get_uiuc_dir()
        if d:
            c = os.path.join(d, dp)
            if os.path.isfile(c):
                return c
        return None

    # ================================================================== #
    #  Import
    # ================================================================== #
    def _run_import(self):
        L = self.lang
        ok, msg = self._validate()
        if not ok:
            messagebox.showwarning(_("val_title", L), msg)
            return
        self._save_prefs()
        self.progress.start(10)
        self.status_text.set(_("connecting", L))
        t = threading.Thread(target=self._do_import, daemon=True)
        t.start()

    def _do_import(self):
        L = self.lang
        try:
            self._set_status(_("connecting", L))
            try:
                self.bridge.connect(
                    catia_path=self._catia_path_var.get() or None
                )
            except RuntimeError as e:
                self._done("", _("err_no_catia", L))
                self.root.after(0, self._show_catia_path_panel)
                return
            catpart = self.catpart_path.get()
            doc = self.bridge.is_document_open(catpart)
            self._set_status(_("already_open", L) if doc else _("opening", L))
            if not doc:
                doc = self.bridge.open_document(catpart)
            plane = self.plane.get()
            scale = float(self.scale.get())
            real_path = self._resolve_path(self.dat_path.get())
            self._set_status(_("transforming", L, plane=plane))
            sketch = self.importer.run(real_path, plane, scale)
            self._done(_("success", L, name=sketch.Name))
        except Exception as e:
            self._done("", _("fail", L, err=str(e)))

    def _set_status(self, text):
        self.root.after(0, lambda: self.status_text.set(text))

    def _done(self, ok_msg, err_msg=""):
        L = self.lang
        self.root.after(0, lambda: self.progress.stop())
        if err_msg:
            self.root.after(0, lambda: self.status_text.set(err_msg))
            self.root.after(0, lambda: messagebox.showerror(_("err_title", L), err_msg))
        else:
            self.root.after(0, lambda: self.status_text.set(ok_msg))
            self.root.after(0, lambda: messagebox.showinfo(_("ok_title", L), ok_msg))

    # ================================================================== #
    #  Source viewer
    # ================================================================== #
    def _show_source(self):
        L = self.lang
        win = tk.Toplevel(self.root)
        win.title(_("source_title", L))
        win.geometry("620x560")
        nb = ttk.Notebook(win)
        nb.pack(fill="both", expand=True, padx=4, pady=4)
        for name, content in self._get_source_files():
            frame = ttk.Frame(nb)
            nb.add(frame, text=name)
            txt = tk.Text(frame, wrap="none", font=("Consolas", 10), padx=8, pady=8)
            txt.pack(fill="both", expand=True)
            txt.insert("1.0", _("open_decl", L) + content)
            txt.configure(state="disabled")
        ttk.Button(win, text="OK", command=win.destroy, width=8).pack(pady=(0, 8))

    @staticmethod
    def _get_source_files():
        import sys
        result = []
        base = getattr(sys, "_MEIPASS", os.path.dirname(__file__))
        for name in ["main.py", "src/__init__.py", "src/catia_bridge.py",
                     "src/airfoil_importer.py", "src/airfoil_viewer.py",
                     "src/spline_utils.py", "src/gui.py"]:
            path = os.path.join(base, *name.split("/"))
            try:
                with open(path, "r", encoding="utf-8") as f:
                    result.append((name, f.read()))
            except Exception:
                alt = os.path.join(os.path.dirname(__file__), "..", name)
                try:
                    with open(alt, "r", encoding="utf-8") as f:
                        result.append((name, f.read()))
                except Exception:
                    result.append((name, f"# {name} not available\n"))
        return result

    def _show_devlog(self):
        L = self.lang
        win = tk.Toplevel(self.root)
        win.title(_("devlog_title", L))
        win.geometry("560x580")
        txt = tk.Text(win, wrap="word", font=("Microsoft YaHei", 10), padx=12, pady=12)
        txt.pack(fill="both", expand=True)
        txt.insert("1.0", _("devlog_content", L))
        txt.configure(state="disabled")
        ttk.Button(win, text="OK", command=win.destroy, width=8).pack(pady=(0, 10))
