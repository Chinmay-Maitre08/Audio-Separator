import os
import subprocess
import threading
from pathlib import Path


STEM_LABELS = {
    "vocals": "Vocals",
    "drums":  "Drums",
    "bass":   "Bass",
    "other":  "Other Instruments",
    "guitar": "Guitar",
    "piano":  "Piano",
}

MODELS = {
    "htdemucs (4 stems — fast)": {
        "id": "htdemucs",
        "stems": ["vocals", "drums", "bass", "other"],
        "description": "Fastest model. Splits into Vocals, Drums, Bass, Other.",
    },
    "htdemucs_ft (4 stems — fine-tuned)": {
        "id": "htdemucs_ft",
        "stems": ["vocals", "drums", "bass", "other"],
        "description": "Fine-tuned for better quality. Same 4 stems.",
    },
    "htdemucs_6s (6 stems — best quality)": {
        "id": "htdemucs_6s",
        "stems": ["vocals", "drums", "bass", "other", "guitar", "piano"],
        "description": "Best separation. Splits into 6 stems including Guitar and Piano.",
    },
}


class _Signal:
    """Minimal signal/slot replacement (no Qt needed)."""
    def __init__(self):
        self._slots = []

    def connect(self, fn):
        self._slots.append(fn)

    def emit(self, *args):
        for fn in self._slots:
            fn(*args)


class SeparationWorker(threading.Thread):
    def __init__(self, mp3_path: str, model_id: str, output_dir: str):
        super().__init__(daemon=True)
        self.mp3_path   = mp3_path
        self.model_id   = model_id
        self.output_dir = output_dir

        self.progress = _Signal()   # str
        self.percent  = _Signal()   # int 0-100
        self.finished = _Signal()   # list[str]
        self.error    = _Signal()   # str

    def run(self):
        try:
            self.progress.emit("Initialising Demucs…")
            self.percent.emit(5)

            cmd = [
                "python", "-m", "demucs",
                "--mp3",
                "-n", self.model_id,
                "-o", self.output_dir,
                self.mp3_path,
            ]

            self.progress.emit(f"Running model '{self.model_id}'…")
            self.percent.emit(15)

            proc = subprocess.Popen(
                cmd,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
            )

            fake_pct = 15
            output_iter = proc.stdout if proc.stdout is not None else []
            for line in output_iter:
                line = line.strip()
                if line:
                    self.progress.emit(line)
                    if fake_pct < 90:
                        fake_pct += 2
                        self.percent.emit(fake_pct)

            proc.wait()
            if proc.returncode != 0:
                self.error.emit("Demucs exited with an error. See the log above.")
                return

            self.percent.emit(92)
            self.progress.emit("Locating output files…")

            track_name = Path(self.mp3_path).stem
            stem_dir   = Path(self.output_dir) / self.model_id / track_name

            output_files = []
            if stem_dir.exists():
                for f in sorted(stem_dir.iterdir()):
                    if f.suffix in (".mp3", ".wav", ".flac"):
                        output_files.append(str(f))

            if not output_files:
                self.error.emit(f"No output files found in:\n{stem_dir}")
                return

            self.percent.emit(100)
            self.progress.emit("Done! ✓")
            self.finished.emit(output_files)

        except FileNotFoundError:
            self.error.emit(
                "Demucs not found.\nMake sure your venv is active and run:\n"
                "  pip install demucs --cache-dir C:\\pip-cache"
            )
        except Exception as e:
            self.error.emit(str(e))
