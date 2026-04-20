#!/usr/bin/env python3
"""
CleanSweep — file organisation engine.

The :class:`Organizer` class is the single entry point for the core logic of
CleanSweep.  Given a source directory, a list of target categories, a conflict
strategy, and a dry-run flag, it scans the directory, classifies each file by
extension, and moves (or simulates moving) it into the appropriate category
sub-folder.

Design notes:

* Business logic is fully separated from I/O: all file operations are
  delegated to :mod:`src.utils.file_ops` so they can be swapped or mocked in
  tests.
* FR-06 compliance: files that already live inside a category sub-folder (i.e.
  whose immediate parent's name matches one of the known category keys) are
  left in place.
* A ``progress_callback`` hook lets the UI layer update a progress bar without
  the organizer needing to know anything about the GUI framework.

Usage::

    from src.core.organizer import Organizer

    org = Organizer(
        source_dir="/home/user/Downloads",
        categories=["Images", "Videos", "Documents"],
        conflict_strategy="rename",
        dry_run=False,
        recursive=False,
    )
    summary = org.run(progress_callback=lambda cur, tot: print(f"{cur}/{tot}"))
    print(summary)
"""

import logging
from pathlib import Path
from typing import Callable, Optional

from src.core.constants import CATEGORY_EXTENSIONS, EXTENSION_TO_CATEGORY
from src.utils.file_ops import move_file, resolve_conflict, scan_directory

logger = logging.getLogger(__name__)

# Type alias for the progress callback signature.
ProgressCallback = Callable[[int, int], None]


