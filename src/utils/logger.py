#!/usr/bin/env python3
"""
CleanSweep — Tkinter-compatible logging handler.

Provides :class:`TkinterLogHandler`, a :class:`logging.Handler` subclass
that appends formatted log records to a ``tk.Text`` or
``tkinter.scrolledtext.ScrolledText`` widget with level-appropriate colour
highlighting.

All widget mutations are dispatched through ``widget.after(0, ...)`` so the
handler is safe to call from any thread without violating Tkinter's
single-thread UI model.

Usage::

    import logging
    import tkinter as tk
    from tkinter.scrolledtext import ScrolledText
    from src.utils.logger import TkinterLogHandler

    root = tk.Tk()
    log_box = ScrolledText(root, state="disabled")
    log_box.pack()

    TkinterLogHandler.configure_tags(log_box)

    handler = TkinterLogHandler(log_box)
    handler.setLevel(logging.DEBUG)
    logging.getLogger().addHandler(handler)
"""

import logging
from typing import TYPE_CHECKING

# Avoid importing tkinter at module level so the rest of the backend can be
# imported and tested in headless environments (e.g., CI without a display).
if TYPE_CHECKING:
    import tkinter as tk

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Level → tag name mapping (tags are configured on the widget separately)
# ---------------------------------------------------------------------------
_LEVEL_TAG: dict[int, str] = {
    logging.DEBUG:    "log_debug",
    logging.INFO:     "log_info",
    logging.WARNING:  "log_warning",
    logging.ERROR:    "log_error",
    logging.CRITICAL: "log_error",   # critical shares the error colour
}

# Colour values used when configuring tags on the widget.
_TAG_COLOURS: dict[str, str] = {
    "log_debug":   "#A0A0A0",  # grey
    "log_info":    "#FFFFFF",  # white
    "log_warning": "#FFD700",  # gold/yellow
    "log_error":   "#FF6B6B",  # soft red
}


class TkinterLogHandler(logging.Handler):
    """A :class:`logging.Handler` that writes coloured output to a Tkinter text widget.

    Each log record is appended to the widget on the Tkinter main-thread event
    loop via ``widget.after(0, callback)``, making this handler safe to use
    from background threads.

    The widget's state is temporarily set to ``NORMAL`` for the insert
    operation and then restored to ``DISABLED`` so the user cannot edit the
    log content directly.

    Args:
        text_widget: A ``tk.Text`` or ``ScrolledText`` instance.  The caller
                     is responsible for calling
                     :meth:`configure_tags` on the widget before the first
                     log record arrives.
        level:       Minimum log level passed through to the parent
                     ``logging.Handler.__init__``.  Defaults to ``NOTSET``
                     (all records accepted).
    """

    def __init__(self, text_widget: "tk.Text", level: int = logging.NOTSET) -> None:
        super().__init__(level)
        self._widget = text_widget

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def emit(self, record: logging.LogRecord) -> None:
        """Format *record* and schedule its insertion into the text widget.

        This method is called by the logging framework for every record that
        passes the handler's level and filter chain.  The actual widget update
        is deferred to the Tkinter event loop via ``widget.after(0, ...)`` to
        ensure thread safety.

        Args:
            record: The log record to display.
        """
        try:
            # Format the record into a final string before leaving this thread.
            message = self.format(record)
            tag = _LEVEL_TAG.get(record.levelno, "log_info")

            # Schedule the UI update on the main thread.
            self._widget.after(0, self._append, message, tag)
        except Exception:
            # Never let a logging handler crash the application.
            self.handleError(record)

    @staticmethod
    def configure_tags(text_widget: "tk.Text") -> None:
        """Configure foreground colour tags on *text_widget*.

        This **must** be called on the main Tkinter thread, once, before any
        log records are emitted.  It is a ``staticmethod`` so callers can
        invoke it without constructing a handler instance (e.g., during widget
        initialisation).

        Tags configured:

        ============= ========= ===========
        Tag name      Colour     Log levels
        ============= ========= ===========
        log_debug     #A0A0A0   DEBUG
        log_info      #FFFFFF   INFO
        log_warning   #FFD700   WARNING
        log_error     #FF6B6B   ERROR / CRITICAL
        ============= ========= ===========

        Args:
            text_widget: The widget on which tags will be configured.
        """
        for tag_name, colour in _TAG_COLOURS.items():
            text_widget.tag_configure(tag_name, foreground=colour)
        logger.debug("Configured %d log colour tags on text widget", len(_TAG_COLOURS))

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _append(self, message: str, tag: str) -> None:
        """Insert *message* into the text widget with the given *tag*.

        This method runs on the Tkinter main thread (scheduled via
        ``widget.after``).  It temporarily enables the widget for editing,
        appends the line, and re-disables it.

        Args:
            message: The fully formatted log string.
            tag:     The tag name whose foreground colour will be applied.
        """
        try:
            import tkinter as tk

            self._widget.configure(state=tk.NORMAL)
            self._widget.insert(tk.END, message + "\n", tag)
            # Auto-scroll to the latest entry.
            self._widget.see(tk.END)
            self._widget.configure(state=tk.DISABLED)
        except Exception:
            # Widget may have been destroyed; silently swallow the error so
            # the logging call does not propagate an exception to the caller.
            pass
