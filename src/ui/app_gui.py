"""
CleanSweep — app_gui.py
=======================
Main application window for the CleanSweep file organizer.

Architecture:
    CleanSweepApp (tk.Tk subclass)
    ├── _HeaderFrame        — title + subtitle banner
    ├── _DirectoryFrame     — path entry + browse button
    ├── _OptionsFrame       — category checkboxes + conflict strategy + recursive toggle
    ├── _ActionFrame        — Preview / Organize Now buttons + progress bar
    ├── _ConsoleFrame       — ScrolledText log output
    └── _StatusBar          — bottom summary strip

All colour, font, and spacing constants are defined at module level so
customisations require changes in one place only.
"""

import logging
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk

# ---------------------------------------------------------------------------
# Backend imports (modules provided by core/utils layers)
# ---------------------------------------------------------------------------
from core.organizer import Organizer
from core.constants import CATEGORY_EXTENSIONS
from utils.logger import TkinterLogHandler

# ---------------------------------------------------------------------------
# Design constants
# ---------------------------------------------------------------------------

# Catppuccin Mocha-inspired dark palette
COLORS = {
    # Base surfaces
    "bg":           "#1e1e2e",   # main window background (Base)
    "surface":      "#313244",   # cards / frames (Surface0)
    "surface_alt":  "#45475a",   # slightly lighter surface (Surface1)
    "overlay":      "#585b70",   # borders, separators (Overlay0)

    # Text
    "text":         "#cdd6f4",   # primary text
    "text_sub":     "#a6adc8",   # secondary / dimmed text (Subtext1)
    "text_muted":   "#7f849c",   # muted labels (Overlay1)

    # Accents
    "accent":       "#89b4fa",   # blue — primary accent (Blue)
    "accent_hover": "#74c7ec",   # hover state for blue buttons (Sapphire)
    "green":        "#a6e3a1",   # success / Organize Now (Green)
    "green_hover":  "#94e2d5",   # hover state for green buttons (Teal)
    "yellow":       "#f9e2af",   # warning (Peach/Yellow)
    "red":          "#f38ba8",   # error (Red)

    # Console
    "console_bg":   "#11111b",   # deepest dark for log area (Crust)
    "console_text": "#cdd6f4",   # default log text

    # Progress bar
    "progress_bg":  "#45475a",
    "progress_fill": "#89b4fa",
}

FONTS = {
    "title":     ("Segoe UI", 22, "bold"),
    "subtitle":  ("Segoe UI", 10),
    "label":     ("Segoe UI", 10),
    "label_bold":("Segoe UI", 10, "bold"),
    "button":    ("Segoe UI", 10, "bold"),
    "entry":     ("Segoe UI", 10),
    "console":   ("Consolas", 9),
    "status":    ("Segoe UI", 9),
}

PAD = {
    "xs":  4,
    "sm":  8,
    "md": 16,
    "lg": 24,
}

# Categories exposed to the user (order determines display order)
CATEGORIES = [
    "Images", "Videos", "Documents", "Audio",
    "Archives", "Code", "Executables",
]

CONFLICT_STRATEGIES = ["Rename", "Skip", "Overwrite"]


# ---------------------------------------------------------------------------
# Helper: Hover-effect mixin for tk buttons
# ---------------------------------------------------------------------------

def _bind_hover(widget: tk.Widget, normal_bg: str, hover_bg: str) -> None:
    """Bind enter/leave events to swap background colour on a tk.Button."""
    widget.bind("<Enter>", lambda _e: widget.config(bg=hover_bg))
    widget.bind("<Leave>", lambda _e: widget.config(bg=normal_bg))


# ---------------------------------------------------------------------------
# Sub-frame components
# ---------------------------------------------------------------------------

