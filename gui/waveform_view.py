import threading
import tkinter as tk

from core.logger import get_logger
from core.waveform import WaveformError, compute_envelope, load_waveform

log = get_logger("waveform_view")


class WaveformView(tk.Canvas):
    """
    A tkinter Canvas that renders a min/max waveform envelope for an audio file.

    Decoding + envelope computation happen on a background thread so the UI
    never freezes; the result is marshaled back onto the Tk main thread via
    `after()` before drawing. Cached samples are kept to support dynamic scaling on resize.
    """

    def __init__(self, parent, bg, fg, height=64, **kwargs):
        super().__init__(parent, bg=bg, height=height, highlightthickness=0, **kwargs)
        self._fg = fg
        self._bg = bg
        self._samples = None
        self._envelope = None
        self._token = 0  # guards against a stale background load overwriting a newer one
        self.bind("<Configure>", lambda _e: self._on_configure())
        self._placeholder("No file loaded")

    # ── Public API ──────────────────────────────────────────────────────────

    def load_async(self, path: str, on_error=None):
        """Kick off a background decode + draw for `path`. Cancels any in-flight load."""
        self._token += 1
        my_token = self._token
        self._samples = None
        self._envelope = None
        self._placeholder("Loading waveform…")

        # Read widget geometry on the main thread — tkinter widget calls
        # (even read-only ones like winfo_width) are not safe to make from
        # a background thread.
        w = self.winfo_width()
        cols = w if w > 1 else 300

        def worker():
            try:
                samples = load_waveform(path)
                envelope = compute_envelope(samples, cols)
                self.after(0, lambda: self._on_loaded(my_token, samples, envelope))
            except WaveformError as e:
                log.warning("Waveform preview unavailable for %s: %s", path, e)
                self.after(0, lambda: self._on_error(my_token, str(e), on_error))
            except Exception as e:
                log.exception("Unexpected waveform error for %s", path)
                self.after(0, lambda: self._on_error(my_token, str(e), on_error))

        threading.Thread(target=worker, daemon=True).start()

    def clear(self):
        self._token += 1
        self._samples = None
        self._envelope = None
        self._placeholder("No file loaded")

    # ── Internal ────────────────────────────────────────────────────────────

    def _on_loaded(self, token, samples, envelope):
        if token != self._token:
            return  # a newer load superseded this one
        self._samples = samples
        self._envelope = envelope
        self._redraw()

    def _on_error(self, token, msg, on_error):
        if token != self._token:
            return
        self._samples = None
        self._envelope = None
        self._placeholder("Preview unavailable")
        if on_error:
            on_error(msg)

    def _placeholder(self, text: str):
        self.delete("all")
        w = self.winfo_width() or 300
        h = self.winfo_height() or 64
        self.create_text(w // 2, h // 2, text=text, fill=self._fg, font=("Segoe UI", 9))

    def _on_configure(self):
        # Dynamically recompute the envelope from cached samples if available
        if self._samples is not None:
            w = self.winfo_width()
            cols = w if w > 1 else 300
            self._envelope = compute_envelope(self._samples, cols)
        self._redraw()

    def _redraw(self):
        if self._envelope is None:
            self._placeholder("No file loaded")
            return

        self.delete("all")
        w = self.winfo_width()
        h = self.winfo_height()
        if w <= 1 or h <= 1:
            return

        mid = h / 2
        n = len(self._envelope)
        if n == 0:
            return

        col_width = w / n
        line_width = max(1, int(col_width) + 1)
        for i, (mn, mx) in enumerate(self._envelope):
            x = i * col_width
            y1 = mid - (mx * mid * 0.9)
            y2 = mid - (mn * mid * 0.9)
            if y2 - y1 < 1:
                y1, y2 = mid - 1, mid + 1
            self.create_line(x, y1, x, y2, fill=self._fg, width=line_width)
