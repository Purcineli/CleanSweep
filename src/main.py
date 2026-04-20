"""
CleanSweep — main.py
====================
Application entry point.

Usage::

    python src/main.py          # from the project root
    python -m src.main          # alternative (if __init__.py is present)

Responsibilities:
    1. Insert src/ into sys.path so that ``from core.xxx`` and
       ``from utils.xxx`` imports resolve correctly from any working directory.
    2. Create and configure the root Tk window via CleanSweepApp.
    3. Start the Tkinter event loop.
"""

import os
import sys

# ---------------------------------------------------------------------------
# Path setup — must happen before any local imports
# ---------------------------------------------------------------------------
# Insert the directory that contains this file (i.e., src/) at the front of
# sys.path so that ``from core.organizer import Organizer`` resolves even when
# the user runs the script from the project root.
_SRC_DIR = os.path.dirname(os.path.abspath(__file__))
if _SRC_DIR not in sys.path:
    sys.path.insert(0, _SRC_DIR)

# ---------------------------------------------------------------------------
# Local imports (safe after sys.path is patched)
# ---------------------------------------------------------------------------
import tkinter as tk  # noqa: E402  (import after sys.path manipulation)

from ui.app_gui import CleanSweepApp  # noqa: E402


# ---------------------------------------------------------------------------
# Window bootstrap
# ---------------------------------------------------------------------------

def _configure_root(root: tk.Tk) -> None:
    """
    Apply window-level settings that must be set on the Tk instance itself
    before the app class configures its own layout.

    CleanSweepApp.__init__ handles the geometry, title, and resizability;
    this function deals only with OS-level concerns.
    """
    # Attempt to load a window icon — fail silently if the asset is absent
    icon_candidates = [
        os.path.join(_SRC_DIR, "..", "assets", "icon.ico"),
        os.path.join(_SRC_DIR, "..", "assets", "icon.png"),
    ]
    for icon_path in icon_candidates:
        icon_path = os.path.normpath(icon_path)
        if os.path.isfile(icon_path):
            try:
                if icon_path.endswith(".ico"):
                    root.iconbitmap(icon_path)
                else:
                    # PNG icons require PhotoImage (Windows / Linux)
                    img = tk.PhotoImage(file=icon_path)
                    root.iconphoto(True, img)
            except Exception:  # noqa: BLE001
                pass  # Icon loading is cosmetic; never crash because of it
            break

    # High-DPI awareness on Windows (makes text crisp on scaled displays)
    try:
        from ctypes import windll  # type: ignore[import]
        windll.shcore.SetProcessDpiAwareness(1)
    except Exception:  # noqa: BLE001
        pass  # Non-Windows platforms will simply skip this


def main() -> None:
    """Create the application window and enter the Tk event loop."""
    # CleanSweepApp subclasses tk.Tk, so instantiating it creates the root window
    app = CleanSweepApp()
    _configure_root(app)
    app.mainloop()


if __name__ == "__main__":
    main()