class _HeaderFrame(tk.Frame):
    """Banner with app title and subtitle."""

    def __init__(self, parent: tk.Widget) -> None:
        super().__init__(parent, bg=COLORS["surface"], pady=PAD["md"])
        self._build()
        self.pack(fill=tk.X)

    def _build(self) -> None:
        # Decorative top accent line
        accent_line = tk.Frame(self, bg=COLORS["accent"], height=3)
        accent_line.pack(fill=tk.X)

        inner = tk.Frame(self, bg=COLORS["surface"])
        inner.pack(fill=tk.X, padx=PAD["lg"], pady=(PAD["sm"], PAD["md"]))

        tk.Label(
            inner,
            text="CleanSweep",
            font=FONTS["title"],
            bg=COLORS["surface"],
            fg=COLORS["accent"],
        ).pack(anchor=tk.W)

        tk.Label(
            inner,
            text="Smart file organizer — preview before you commit",
            font=FONTS["subtitle"],
            bg=COLORS["surface"],
            fg=COLORS["text_sub"],
        ).pack(anchor=tk.W)


class _DirectoryFrame(tk.Frame):
    """Source directory selector with a read-only entry and Browse button."""

    def __init__(self, parent: tk.Widget) -> None:
        super().__init__(parent, bg=COLORS["bg"], padx=PAD["lg"], pady=PAD["sm"])
        self.path_var = tk.StringVar()
        self._build()
        self.pack(fill=tk.X)

    def _build(self) -> None:
        tk.Label(
            self,
            text="Target Directory",
            font=FONTS["label_bold"],
            bg=COLORS["bg"],
            fg=COLORS["text_sub"],
        ).pack(anchor=tk.W, pady=(PAD["sm"], PAD["xs"]))

        row = tk.Frame(self, bg=COLORS["bg"])
        row.pack(fill=tk.X)
        row.columnconfigure(0, weight=1)

        # Read-only path entry styled to match the dark theme
        entry = tk.Entry(
            row,
            textvariable=self.path_var,
            state="readonly",
            font=FONTS["entry"],
            bg=COLORS["surface"],
            fg=COLORS["text"],
            readonlybackground=COLORS["surface"],
            insertbackground=COLORS["text"],
            relief=tk.FLAT,
            bd=0,
        )
        entry.grid(row=0, column=0, sticky=tk.EW, ipady=7, padx=(0, PAD["sm"]))

        # Thin border frame around the entry
        _border_wrap(row, entry, row=0, column=0, padx=(0, PAD["sm"]))

        browse_btn = tk.Button(
            row,
            text="  Browse…  ",
            font=FONTS["button"],
            bg=COLORS["surface_alt"],
            fg=COLORS["text"],
            activebackground=COLORS["overlay"],
            activeforeground=COLORS["text"],
            relief=tk.FLAT,
            bd=0,
            cursor="hand2",
            command=self._browse,
        )
        browse_btn.grid(row=0, column=1, ipady=7, padx=(0, 0))
        _bind_hover(browse_btn, COLORS["surface_alt"], COLORS["overlay"])

    def _browse(self) -> None:
        directory = filedialog.askdirectory(
            title="Select source directory",
            parent=self.winfo_toplevel(),
        )
        if directory:
            self.path_var.set(directory)

    @property
    def path(self) -> str:
        return self.path_var.get()


