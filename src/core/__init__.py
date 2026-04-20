"""
CleanSweep core package.

Exposes the Organizer class and shared constants at the package level
so callers can import directly from ``src.core``.

Example::

    from src.core import Organizer, CATEGORY_EXTENSIONS
"""

from src.core.constants import CATEGORY_EXTENSIONS, EXTENSION_TO_CATEGORY
from src.core.organizer import Organizer

__all__ = ["Organizer", "CATEGORY_EXTENSIONS", "EXTENSION_TO_CATEGORY"]
