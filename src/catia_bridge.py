import win32com.client
import time
import os
import json

CONFIG_PATH = os.path.join(os.path.expanduser("~"), ".catia_airfoil_config")

# Workbench names — try multiple for cross-version compatibility
WB_NAMES = {
    "PartDesign":      ["PartDesignWorkbench", "PrtCfg"],
    "DSE":             ["CATCloudEditorWorkbench", "DigitizedShapeEditor",
                        "CATDigitizedShapeEditorWorkbench"],
    "GSD":             ["CATShapeDesignWorkbench", "GenerativeShapeDesign"],
}


class CatiaBridge:
    """CATIA COM connection, auto-detection, and basic operations."""

    def __init__(self):
        self.app = None
        self._started_by_us = False

    # ------------------------------------------------------------------ #
    #  Detection & config caching
    # ------------------------------------------------------------------ #
    @staticmethod
    def detect_catia():
        try:
            app = win32com.client.Dispatch("CATIA.Application")
            app.Quit()
            return True
        except Exception:
            return False

    @staticmethod
    def load_config():
        try:
            with open(CONFIG_PATH, "r") as f:
                return json.load(f)
        except Exception:
            return {}

    @staticmethod
    def save_config(cfg, merge=True):
        if merge:
            existing = CatiaBridge.load_config()
            existing.update(cfg)
            cfg = existing
        try:
            with open(CONFIG_PATH, "w") as f:
                json.dump(cfg, f)
        except Exception:
            pass

    @property
    def detected(self):
        cfg = self.load_config()
        return cfg.get("catia_detected", None)

    # ------------------------------------------------------------------ #
    #  Connect
    # ------------------------------------------------------------------ #
    def connect(self, force_detect=False, catia_path=None):
        # 1. Try running instance
        try:
            self.app = win32com.client.GetActiveObject("CATIA.Application")
            self._started_by_us = False
            return
        except Exception:
            pass

        # 2. Try Dispatch (COM registration)
        try:
            self.app = win32com.client.Dispatch("CATIA.Application")
            self.app.Visible = True
            self._started_by_us = True
            time.sleep(4)
            return
        except Exception:
            pass

        # 3. If user provided a manual path, launch CNEXT.exe directly
        if catia_path and os.path.isfile(catia_path):
            import subprocess
            subprocess.Popen([catia_path], shell=False)
            # Wait for CATIA to start and register its COM server
            for _ in range(30):
                time.sleep(2)
                try:
                    self.app = win32com.client.GetActiveObject("CATIA.Application")
                    self.app.Visible = True
                    self._started_by_us = True
                    return
                except Exception:
                    pass
            raise RuntimeError(
                "CATIA started but COM connection failed after 60s."
            )

        # 4. Last resort: detect and retry
        if force_detect or self.detected is False:
            ok = self.detect_catia()
            self.save_config({"catia_detected": ok})
            if not ok:
                raise RuntimeError(
                    "CATIA not installed. Please install CATIA first."
                )
            try:
                self.app = win32com.client.Dispatch("CATIA.Application")
                self.app.Visible = True
                self._started_by_us = True
                time.sleep(4)
                return
            except Exception:
                pass

        raise RuntimeError(
            "CATIA not installed. Please install CATIA first."
        )

    @property
    def is_connected(self):
        return self.app is not None

    # ------------------------------------------------------------------ #
    #  Document helpers
    # ------------------------------------------------------------------ #
    def open_document(self, path):
        path = os.path.normpath(path)
        if not os.path.isfile(path):
            raise FileNotFoundError(f"File not found: {path}")
        doc = self.app.Documents.Open(path)
        return doc

    @property
    def active_document(self):
        try:
            return self.app.ActiveDocument
        except Exception:
            return None

    def is_document_open(self, path):
        path = os.path.normcase(os.path.normpath(path))
        for i in range(1, self.app.Documents.Count + 1):
            doc = self.app.Documents.Item(i)
            try:
                dp = os.path.normcase(os.path.normpath(doc.FullName))
                if dp == path:
                    return doc
            except Exception:
                pass
        return None

    # ------------------------------------------------------------------ #
    #  Workbench — multi-name try for version compatibility
    # ------------------------------------------------------------------ #
    def switch_workbench(self, wb_key):
        """Switch workbench by key (PartDesign, DSE, GSD). Tries multiple names."""
        names = WB_NAMES.get(wb_key, [wb_key])
        last_err = None
        for name in names:
            try:
                self.app.StartWorkbench(name)
                return  # success
            except Exception as e:
                last_err = e
        if last_err:
            raise last_err

    # ------------------------------------------------------------------ #
    #  Part helpers
    # ------------------------------------------------------------------ #
    @property
    def part(self):
        return self.active_document.Part

    @property
    def hybrid_factory(self):
        return self.part.HybridShapeFactory

    @property
    def origin(self):
        return self.part.OriginElements

    def create_reference(self, obj):
        return self.part.CreateReferenceFromObject(obj)

    def update(self):
        self.part.Update()

    # ------------------------------------------------------------------ #
    #  Body
    # ------------------------------------------------------------------ #
    def unique_body_name(self, base_name):
        existing = set()
        for i in range(1, self.part.Bodies.Count + 1):
            try:
                existing.add(self.part.Bodies.Item(i).Name)
            except Exception:
                pass
        if base_name not in existing:
            return base_name
        n = 1
        while f"{base_name} ({n})" in existing:
            n += 1
        return f"{base_name} ({n})"

    def create_body(self, name):
        body = self.part.Bodies.Add()
        body.Name = self.unique_body_name(name)
        return body

    # ------------------------------------------------------------------ #
    #  Sketch
    # ------------------------------------------------------------------ #
    def create_sketch(self, body, plane_name="YZ"):
        plane = self.origin.PlaneYZ if plane_name.upper() == "YZ" else self.origin.PlaneXY
        sketch = body.Sketches.Add(plane)
        return sketch

    def open_sketch(self, sketch):
        return sketch.OpenEdition()

    def close_sketch(self, sketch):
        sketch.CloseEdition()

    @staticmethod
    def project_onto_sketch(factory_2d, reference):
        return factory_2d.CreateProjection(reference)

    def delete_object(self, obj):
        sel = self.active_document.Selection
        sel.Clear()
        sel.Add(obj)
        sel.Delete()

    def rename_feature(self, feature, new_name):
        feature.Name = new_name
