"""
CleanSweep utilities package.

Exposes file-operation helpers and the Tkinter logging handler at the
package level so callers can import directly from ``src.utils``.

Example::

    from src.utils import scan_directory, TkinterLogHandler
"""

from src.utils.file_ops import scan_directory, move_file, copy_file, resolve_conflict
from src.utils.logger import TkinterLogHandler

__all__ = [
    "scan_directory",
    "move_file",
    "copy_file",
    "resolve_conflict",
    "TkinterLogHandler",
]