class _OptionsFrame(tk.Frame):
    """Configuration panel: category checkboxes, conflict strategy, recursive."""

    def __init__(self, parent: tk.Widget) -> None:
        super().__init__(parent, bg=COLORS["bg"], padx=PAD["lg"], pady=0)

        # State variables — all categories enabled by default
        self.category_vars: dict[str, tk.BooleanVar] = {
            cat: tk.BooleanVar(value=True) for cat in CATEGORIES
        }
        self.conflict_var = tk.StringVar(value=CONFLICT_STRATEGIES[0])
        self.recursive_var = tk.BooleanVar(value=False)

        self._build()
        self.pack(fill=tk.X)

    def _build(self) -> None:
        # Outer labelled container (drawn manually to match dark theme)
        container = tk.Frame(
            self,
            bg=COLORS["surface"],
            padx=PAD["md"],
            pady=PAD["md"],
        )
        container.pack(fill=tk.X, pady=(0, PAD["sm"]))

        # Section title row
        header_row = tk.Frame(container, bg=COLORS["surface"])
        header_row.pack(fill=tk.X, pady=(0, PAD["sm"]))

        tk.Label(
            header_row,
            text="Options",
            font=FONTS["label_bold"],
            bg=COLORS["surface"],
            fg=COLORS["accent"],
        ).pack(side=tk.LEFT)

        # Separator line
        sep = tk.Frame(header_row, bg=COLORS["overlay"], height=1)
        sep.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(PAD["sm"], 0), pady=6)

        # ---- Category checkboxes (grid, 4 columns) -------------------------
        cat_label = tk.Label(
            container,
            text="File Categories",
            font=FONTS["label_bold"],
            bg=COLORS["surface"],
            fg=COLORS["text_sub"],
        )
        cat_label.pack(anchor=tk.W, pady=(0, PAD["xs"]))

        checkbox_grid = tk.Frame(container, bg=COLORS["surface"])
        checkbox_grid.pack(fill=tk.X)

        cols = 4
        for idx, cat in enumerate(CATEGORIES):
            cb = tk.Checkbutton(
                checkbox_grid,
                text=cat,
                variable=self.category_vars[cat],
                font=FONTS["label"],
                bg=COLORS["surface"],
                fg=COLORS["text"],
                activebackground=COLORS["surface"],
                activeforeground=COLORS["accent"],
                selectcolor=COLORS["surface_alt"],
                relief=tk.FLAT,
                bd=0,
                cursor="hand2",
            )
            cb.grid(
                row=idx // cols,
                column=idx % cols,
                sticky=tk.W,
                padx=(0, PAD["lg"]),
                pady=PAD["xs"],
            )

        # ---- Bottom row: Conflict strategy + Recursive ---------------------
        bottom_row = tk.Frame(container, bg=COLORS["surface"])
        bottom_row.pack(fill=tk.X, pady=(PAD["sm"], 0))

        # Conflict strategy
        tk.Label(
            bottom_row,
            text="Conflict Strategy:",
            font=FONTS["label_bold"],
            bg=COLORS["surface"],
            fg=COLORS["text_sub"],
        ).pack(side=tk.LEFT)

        # Style the ttk.Combobox via a named style
        style = ttk.Style()
        style.configure(
            "Dark.TCombobox",
            fieldbackground=COLORS["surface_alt"],
            background=COLORS["surface_alt"],
            foreground=COLORS["text"],
            arrowcolor=COLORS["text"],
            bordercolor=COLORS["overlay"],
            lightcolor=COLORS["surface_alt"],
            darkcolor=COLORS["surface_alt"],
        )

        combo = ttk.Combobox(
            bottom_row,
            textvariable=self.conflict_var,
            values=CONFLICT_STRATEGIES,
            state="readonly",
            width=12,
            font=FONTS["entry"],
            style="Dark.TCombobox",
        )
        combo.pack(side=tk.LEFT, padx=(PAD["sm"], PAD["lg"]))

        # Recursive checkbox
        tk.Checkbutton(
            bottom_row,
            text="Recursive scan",
            variable=self.recursive_var,
            font=FONTS["label"],
            bg=COLORS["surface"],
            fg=COLORS["text"],
            activebackground=COLORS["surface"],
            activeforeground=COLORS["accent"],
            selectcolor=COLORS["surface_alt"],
            relief=tk.FLAT,
            bd=0,
            cursor="hand2",
        ).pack(side=tk.LEFT)

    @property
    def selected_categories(self) -> list[str]:
        """Return list of category names that are currently checked."""
        return [cat for cat, var in self.category_vars.items() if var.get()]

    @property
    def conflict_strategy(self) -> str:
        return self.conflict_var.get().lower()

    @property
    def recursive(self) -> bool:
        return self.recursive_var.get()


