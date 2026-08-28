# PingPlotter Hybrid Monitor

**Alienware Edition** – Clean, modular network path monitor inspired by PingPlotter and MTR.

![Python](https://img.shields.io/badge/Python-3.10%2B-blue)
![Architecture](https://img.shields.io/badge/Architecture-Modular-green)
![Type Hints](https://img.shields.io/badge/Type%20Hints-Yes-brightgreen)

---

## Features

- Continuous multi-hop monitoring (PingPlotter / MTR style)
- **Hybrid probing** (direct ping to each hop)
- Real-time latency, loss, jitter per hop
- Interactive graph with zoom & pan
- External `config.json` (easy to tweak)
- Full type hints
- Ready for PyInstaller (`.exe`)
- Modern dark Alienware UI

---

## Project Structure

```
pingplot_demo/
├── pingplot.py              # Entry point
├── config.json              # User-editable settings
├── run_as_admin.bat
├── build_exe.bat            # Build standalone .exe
├── requirements.txt
├── README.md
│
├── src/
│   ├── config.py            # Loads config.json
│   ├── models.py            # HopStats (typed)
│   ├── utils.py             # traceroute + ping
│   ├── worker.py            # Background monitoring
│   ├── dialogs.py           # Settings dialog
│   └── main.py              # GUI application
│
└── docs/
    └── USAGE.md
```

---

## Installation

```bash
pip install -r requirements.txt
```

---

## Usage

**Always run as Administrator on Windows.**

```powershell
python pingplot.py
# or
run_as_admin.bat
```

---

## Configuration

Edit `config.json` to change:

- Probe interval / timeout
- History size
- Quality thresholds (good / regular / bad)
- Theme colors

Changes take effect the next time you start the application.

---

## Build standalone .exe (Windows)

```powershell
# Run as Administrator recommended
build_exe.bat
```

The executable will appear in the `dist/` folder.

---

## License

MIT
