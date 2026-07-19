import os
import subprocess
import platform
import threading
from pathlib import Path
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

from core.separator import SeparationWorker, MODELS, STEM_LABELS
from gui.waveform_view import WaveformView

STEM_ICONS = {
    "vocals": "🎤", "drums": "🥁", "bass": "🎸",
    "other": "🎹",  "guitar": "🎸", "piano": "🎹",
}

BG       = "#0d0d0f"
SURFACE  = "#16161a"
BORDER   = "#2a2a35"
ACCENT   = "#7c6af7"
ACCENT2  = "#f75c7c"
TEXT     = "#e8e8f0"
MUTED    = "#6b6b80"
SUCCESS  = "#5ce65c"


def _open_path(path: str):
    system = platform.system()
    try:
        if system == "Darwin":
            subprocess.Popen(["open", path])
        elif system == "Windows":
            os.startfile(path)
        else:
            subprocess.Popen(["xdg-open", path])
    except Exception as e:
        messagebox.showerror("Error", str(e))


class MainWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("SoundSplit — Audio Source Separator")
        self.geometry("860x740")
        self.minsize(720, 620)
        self.configure(bg=BG)
        self._file_path = None
        self._output_dir = str(Path.home() / "SoundSplit_Output")
        self._worker = None
        self._build_ui()
        self.bind_all("<MouseWheel>", self._on_mousewheel)
        self.bind_all("<Button-4>", self._on_mousewheel)
        self.bind_all("<Button-5>", self._on_mousewheel)

    # ── UI ──────────────────────────────────────────────────────────────────

    def _build_ui(self):
        self._style()

        root = tk.Frame(self, bg=BG)
        root.pack(fill="both", expand=True, padx=32, pady=24)

        # Title
        tk.Label(root, text="SoundSplit", bg=BG, fg=ACCENT,
                 font=("Georgia", 26, "bold")).pack(anchor="w")
        tk.Label(root, text="Isolate every stem from any track — powered by Demucs AI",
                 bg=BG, fg=MUTED, font=("Segoe UI", 11)).pack(anchor="w", pady=(2, 14))

        self._divider(root)

        # Drop / file zone
        self._drop_frame = tk.Frame(root, bg=SURFACE, bd=0, highlightthickness=2,
                                    highlightbackground=BORDER, highlightcolor=ACCENT)
        self._drop_frame.pack(fill="x", pady=(12, 8))
        self._drop_lbl = tk.Label(
            self._drop_frame,
            text="Click to browse for an MP3 / WAV / FLAC file",
            bg=SURFACE, fg=MUTED, font=("Segoe UI", 12),
            cursor="hand2", pady=40
        )
        self._drop_lbl.pack(fill="x")
        self._drop_lbl.bind("<Button-1>", lambda _: self._browse_file())
        self._drop_frame.bind("<Button-1>", lambda _: self._browse_file())

        # Waveform Preview
        self._input_waveform = WaveformView(root, bg=SURFACE, fg=ACCENT, height=64)
        self._input_waveform.pack(fill="x", pady=(4, 12))

        # Model row
        mrow = tk.Frame(root, bg=BG)
        mrow.pack(fill="x", pady=6)
        tk.Label(mrow, text="Model:", bg=BG, fg=MUTED,
                 font=("Segoe UI", 11), width=8, anchor="w").pack(side="left")
        self._model_var = tk.StringVar(value=list(MODELS.keys())[0])
        combo = ttk.Combobox(mrow, textvariable=self._model_var,
                             values=list(MODELS.keys()), state="readonly", width=38)
        combo.pack(side="left", padx=(0, 12))
        combo.bind("<<ComboboxSelected>>", self._on_model_changed)
        self._model_desc = tk.Label(mrow, text=list(MODELS.values())[0]["description"],
                                    bg=BG, fg=MUTED, font=("Segoe UI", 10), anchor="w")
        self._model_desc.pack(side="left", fill="x", expand=True)

        # Output dir row
        orow = tk.Frame(root, bg=BG)
        orow.pack(fill="x", pady=6)
        tk.Label(orow, text="Output:", bg=BG, fg=MUTED,
                 font=("Segoe UI", 11), width=8, anchor="w").pack(side="left")
        self._out_lbl = tk.Label(orow, text=self._output_dir, bg=BG, fg=TEXT,
                                 font=("Segoe UI", 10), anchor="w")
        self._out_lbl.pack(side="left", fill="x", expand=True)
        tk.Button(orow, text="Change…", command=self._choose_output,
                  bg=SURFACE, fg=TEXT, relief="flat", padx=10,
                  font=("Segoe UI", 10), cursor="hand2").pack(side="right")

        self._divider(root)

        # Separate button
        self._split_btn = tk.Button(
            root, text="✦  Separate Stems", state="disabled",
            command=self._run_separation,
            bg=ACCENT, fg="white", relief="flat",
            font=("Georgia", 13, "bold"), pady=12, cursor="hand2"
        )
        self._split_btn.pack(fill="x", pady=(10, 6))

        # Progress bar
        self._progress_var = tk.DoubleVar(value=0)
        self._pbar = ttk.Progressbar(root, variable=self._progress_var,
                                     maximum=100, length=400)
        self._pbar.pack(fill="x", pady=(0, 6))
        self._pbar.pack_forget()  # hidden until needed

        # Log
        log_frame = tk.Frame(root, bg=SURFACE, highlightthickness=1,
                             highlightbackground=BORDER)
        log_frame.pack(fill="x", pady=(0, 12))
        self._log = tk.Text(log_frame, height=7, bg=SURFACE, fg=MUTED,
                            font=("Consolas", 10), relief="flat",
                            insertbackground=TEXT, wrap="word",
                            state="disabled", padx=10, pady=8)
        sb = ttk.Scrollbar(log_frame, command=self._log.yview)
        self._log.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self._log.pack(fill="x")

        self._divider(root)

        # Stems label
        tk.Label(root, text="Output Stems", bg=BG, fg=TEXT,
                 font=("Georgia", 13, "bold")).pack(anchor="w", pady=(8, 6))

        # Scrollable stem cards area
        canvas_frame = tk.Frame(root, bg=BG)
        canvas_frame.pack(fill="both", expand=True)
        self._canvas = tk.Canvas(canvas_frame, bg=BG, bd=0,
                                 highlightthickness=0)
        sc_sb = ttk.Scrollbar(canvas_frame, orient="vertical",
                              command=self._canvas.yview)
        self._canvas.configure(yscrollcommand=sc_sb.set)
        sc_sb.pack(side="right", fill="y")
        self._canvas.pack(side="left", fill="both", expand=True)
        self._cards_frame = tk.Frame(self._canvas, bg=BG)
        self._canvas_window = self._canvas.create_window(
            (0, 0), window=self._cards_frame, anchor="nw"
        )
        self._cards_frame.bind("<Configure>", self._on_cards_resize)
        self._canvas.bind("<Configure>", self._on_canvas_resize)

    def _style(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure("TCombobox", fieldbackground=SURFACE, background=SURFACE,
                    foreground=TEXT, selectbackground=ACCENT,
                    selectforeground="white", bordercolor=BORDER,
                    arrowcolor=TEXT)
        s.configure("Horizontal.TProgressbar", troughcolor=SURFACE,
                    background=ACCENT, bordercolor=BORDER, lightcolor=ACCENT,
                    darkcolor=ACCENT2)
        s.configure("TScrollbar", background=SURFACE, troughcolor=BG,
                    bordercolor=BG, arrowcolor=MUTED)

    def _divider(self, parent):
        tk.Frame(parent, bg=BORDER, height=1).pack(fill="x", pady=8)

    def _on_cards_resize(self, event):
        self._canvas.configure(scrollregion=self._canvas.bbox("all"))

    def _on_canvas_resize(self, event):
        self._canvas.itemconfig(self._canvas_window, width=event.width)

    # ── Callbacks ───────────────────────────────────────────────────────────

    def _browse_file(self):
        path = filedialog.askopenfilename(
            title="Select audio file",
            filetypes=[("Audio Files", "*.mp3 *.wav *.flac"), ("All files", "*.*")]
        )
        if path:
            self._file_path = path
            name = Path(path).name
            size_mb = os.path.getsize(path) / 1_048_576
            self._drop_lbl.configure(
                text=f"🎵  {name}   ({size_mb:.1f} MB)  •  ready to split",
                fg=TEXT
            )
            self._drop_frame.configure(highlightbackground=ACCENT)
            self._split_btn.configure(state="normal")
            self._log_msg(f"Loaded: {path}")
            self._input_waveform.load_async(path)

    def _on_model_changed(self, _event=None):
        info = MODELS[self._model_var.get()]
        self._model_desc.configure(text=info["description"])

    def _choose_output(self):
        d = filedialog.askdirectory(title="Choose Output Directory",
                                    initialdir=self._output_dir)
        if d:
            self._output_dir = d
            self._out_lbl.configure(text=d)

    def _run_separation(self):
        if not self._file_path:
            return
        model_id = MODELS[self._model_var.get()]["id"]
        os.makedirs(self._output_dir, exist_ok=True)

        self._split_btn.configure(state="disabled")
        self._pbar.pack(fill="x", pady=(0, 6))
        self._progress_var.set(0)
        self._clear_cards()
        self._log_msg("Starting separation…")

        self._worker = SeparationWorker(
            self._file_path, model_id, self._output_dir
        )
        self._worker.progress.connect(self._on_progress_msg)
        self._worker.percent.connect(self._on_percent)
        self._worker.finished.connect(self._on_finished)
        self._worker.error.connect(self._on_error)
        self._worker.start()

    def _on_progress_msg(self, msg: str):
        self.after(0, lambda: self._log_msg(msg))

    def _on_percent(self, val: int):
        self.after(0, lambda: self._progress_var.set(val))

    def _on_finished(self, output_files: list):
        def _update():
            self._split_btn.configure(state="normal")
            self._log_msg(f"✓ Separated into {len(output_files)} stems.")
            for f in output_files:
                self._add_stem_card(f)
        self.after(0, _update)

    def _on_error(self, msg: str):
        def _update():
            self._split_btn.configure(state="normal")
            self._pbar.pack_forget()
            self._log_msg(f"ERROR: {msg}")
            messagebox.showerror("Separation Error", msg)
        self.after(0, _update)

    # ── Helpers ─────────────────────────────────────────────────────────────

    def _log_msg(self, msg: str):
        self._log.configure(state="normal")
        self._log.insert("end", msg + "\n")
        self._log.see("end")
        self._log.configure(state="disabled")

    def _clear_cards(self):
        for w in self._cards_frame.winfo_children():
            w.destroy()

    def _add_stem_card(self, file_path: str):
        stem_key = Path(file_path).stem.lower()
        icon  = STEM_ICONS.get(stem_key, "🎵")
        label = STEM_LABELS.get(stem_key, stem_key.title())

        card = tk.Frame(self._cards_frame, bg=SURFACE,
                        highlightthickness=1, highlightbackground=BORDER)
        card.pack(fill="x", padx=4, pady=4)

        inner = tk.Frame(card, bg=SURFACE)
        inner.pack(fill="x", padx=14, pady=10)

        tk.Label(inner, text=icon, bg=SURFACE, fg=TEXT,
                 font=("Segoe UI Emoji", 20)).pack(side="left", padx=(0, 12))

        text_col = tk.Frame(inner, bg=SURFACE)
        text_col.pack(side="left", fill="x", expand=True)
        tk.Label(text_col, text=label, bg=SURFACE, fg=TEXT,
                 font=("Segoe UI", 12, "bold"), anchor="w").pack(anchor="w")
        tk.Label(text_col, text=Path(file_path).name, bg=SURFACE, fg=MUTED,
                 font=("Consolas", 9), anchor="w").pack(anchor="w")

        btn_frame = tk.Frame(inner, bg=SURFACE)
        btn_frame.pack(side="right")

        def play(p=file_path): _open_path(p)
        def open_folder(p=file_path): _open_path(str(Path(p).parent))

        tk.Button(btn_frame, text="▶ Play", command=play,
                  bg=ACCENT, fg="white", relief="flat", padx=10, pady=4,
                  font=("Segoe UI", 10), cursor="hand2").pack(side="left", padx=4)
        tk.Button(btn_frame, text="📂 Folder", command=open_folder,
                  bg=SURFACE, fg=TEXT, relief="flat", padx=10, pady=4,
                  font=("Segoe UI", 10), cursor="hand2",
                  highlightthickness=1, highlightbackground=BORDER).pack(side="left")

        # Visual waveform preview for the stem
        if "vocals" in stem_key:
            wave_color = ACCENT
        elif "drums" in stem_key:
            wave_color = ACCENT2
        elif "bass" in stem_key:
            wave_color = SUCCESS
        elif "guitar" in stem_key:
            wave_color = "#f7a35c"
        elif "piano" in stem_key:
            wave_color = "#8085e9"
        else:
            wave_color = TEXT

        wave_view = WaveformView(card, bg=SURFACE, fg=wave_color, height=40)
        wave_view.pack(fill="x", padx=14, pady=(0, 10))
        wave_view.load_async(file_path)

    def _on_mousewheel(self, event):
        try:
            widget = self.winfo_containing(event.x_root, event.y_root)
        except Exception:
            widget = None

        if widget == self._log:
            if event.num == 4:
                self._log.yview_scroll(-1, "units")
            elif event.num == 5:
                self._log.yview_scroll(1, "units")
            else:
                self._log.yview_scroll(int(-1 * (event.delta / 120)), "units")
        else:
            if event.num == 4:
                self._canvas.yview_scroll(-1, "units")
            elif event.num == 5:
                self._canvas.yview_scroll(1, "units")
            else:
                self._canvas.yview_scroll(int(-1 * (event.delta / 120)), "units")
