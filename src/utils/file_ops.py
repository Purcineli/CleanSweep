#!/usr/bin/env python3
"""
CleanSweep — low-level file operation helpers.

All public functions are intentionally thin wrappers around ``shutil`` and
``pathlib`` so they can be easily unit-tested in isolation from the rest of
the application.  Each function returns a simple value rather than raising,
leaving error-propagation policy to the caller (the Organizer).

Usage::

    from src.utils.file_ops import scan_directory, move_file, copy_file, resolve_conflict

    files = scan_directory(Path("/home/user/Downloads"), recursive=False)
    dest  = resolve_conflict(Path("/organised/Images/photo.jpg"), strategy="rename")
    ok    = move_file(Path("/home/user/Downloads/photo.jpg"), dest)
"""

import logging
import shutil
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Directory scanning
# ---------------------------------------------------------------------------

def scan_directory(path: Path, recursive: bool = False) -> list[Path]:
    """Return a flat list of file paths found under *path*.

    Hidden files (whose name starts with ``.``) are excluded from the
    result.  Directories themselves are never included.

    Args:
        path:      The directory to scan.  Must exist and be a directory.
        recursive: When ``True`` the scan descends into sub-directories
                   using ``Path.rglob``; otherwise only the immediate
                   children are examined.

    Returns:
        A list of :class:`pathlib.Path` objects, one per discovered file.
        The list is empty when the directory contains no eligible files.

    Raises:
        ValueError: If *path* does not exist or is not a directory.
    """
    if not path.exists():
        raise ValueError(f"Source path does not exist: {path}")
    if not path.is_dir():
        raise ValueError(f"Source path is not a directory: {path}")

    glob_pattern = "**/*" if recursive else "*"
    logger.debug("Scanning '%s' (recursive=%s)", path, recursive)

    files: list[Path] = []
    for entry in path.glob(glob_pattern):
        # Skip directories and hidden files/folders (Unix-style dot prefix).
        if not entry.is_file():
            continue
        if entry.name.startswith("."):
            logger.debug("Skipping hidden file: %s", entry.name)
            continue
        files.append(entry)

    logger.debug("Found %d file(s) in '%s'", len(files), path)
    return files


# ---------------------------------------------------------------------------
# File movement
# ---------------------------------------------------------------------------

def move_file(src: Path, dest: Path) -> bool:
    """Move *src* to *dest*, creating any missing parent directories first.

    Uses :func:`shutil.move` which handles cross-device moves transparently
    (copy + delete when source and destination are on different filesystems).

    Args:
        src:  The file to move.  Must exist.
        dest: The desired destination path (including filename).

    Returns:
        ``True`` on success, ``False`` if an exception was caught.
    """
    try:
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(dest))
        logger.debug("Moved '%s' -> '%s'", src, dest)
        return True
    except (OSError, shutil.Error) as exc:
        logger.error("Failed to move '%s' to '%s': %s", src, dest, exc)
        return False


# ---------------------------------------------------------------------------
# File copying
# ---------------------------------------------------------------------------

def copy_file(src: Path, dest: Path) -> bool:
    """Copy *src* to *dest*, creating any missing parent directories first.

    Uses :func:`shutil.copy2` to preserve metadata (timestamps, permissions)
    when the underlying OS supports it.

    Args:
        src:  The file to copy.  Must exist.
        dest: The desired destination path (including filename).

    Returns:
        ``True`` on success, ``False`` if an exception was caught.
    """
    try:
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(str(src), str(dest))
        logger.debug("Copied '%s' -> '%s'", src, dest)
        return True
    except (OSError, shutil.Error) as exc:
        logger.error("Failed to copy '%s' to '%s': %s", src, dest, exc)
        return False


# ---------------------------------------------------------------------------
# Conflict resolution
# ---------------------------------------------------------------------------

def resolve_conflict(dest: Path, strategy: str) -> Optional[Path]:
    """Resolve a filename conflict at *dest* using the given *strategy*.

    This function is called when a file already exists at the intended
    destination path.  It returns the final path that should be used for
    the operation, or ``None`` when the file should be skipped entirely.

    Strategies:

    * ``"rename"``    — append ``_1``, ``_2``, … to the stem until a
                        free name is found.  Always returns a :class:`Path`.
    * ``"skip"``      — return ``None`` so the caller knows to abort.
    * ``"overwrite"`` — return *dest* unchanged; the caller will replace
                        the existing file.

    Args:
        dest:     The intended destination path that already exists on disk.
        strategy: One of ``"rename"``, ``"skip"``, or ``"overwrite"``.

    Returns:
        A :class:`pathlib.Path` for the resolved destination, or ``None``
        when *strategy* is ``"skip"``.

    Raises:
        ValueError: If *strategy* is not one of the three recognised values.
    """
    valid_strategies = {"rename", "skip", "overwrite"}
    if strategy not in valid_strategies:
        raise ValueError(
            f"Unknown conflict strategy '{strategy}'. "
            f"Must be one of: {', '.join(sorted(valid_strategies))}"
        )

    # No conflict — dest is free, return as-is regardless of strategy.
    if not dest.exists():
        logger.debug("No conflict at '%s', returning dest unchanged", dest)
        return dest

    if strategy == "skip":
        logger.debug("Conflict at '%s': strategy=skip, skipping file", dest)
        return None

    if strategy == "overwrite":
        logger.debug("Conflict at '%s': strategy=overwrite, will replace", dest)
        return dest

    # strategy == "rename": find the first free _N suffix.
    counter = 1
    stem = dest.stem
    suffix = dest.suffix
    parent = dest.parent

    while True:
        candidate = parent / f"{stem}_{counter}{suffix}"
        if not candidate.exists():
            logger.debug(
                "Conflict at '%s': strategy=rename, resolved to '%s'",
                dest,
                candidate,
            )
            return candidate
        counter += 1
