#!/usr/bin/env python3
"""
CleanSweep — category and extension constants.

Defines the canonical mapping from human-readable category names to the
file extensions that belong to each category, as well as a reverse lookup
map for O(1) category resolution from a given extension.

Usage::

    from src.core.constants import CATEGORY_EXTENSIONS, EXTENSION_TO_CATEGORY

    category = EXTENSION_TO_CATEGORY.get(".mp4", "Others")
"""

from typing import Final

# ---------------------------------------------------------------------------
# Primary category → extensions mapping
# ---------------------------------------------------------------------------
# Keys are the names used as destination sub-folder names during organisation.
# All extensions are lowercase; comparisons should normalise with .lower().
CATEGORY_EXTENSIONS: Final[dict[str, list[str]]] = {
    "Images": [
        ".jpg", ".jpeg", ".png", ".gif", ".bmp",
        ".svg", ".webp", ".ico", ".tiff", ".raw", ".heic",
    ],
    "Videos": [
        ".mp4", ".mkv", ".avi", ".mov", ".wmv",
        ".flv", ".webm", ".m4v", ".3gp", ".mpeg",
    ],
    "Documents": [
        ".pdf", ".doc", ".docx", ".xls", ".xlsx",
        ".ppt", ".pptx", ".txt", ".odt", ".csv", ".rtf", ".md",
    ],
    "Audio": [
        ".mp3", ".wav", ".flac", ".aac", ".ogg",
        ".wma", ".m4a", ".opus", ".aiff",
    ],
    "Archives": [
        ".zip", ".rar", ".7z", ".tar", ".gz",
        ".bz2", ".xz", ".iso", ".cab",
    ],
    "Code": [
        ".py", ".js", ".ts", ".html", ".css", ".java",
        ".cpp", ".c", ".cs", ".php", ".go", ".rs",
        ".json", ".xml", ".yaml", ".yml", ".sh", ".bat", ".sql",
    ],
    "Executables": [
        ".exe", ".msi", ".apk", ".dmg", ".deb", ".rpm", ".appimage",
    ],
}

# ---------------------------------------------------------------------------
# Reverse lookup: extension → category name
# ---------------------------------------------------------------------------
# Built automatically from CATEGORY_EXTENSIONS so the two structures are
# always in sync.  An extension that appears in multiple categories will be
# mapped to whichever category is encountered last during dict iteration
# (insertion order, Python 3.7+); duplicates are avoided in the primary map.
EXTENSION_TO_CATEGORY: Final[dict[str, str]] = {
    ext: category
    for category, extensions in CATEGORY_EXTENSIONS.items()
    for ext in extensions
}