class _ActionFrame(tk.Frame):
    """Preview + Organize buttons and the progress bar."""

    def __init__(self, parent: tk.Widget) -> None:
        super().__init__(parent, bg=COLORS["bg"], padx=PAD["lg"], pady=PAD["xs"])
        self._build()
        self.pack(fill=tk.X)

    def _build(self) -> None:
        btn_row = tk.Frame(self, bg=COLORS["bg"])
        btn_row.pack(fill=tk.X)

        # Preview button (blue accent)
        self.preview_btn = tk.Button(
            btn_row,
            text="  Preview Changes  ",
            font=FONTS["button"],
            bg=COLORS["accent"],
            fg=COLORS["bg"],
            activebackground=COLORS["accent_hover"],
            activeforeground=COLORS["bg"],
            relief=tk.FLAT,
            bd=0,
            cursor="hand2",
        )
        self.preview_btn.pack(side=tk.LEFT, ipady=8, padx=(0, PAD["sm"]))
        _bind_hover(self.preview_btn, COLORS["accent"], COLORS["accent_hover"])

        # Organize Now button (green)
        self.organize_btn = tk.Button(
            btn_row,
            text="  Organize Now!  ",
            font=FONTS["button"],
            bg=COLORS["green"],
            fg=COLORS["bg"],
            activebackground=COLORS["green_hover"],
            activeforeground=COLORS["bg"],
            relief=tk.FLAT,
            bd=0,
            cursor="hand2",
        )
        self.organize_btn.pack(side=tk.LEFT, ipady=8)
        _bind_hover(self.organize_btn, COLORS["green"], COLORS["green_hover"])

        # Progress bar
        style = ttk.Style()
        style.configure(
            "CleanSweep.Horizontal.TProgressbar",
            troughcolor=COLORS["progress_bg"],
            background=COLORS["progress_fill"],
            bordercolor=COLORS["surface"],
            lightcolor=COLORS["progress_fill"],
            darkcolor=COLORS["progress_fill"],
        )

        self.progress = ttk.Progressbar(
            self,
            orient=tk.HORIZONTAL,
            mode="determinate",
            style="CleanSweep.Horizontal.TProgressbar",
        )
        self.progress.pack(fill=tk.X, pady=(PAD["sm"], 0))

    def set_running(self, running: bool) -> None:
        """Toggle button states during a background operation."""
        state = tk.DISABLED if running else tk.NORMAL
        self.preview_btn.config(state=state)
        self.organize_btn.config(state=state)

    def set_progress(self, value: float) -> None:
        """Set progress bar value (0–100)."""
        self.progress["value"] = value


class _ConsoleFrame(tk.Frame):
    """Scrollable log output area."""

    def __init__(self, parent: tk.Widget) -> None:
        super().__init__(parent, bg=COLORS["bg"], padx=PAD["lg"], pady=0)

        self._build()
        # Allow this frame to expand vertically
        self.pack(fill=tk.BOTH, expand=True)

    def _build(self) -> None:
        header_row = tk.Frame(self, bg=COLORS["bg"])
        header_row.pack(fill=tk.X, pady=(PAD["xs"], PAD["xs"]))

        tk.Label(
            header_row,
            text="Console Output",
            font=FONTS["label_bold"],
            bg=COLORS["bg"],
            fg=COLORS["text_sub"],
        ).pack(side=tk.LEFT)

        # Clear button (inline, unobtrusive)
        self._clear_btn = tk.Button(
            header_row,
            text="Clear",
            font=FONTS["status"],
            bg=COLORS["bg"],
            fg=COLORS["text_muted"],
            activebackground=COLORS["bg"],
            activeforeground=COLORS["text_sub"],
            relief=tk.FLAT,
            bd=0,
            cursor="hand2",
            command=self.clear,
        )
        self._clear_btn.pack(side=tk.RIGHT)

        # ScrolledText for log display
        self.text = scrolledtext.ScrolledText(
            self,
            font=FONTS["console"],
            bg=COLORS["console_bg"],
            fg=COLORS["console_text"],
            insertbackground=COLORS["text"],
            relief=tk.FLAT,
            bd=0,
            state=tk.DISABLED,
            wrap=tk.WORD,
            # Give it a bit of internal padding
            padx=PAD["sm"],
            pady=PAD["sm"],
        )
        self.text.pack(fill=tk.BOTH, expand=True)

        # Style the scrollbar to be less intrusive
        # (Pure tk does not allow full scrollbar theming without Canvas tricks;
        #  we accept the OS default scrollbar style here.)

    def clear(self) -> None:
        """Erase all content from the log widget."""
        self.text.config(state=tk.NORMAL)
        self.text.delete("1.0", tk.END)
        self.text.config(state=tk.DISABLED)


