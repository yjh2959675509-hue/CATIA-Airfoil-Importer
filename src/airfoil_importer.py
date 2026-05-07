import os
import time


# ------------------------------------------------------------------ #
#  File reading & column detection
# ------------------------------------------------------------------ #
def _read_raw(path):
    """Read any .dat file. Returns (header, list_of_token_lists)."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            lines = f.readlines()
    except UnicodeDecodeError:
        with open(path, "r", encoding="gbk") as f:
            lines = f.readlines()

    header = lines[0].strip()
    rows = []
    for line in lines[1:]:
        stripped = line.strip()
        if not stripped:
            continue
        parts = stripped.split()
        rows.append(parts)
    return header, rows


def detect_columns(path):
    """Return 2 or 3 if the .dat has valid 2 or 3 numeric columns, else 0."""
    _, rows = _read_raw(path)
    if not rows:
        return 0
    # check majority of rows
    count2 = count3 = 0
    for parts in rows[:50]:
        n = len(parts)
        if n == 2:
            try:
                float(parts[0]); float(parts[1])
                count2 += 1
            except ValueError:
                pass
        elif n >= 3:
            try:
                float(parts[0]); float(parts[1]); float(parts[2])
                count3 += 1
            except ValueError:
                pass
    if count2 > count3:
        return 2
    elif count3 > count2:
        return 3
    return 0


# ------------------------------------------------------------------ #
#  2D → 3D transformation (in memory, no file save)
# ------------------------------------------------------------------ #
def transform_2d_to_3d(rows, plane):
    """
    YZ: original (x, y) → (0, x, y)
    XY: original (x, y) → (x, y, 0)
    Returns list of (float, float, float).
    """
    pts = []
    for parts in rows:
        try:
            x = float(parts[0])
            y = float(parts[1])
        except (ValueError, IndexError):
            continue
        if plane.upper() == "YZ":
            pts.append((0.0, x, y))
        else:
            pts.append((x, y, 0.0))
    return pts


def _parse_3d(rows):
    """Parse 3-column rows → list of (float, float, float)."""
    pts = []
    for parts in rows:
        try:
            pts.append((float(parts[0]), float(parts[1]), float(parts[2])))
        except (ValueError, IndexError):
            continue
    return pts


# ------------------------------------------------------------------ #
#  Helpers
# ------------------------------------------------------------------ #
def _safe_name(header):
    name = header.strip().replace('"', "").strip()
    name = "".join(c for c in name if c.isalnum() or c in (" ", "_", "-", ".", ","))
    name = name.strip()[:60]
    return name if name else "Airfoil"


# ------------------------------------------------------------------ #
#  Main importer
# ------------------------------------------------------------------ #
class AirfoilImporter:

    def __init__(self, bridge):
        self.bridge = bridge

    def run(self, dat_path, plane="YZ", scale=1000.0):
        """
        Import *dat_path* into the active CATPart.
        Handles both 2-column (auto-transformed) and 3-column files.
        """
        header, rows = _read_raw(dat_path)
        cols = detect_columns(dat_path)

        if cols == 0:
            raise ValueError("文件中未找到有效的数值数据。")

        if cols == 2:
            pts = transform_2d_to_3d(rows, plane)
        else:
            pts = _parse_3d(rows)

        if len(pts) == 0:
            raise ValueError("转换后无有效数据点。")

        base_name = _safe_name(header)
        b = self.bridge
        sc = max(scale, 100.0)

        # ---- 1. Part Design ----
        b.switch_workbench("PartDesign")
        time.sleep(0.3)

        # ---- 2. New Body + Ordered Geometrical Set ----
        body = b.create_body(base_name)
        b.part.InWorkObject = body
        time.sleep(0.1)

        ogs = body.OrderedGeometricalSets.Add()
        ogs.Name = base_name + "_GS"

        # ---- 3. Points ----
        pt_objects = []
        for x, y, z in pts:
            pt = b.hybrid_factory.AddNewPointCoord(x * sc, y * sc, z * sc)
            ogs.InsertHybridShape(pt)
            pt_objects.append(pt)
        b.update()
        time.sleep(0.2)

        # ---- 4. Spline ----
        spline = b.hybrid_factory.AddNewSpline()
        for pt in pt_objects:
            spline.AddPoint(pt)
        ogs.InsertHybridShape(spline)
        b.update()
        time.sleep(0.3)

        # ---- 5. Sketch in Body ----
        b.part.InWorkObject = body
        sketch = b.create_sketch(body, plane)
        b.update()
        time.sleep(0.1)

        # ---- 6. Project + Isolate ----
        factory_2d = b.open_sketch(sketch)
        spline_ref = b.create_reference(spline)
        projected = b.project_onto_sketch(factory_2d, spline_ref)
        b.close_sketch(sketch)
        b.update()
        time.sleep(0.5)

        try:
            sel = b.active_document.Selection
            sel.Clear()
            sel.Add(projected)
            b.app.StartCommand("Isolate")
            time.sleep(0.3)
            b.update()
        except Exception:
            pass

        # ---- 7. Hide OGS ----
        try:
            sel = b.active_document.Selection
            sel.Clear()
            sel.Add(ogs)
            sel.VisProperties.SetVisible(False)
        except Exception:
            pass
        b.part.InWorkObject = body
        b.update()

        b.rename_feature(sketch, base_name)
        return sketch
