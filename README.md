# CleanSweep

A desktop tool that automatically organizes files into category folders by file extension — no more manual sorting.

## The Problem

Files accumulate fast. Downloads, Desktop, and project folders fill up with a mix of images, documents, videos, and archives that need to be manually sorted on a recurring basis. The process is repetitive, error-prone, and easy to put off.

## How It Works

CleanSweep scans a folder you choose and moves each file into a named subfolder based on its extension — Images, Documents, Videos, Audio, Archives, and more. The categories and extensions are defined in `src/core/constants.py`, making them easy to customize.

Before committing to any changes, you can run in **dry-run mode** to preview exactly what would move and where. A conflict resolution strategy handles duplicate filenames safely.

The GUI is built with Tkinter (no external dependencies) and uses a Catppuccin Mocha dark theme. File operations run on a background thread so the interface stays responsive. All activity is logged in real time.

## Tech Stack

- Python 3.10+
- `tkinter` — GUI
- `pathlib`, `shutil` — file operations
- `logging`, `threading` — logging and async execution

No third-party packages required.

## Features

- Select any folder to organize via GUI
- Dry-run mode: preview moves before executing
- Conflict resolution for duplicate filenames
- Real-time log output in the interface
- Catppuccin Mocha dark theme
- Packagable as a standalone `.exe` via PyInstaller

## Setup

```bash
# Clone the repo
git clone https://github.com/<your-username>/cleansweep.git
cd cleansweep

# Run directly (Python 3.10+)
python src/main.py
```

To build a standalone executable:

```bash
pip install pyinstaller
pyinstaller cleansweep.spec
# Output: dist/CleanSweep/CleanSweep.exe
```

## Project Structure

```
cleansweep/
├── src/
│   ├── main.py              # Entry point
│   ├── core/
│   │   ├── constants.py     # Extension → category mappings
│   │   └── organizer.py     # Core file-organization logic
│   ├── ui/
│   │   └── app_gui.py       # Tkinter GUI
│   └── utils/
│       ├── file_ops.py      # File system helpers
│       └── logger.py        # Thread-safe log handler
├── cleansweep.spec          # PyInstaller build config
├── requirements.txt         # No external deps (stdlib only)
└── PRD.md                   # Product requirements document
```