class Organizer:
    """Scan a directory and move files into category sub-folders.

    Args:
        source_dir:        Absolute or relative path to the folder that will
                           be organised.
        categories:        Subset of category names (keys of
                           :data:`~src.core.constants.CATEGORY_EXTENSIONS`)
                           that should be processed.  Files whose extension
                           maps to a category *not* in this list are skipped.
        conflict_strategy: How to handle a filename collision at the
                           destination.  Must be one of ``"rename"``,
                           ``"skip"``, or ``"overwrite"``.
        dry_run:           When ``True`` (the default) no files are actually
                           moved; the method only logs and returns what *would*
                           have happened.
        recursive:         When ``True`` the scan descends into sub-directories
                           of *source_dir*.

    Raises:
        ValueError: If *source_dir* does not exist or is not a directory, or
                    if *conflict_strategy* is not recognised.
    """

    VALID_STRATEGIES: frozenset[str] = frozenset({"rename", "skip", "overwrite"})

    def __init__(
        self,
        source_dir: str,
        categories: list[str],
        conflict_strategy: str,
        dry_run: bool = True,
        recursive: bool = False,
    ) -> None:
        self.source_dir: Path = Path(source_dir).resolve()
        self.categories: list[str] = categories
        self.conflict_strategy: str = conflict_strategy
        self.dry_run: bool = dry_run
        self.recursive: bool = recursive

        self._validate_init()

        # Build the set of extensions that we actively want to handle, derived
        # from the requested categories.  This is computed once at construction
        # to avoid repeated lookups during run().
        self._target_extensions: frozenset[str] = frozenset(
            ext
            for cat in self.categories
            for ext in CATEGORY_EXTENSIONS.get(cat, [])
        )

        logger.debug(
            "Organizer initialised: source='%s', categories=%s, "
            "strategy='%s', dry_run=%s, recursive=%s",
            self.source_dir,
            self.categories,
            self.conflict_strategy,
            self.dry_run,
            self.recursive,
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def run(self, progress_callback: Optional[ProgressCallback] = None) -> dict:
        """Scan *source_dir*, categorise files, and perform (or simulate) moves.

        The method iterates over every file returned by
        :func:`~src.utils.file_ops.scan_directory`, decides the destination
        path, handles conflicts, and either executes or dry-runs the move.

        FR-06 — Already-organised files skipped:
            Any file whose immediate parent directory has the same name as a
            category key (e.g. ``Downloads/Images/photo.jpg``) is considered
            already organised and is skipped without modification.

        Args:
            progress_callback: Optional callable with signature
                ``(current: int, total: int) -> None``.  Called after each
                file is processed so the UI can update a progress bar.

        Returns:
            A summary dictionary with the following keys:

            .. code-block:: python

                {
                    "moved":   int,          # files successfully moved (or simulated)
                    "skipped": int,          # files deliberately skipped
                    "errors":  int,          # files that failed due to an error
                    "details": list[dict],   # one entry per file (see below)
                }

            Each entry in ``"details"`` is:

            .. code-block:: python

                {
                    "file":   str,   # absolute source path
                    "dest":   str,   # absolute destination path (or "" if skipped)
                    "action": str,   # "move", "dry_run", or "skip"
                    "status": str,   # "ok", "skipped", or "error"
                }
        """
        logger.info(
            "Starting%s organisation of '%s'",
            " (DRY RUN)" if self.dry_run else "",
            self.source_dir,
        )

        files = scan_directory(self.source_dir, recursive=self.recursive)
        total = len(files)
        logger.info("Found %d file(s) to evaluate", total)

        summary: dict = {
            "moved":   0,
            "skipped": 0,
            "errors":  0,
            "details": [],
        }

        for index, file_path in enumerate(files, start=1):
            detail = self._process_file(file_path)
            summary["details"].append(detail)

            # Tally result counters.
            if detail["status"] == "ok":
                summary["moved"] += 1
            elif detail["status"] == "skipped":
                summary["skipped"] += 1
            else:
                summary["errors"] += 1

            # Notify UI of progress.
            if progress_callback is not None:
                try:
                    progress_callback(index, total)
                except Exception as cb_exc:
                    # Progress callback errors must never abort the organiser.
                    logger.warning("progress_callback raised an exception: %s", cb_exc)

        logger.info(
            "Organisation complete: moved=%d, skipped=%d, errors=%d",
            summary["moved"],
            summary["skipped"],
            summary["errors"],
        )
        return summary

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _validate_init(self) -> None:
        """Validate constructor arguments and raise early with clear messages.

        Raises:
            ValueError: If any argument is invalid.
        """
        if not self.source_dir.exists():
            raise ValueError(f"source_dir does not exist: {self.source_dir}")
        if not self.source_dir.is_dir():
            raise ValueError(f"source_dir is not a directory: {self.source_dir}")
        if self.conflict_strategy not in self.VALID_STRATEGIES:
            raise ValueError(
                f"Invalid conflict_strategy '{self.conflict_strategy}'. "
                f"Must be one of: {', '.join(sorted(self.VALID_STRATEGIES))}"
            )
        unknown_cats = [c for c in self.categories if c not in CATEGORY_EXTENSIONS]
        if unknown_cats:
            logger.warning(
                "Unknown category name(s) will be ignored: %s", unknown_cats
            )

    def _process_file(self, file_path: Path) -> dict:
        """Determine the action for a single file and execute it.

        Args:
            file_path: Absolute path to the source file.

        Returns:
            A detail dictionary describing what happened (or what would happen
            in dry-run mode).
        """
        extension = file_path.suffix.lower()
        category = EXTENSION_TO_CATEGORY.get(extension)

        # --- Skip: extension not recognised or category not requested -------
        if category is None or category not in self.categories:
            logger.debug(
                "Skipping '%s': extension '%s' not in target categories",
                file_path.name,
                extension,
            )
            return self._detail(file_path, dest="", action="skip", status="skipped")

        # --- FR-06: skip files already inside a matching category folder ----
        if file_path.parent.name == category:
            logger.debug(
                "Skipping '%s': already inside '%s' folder (FR-06)",
                file_path.name,
                category,
            )
            return self._detail(file_path, dest="", action="skip", status="skipped")

        # --- Build destination path -----------------------------------------
        dest_dir = self.source_dir / category
        dest_path = dest_dir / file_path.name

        # --- Resolve any filename conflict ----------------------------------
        if dest_path.exists():
            resolved = resolve_conflict(dest_path, self.conflict_strategy)
            if resolved is None:
                # strategy == "skip"
                logger.info("Skipping '%s': file already exists at destination", file_path.name)
                return self._detail(
                    file_path, dest=str(dest_path), action="skip", status="skipped"
                )
            dest_path = resolved

        # --- Dry run: log intent but do nothing ----------------------------
        if self.dry_run:
            logger.info(
                "[DRY RUN] Would move '%s' -> '%s'", file_path, dest_path
            )
            return self._detail(
                file_path, dest=str(dest_path), action="dry_run", status="ok"
            )

        # --- Live run: perform the move ------------------------------------
        success = move_file(file_path, dest_path)
        if success:
            logger.info("Moved '%s' -> '%s'", file_path.name, dest_path)
            return self._detail(
                file_path, dest=str(dest_path), action="move", status="ok"
            )
        else:
            logger.error("Failed to move '%s'", file_path)
            return self._detail(
                file_path, dest=str(dest_path), action="move", status="error"
            )

    @staticmethod
    def _detail(
        file_path: Path,
        dest: str,
        action: str,
        status: str,
    ) -> dict:
        """Build a detail dictionary for the run() summary.

        Args:
            file_path: The source file path.
            dest:      The destination path as a string (empty when skipped).
            action:    One of ``"move"``, ``"dry_run"``, or ``"skip"``.
            status:    One of ``"ok"``, ``"skipped"``, or ``"error"``.

        Returns:
            A dictionary with keys ``file``, ``dest``, ``action``, ``status``.
        """
        return {
            "file":   str(file_path),
            "dest":   dest,
            "action": action,
            "status": status,
        }