class _StatusBar(tk.Frame):
    """Bottom strip showing last operation summary."""

    def __init__(self, parent: tk.Widget) -> None:
        super().__init__(parent, bg=COLORS["surface"], pady=PAD["xs"])
        self._var = tk.StringVar(value="Ready — select a directory to begin.")
        self._build()
        self.pack(fill=tk.X, side=tk.BOTTOM)

    def _build(self) -> None:
        # Top separator line
        tk.Frame(self, bg=COLORS["overlay"], height=1).pack(fill=tk.X)

        tk.Label(
            self,
            textvariable=self._var,
            font=FONTS["status"],
            bg=COLORS["surface"],
            fg=COLORS["text_muted"],
            anchor=tk.W,
            padx=PAD["md"],
        ).pack(fill=tk.X)

    def set(self, message: str) -> None:
        self._var.set(message)

    def set_summary(self, result: dict) -> None:
        """Format and display an Organizer result dict."""
        moved   = result.get("moved", 0)
        skipped = result.get("skipped", 0)
        errors  = result.get("errors", 0)
        self._var.set(
            f"Done — {moved} moved  |  {skipped} skipped  |  {errors} error(s)"
        )


# ---------------------------------------------------------------------------
# Utility: thin border wrapper
# ---------------------------------------------------------------------------

def _border_wrap(
    parent: tk.Widget,
    child: tk.Widget,
    row: int,
    column: int,
    padx: tuple = (0, 0),
    pady: tuple = (0, 0),
) -> tk.Frame:
    """
    Place a 1-px coloured border frame behind *child* in a grid layout.

    Because the border Frame and the child share the same grid cell, this
    function re-grids the child on top of the border.  The caller must have
    already called child.grid() before calling this helper, OR pass
    sticky/padx/pady arguments that match what the caller intends.
    """
    border = tk.Frame(parent, bg=COLORS["overlay"])
    border.grid(row=row, column=column, sticky=tk.EW, padx=padx, pady=pady)
    child.lift()          # ensure entry renders above the border frame
    return border


# ---------------------------------------------------------------------------
# Main application window
# ---------------------------------------------------------------------------

