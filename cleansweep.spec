# -*- mode: python ; coding: utf-8 -*-
# cleansweep.spec — PyInstaller spec for CleanSweep (onedir, windowed)
#
# Import structure notes:
#   - main.py / app_gui.py / utils/logger.py use bare package names:
#         from core.organizer import Organizer
#         from ui.app_gui import CleanSweepApp
#         from utils.logger import TkinterLogHandler
#     These resolve because main.py inserts src/ into sys.path at runtime.
#     For PyInstaller we replicate this by adding src/ to pathex.
#
#   - core/organizer.py uses the src-prefixed form:
#         from src.core.constants import ...
#         from src.utils.file_ops import ...
#     These resolve because the project root is also on sys.path during
#     normal execution.  We replicate this by also adding the project root
#     to pathex, and by collecting the src package explicitly.

import os

# ---------------------------------------------------------------------------
# Absolute paths — computed relative to the spec file location so the spec
# is portable across machines that clone the repo to different directories.
# ---------------------------------------------------------------------------
SPEC_DIR    = os.path.dirname(os.path.abspath(SPEC))          # project root
SRC_DIR     = os.path.join(SPEC_DIR, 'src')

block_cipher = None

a = Analysis(
    # Entry point
    [os.path.join(SRC_DIR, 'main.py')],

    # pathex must contain BOTH the project root (so "import src.core.x" works)
    # AND src/ itself (so "import core.x" works — matching main.py's sys.path hack).
    pathex=[SPEC_DIR, SRC_DIR],

    binaries=[],

    # No external data files needed for CleanSweep (icon loading is silent/optional).
    datas=[],

    # All application modules are in src/; PyInstaller should discover them via
    # pathex, but we list them explicitly as hidden imports to be safe — especially
    # because organizer.py uses src.* dotted imports which can confuse the static
    # analyser into thinking they're two separate module trees.
    hiddenimports=[
        # bare-name forms (resolved via src/ on pathex)
        'core',
        'core.constants',
        'core.organizer',
        'ui',
        'ui.app_gui',
        'utils',
        'utils.file_ops',
        'utils.logger',
        # src-prefixed forms (resolved via project root on pathex)
        'src',
        'src.core',
        'src.core.constants',
        'src.core.organizer',
        'src.utils',
        'src.utils.file_ops',
        'src.utils.logger',
        # tkinter sub-modules that the GUI uses
        'tkinter',
        'tkinter.filedialog',
        'tkinter.messagebox',
        'tkinter.scrolledtext',
        'tkinter.ttk',
    ],

    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],

    # Exclude heavy packages that are definitely not used.
    excludes=[
        'numpy', 'pandas', 'matplotlib', 'scipy', 'PIL', 'cv2',
        'PyQt5', 'PyQt6', 'PySide2', 'PySide6',
        'IPython', 'jupyter', 'notebook',
        'sqlalchemy', 'django', 'flask',
        'pytest', 'unittest',
        'email', 'html', 'http', 'xml', 'xmlrpc',
        'multiprocessing',
    ],

    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,       # onedir: binaries live alongside the exe
    name='CleanSweep',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,                   # UPX off — avoids antivirus false positives
    console=False,               # windowed — no terminal window
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,                   # no icon asset bundled; main.py loads it silently
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=False,
    upx_exclude=[],
    name='CleanSweep',
)
