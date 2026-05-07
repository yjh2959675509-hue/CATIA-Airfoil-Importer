# CATIA Airfoil Importer

**Import 2D airfoil `.dat` files into CATIA V5 with one click.**

![Version](https://img.shields.io/badge/version-1.53-blue)
![License](https://img.shields.io/badge/license-MIT-green)
![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20CATIA%20V5-lightgrey)
![Author](https://img.shields.io/badge/author-K%C3%A1rm%C3%A1n%20Yuan-orange)

---

## Features

- **One-click CATIA import** — select a 2D `.dat` file + a `.CATPart`, click Import
- **Auto 2D → 3D** — automatically transforms 2-column airfoil data to 3D coordinates on import
- **Built-in airfoil editor** — visualize, curve-fit, and resample airfoil data with a GUI
- **UIUC library** — 1,665 airfoils embedded, searchable
- **Dark mode** — eye-friendly dark theme
- **Multi-version CATIA** — compatible with V5R19 through V5-6R202x
- **Chinese / English** — fully bilingual UI

## Quick Start

1. Download `CATIA_AirfoilImport_V1.53.exe` from [Releases](../../releases)
2. Double-click to run
3. Select a 2D `.dat` airfoil file (original Selig format)
4. Select your target `.CATPart` file
5. Click **Import to CATIA**

> The program auto-detects CATIA on first run. If detection fails, a manual path panel appears at the bottom.

## Requirements

- Windows 10 / 11
- CATIA V5 (R19 – V5-6R202x)
- No Python installation needed (standalone `.exe`)

## Project Structure

```
CATIA-IN/
├── main.py                      # Entry point
├── src/
│   ├── catia_bridge.py          # CATIA COM connection, workbench, Body/OGS
│   ├── airfoil_importer.py      # .dat parsing, 2D→3D transform, import pipeline
│   ├── airfoil_viewer.py        # Airfoil editor: canvas, curve fit, UIUC library
│   ├── spline_utils.py          # Pure-Python cubic spline interpolation
│   └── gui.py                   # Tkinter GUI, i18n, themes, settings
├── instruction.txt              # Detailed user guide (Chinese)
├── icon.ico                     # Application icon
└── LICENSE                      # MIT License
```

## Usage Guide

See [instruction.txt](instruction.txt) for a detailed walkthrough (Chinese).

### Airfoil File Format

The input must be a **2-column `.dat` file** in Selig format:

```
Airfoil Name
  1.00000   0.00000
  0.99657   0.00182
  ...
```

Each line after the header contains `x/c  y/c` (chord fraction coordinates). 3D transformation happens automatically during CATIA import.

## Build from Source

```bash
pip install pyinstaller pywin32
pyinstaller --onefile --windowed --name "CATIA_AirfoilImport_VX.XX" \
    --icon=icon.ico \
    --exclude-module numpy --exclude-module PIL \
    --exclude-module scipy --exclude-module pandas \
    --exclude-module matplotlib \
    --add-data "main.py;." \
    --add-data "src/__init__.py;src" \
    --add-data "src/catia_bridge.py;src" \
    --add-data "src/airfoil_importer.py;src" \
    --add-data "src/airfoil_viewer.py;src" \
    --add-data "src/spline_utils.py;src" \
    --add-data "src/gui.py;src" \
    --add-data "D:/WorkFile/coord_seligFmt;coord_seligFmt" \
    main.py
```

## Development Log

| Version | Highlights |
|---------|-----------|
| V1.0 | Initial: CATIA COM, points/spline/sketch projection |
| V1.1 | CATIA detection, scale factor, curve isolation |
| V1.2 | OGS in Body, TE closure, app icon |
| V1.3 | 2-col validation, body dedup, config path fix |
| V1.4 | 2D→3D transform integrated, sectioned UI |
| V1.5 | Airfoil editor, curve fitting, UIUC library (1,665) |
| V1.51 | Resizable, Enter key, UIUC embedded + search |
| V1.52 | 500pt curve, bias slider, smooth animation, CATIA compat |
| V1.53 | Dark mode, manual CATIA path locate |

## License

MIT — see [LICENSE](LICENSE) for details.

## Author

**Kármán Yuan** — [@yjh2959675509-hue](https://github.com/yjh2959675509-hue)