class CleanSweepApp(tk.Tk):
    """
    Root window for CleanSweep.

    Responsibilities:
        - Build and arrange all sub-frames.
        - Wire up button callbacks to background worker threads.
        - Plumb the Python logging system into TkinterLogHandler.
        - Keep the UI responsive during long-running operations.
    """

    def __init__(self) -> None:
        super().__init__()
        self._configure_window()
        self._apply_global_ttk_theme()
        self._build_layout()
        self._setup_logging()
        self._wire_buttons()

    # ------------------------------------------------------------------
    # Initialisation helpers
    # ------------------------------------------------------------------

    def _configure_window(self) -> None:
        self.title("CleanSweep — File Organizer")
        self.minsize(750, 650)
        self.configure(bg=COLORS["bg"])
        self.resizable(True, True)

        # Centre window on screen at a comfortable default size
        self.geometry("860x720")
        self.update_idletasks()
        x = (self.winfo_screenwidth()  - 860) // 2
        y = (self.winfo_screenheight() - 720) // 2
        self.geometry(f"860x720+{x}+{y}")

        # Allow the main window to expand vertically
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)

    def _apply_global_ttk_theme(self) -> None:
        """
        Apply a base ttk theme and override global element colours.

        'clam' is the most customisable built-in theme — it exposes
        separate trough, background, and foreground options for most
        widget elements.
        """
        style = ttk.Style(self)
        style.theme_use("clam")

        # Global frame / label defaults (ttk widgets only)
        style.configure(".", background=COLORS["bg"], foreground=COLORS["text"])
        style.configure("TLabel", background=COLORS["bg"], foreground=COLORS["text"])
        style.configure("TFrame", background=COLORS["bg"])

        # Combobox drop-down list colours (via option_add — the only reliable way)
        self.option_add("*TCombobox*Listbox.background", COLORS["surface_alt"])
        self.option_add("*TCombobox*Listbox.foreground", COLORS["text"])
        self.option_add("*TCombobox*Listbox.selectBackground", COLORS["accent"])
        self.option_add("*TCombobox*Listbox.selectForeground", COLORS["bg"])
        self.option_add("*TCombobox*Listbox.font", "Segoe\\ UI 10")

    def _build_layout(self) -> None:
        """
        Construct all sub-frames inside a scrollable outer container.

        Layout (top to bottom, packed):
            _StatusBar   — pinned to bottom via side=BOTTOM before others
            _HeaderFrame
            _DirectoryFrame
            _OptionsFrame
            _ActionFrame
            _ConsoleFrame  — expand=True so it fills remaining space
        """
        # Status bar must be packed first with side=BOTTOM so it stays anchored
        self._status = _StatusBar(self)

        # Main scrollable area — a plain Frame is enough since we use pack
        main = tk.Frame(self, bg=COLORS["bg"])
        main.pack(fill=tk.BOTH, expand=True)

        self._header    = _HeaderFrame(main)
        self._directory = _DirectoryFrame(main)

        # Thin separator between directory and options
        tk.Frame(main, bg=COLORS["overlay"], height=1).pack(
            fill=tk.X, padx=PAD["lg"], pady=(PAD["xs"], PAD["xs"])
        )

        self._options_frame = _OptionsFrame(main)

        # Thin separator before action row
        tk.Frame(main, bg=COLORS["overlay"], height=1).pack(
            fill=tk.X, padx=PAD["lg"], pady=(PAD["xs"], PAD["xs"])
        )

        self._actions = _ActionFrame(main)
        self._console = _ConsoleFrame(main)

    def _setup_logging(self) -> None:
        """
        Attach TkinterLogHandler to the root logger so that any
        logging.info / logging.warning / logging.error calls from the
        backend appear in the console widget automatically.
        """
        TkinterLogHandler.configure_tags(self._console.text)

        self._log_handler = TkinterLogHandler(self._console.text)
        self._log_handler.setLevel(logging.DEBUG)

        root_logger = logging.getLogger()
        root_logger.setLevel(logging.INFO)
        # Avoid adding duplicate handlers on re-runs / hot-reload scenarios
        root_logger.handlers.clear()
        root_logger.addHandler(self._log_handler)

    def _wire_buttons(self) -> None:
        self._actions.preview_btn.config(command=self._on_preview)
        self._actions.organize_btn.config(command=self._on_organize)

        # Keyboard shortcuts
        self.bind("<Control-p>", lambda _e: self._on_preview())
        self.bind("<Control-Return>", lambda _e: self._on_organize())
        self.bind("<Escape>", lambda _e: self._cancel_if_running())

    # ------------------------------------------------------------------
    # Button callbacks
    # ------------------------------------------------------------------

    def _on_preview(self) -> None:
        """Run Organizer in dry-run mode inside a background thread."""
        if not self._validate_inputs():
            return
        self._start_run(dry_run=True)

    def _on_organize(self) -> None:
        """Confirm with the user, then run Organizer for real."""
        if not self._validate_inputs():
            return

        confirmed = messagebox.askyesno(
            title="Confirm Organisation",
            message=(
                "This will move files on disk.\n\n"
                "Are you sure you want to organise\n"
                f'"{self._directory.path}"?'
            ),
            icon=messagebox.WARNING,
        )
        if not confirmed:
            return

        self._start_run(dry_run=False)

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------

    def _validate_inputs(self) -> bool:
        if not self._directory.path:
            messagebox.showwarning(
                title="No Directory Selected",
                message="Please select a target directory before running.",
            )
            return False

        if not self._options_frame.selected_categories:
            messagebox.showwarning(
                title="No Categories Selected",
                message="Please select at least one file category to organise.",
            )
            return False

        return True

    # ------------------------------------------------------------------
    # Background worker
    # ------------------------------------------------------------------

    def _start_run(self, dry_run: bool) -> None:
        """
        Prepare the UI and launch a background thread for the Organizer.

        The Organizer's progress_callback is called with a float in [0, 1].
        We post UI updates back to the main thread via `after()` to keep
        tkinter thread-safe.
        """
        # Reset UI for a fresh run
        self._console.clear()
        self._actions.set_progress(0)
        self._actions.set_running(True)

        mode_label = "Preview" if dry_run else "Organising"
        self._status.set(f"{mode_label} in progress…")

        # Build the categories dict expected by Organizer:
        # {"Images": [".jpg", ...], "Videos": [...], ...}
        selected = self._options_frame.selected_categories
        categories = {
            cat: exts
            for cat, exts in CATEGORY_EXTENSIONS.items()
            if cat in selected
        }

        organizer = Organizer(
            source_dir=self._directory.path,
            categories=categories,
            conflict_strategy=self._options_frame.conflict_strategy,
            dry_run=dry_run,
            recursive=self._options_frame.recursive,
        )

        def progress_callback(current: int, total: int) -> None:
            """Called by Organizer with (current, total) file counts."""
            pct = (current / total * 100) if total else 0
            self.after(0, lambda: self._actions.set_progress(pct))

        def worker() -> None:
            try:
                result = organizer.run(progress_callback=progress_callback)
                # Schedule UI update on the main thread
                self.after(0, lambda: self._on_run_complete(result, dry_run))
            except Exception as exc:  # noqa: BLE001
                logging.error("Unexpected error during operation: %s", exc)
                self.after(0, lambda: self._on_run_error(exc))

        thread = threading.Thread(target=worker, daemon=True)
        thread.start()

    def _on_run_complete(self, result: dict, dry_run: bool) -> None:
        """Called on the main thread after a successful Organizer run."""
        self._actions.set_running(False)
        self._actions.set_progress(100)
        self._status.set_summary(result)

        mode = "Preview complete" if dry_run else "Organisation complete"
        logging.info(
            "%s — moved: %d  skipped: %d  errors: %d",
            mode,
            result.get("moved", 0),
            result.get("skipped", 0),
            result.get("errors", 0),
        )

    def _on_run_error(self, exc: Exception) -> None:
        """Called on the main thread when the worker raises an unhandled exception."""
        self._actions.set_running(False)
        self._status.set(f"Error: {exc}")
        messagebox.showerror(
            title="Operation Failed",
            message=f"An unexpected error occurred:\n\n{exc}",
        )

    def _cancel_if_running(self) -> None:
        """Escape key handler — placeholder for future cancellation support."""
        # Organizer does not currently support mid-run cancellation;
        # this is reserved for a future CancellationToken pattern.
        pass
