# SoundSplice 🎵

**Isolate any stem from any MP3 — vocals, drums, bass, guitar, piano — with a single click.**

Powered by Meta's [Demucs](https://github.com/facebookresearch/demucs) AI model and a clean PyQt6 GUI.

---

## ✦ Features

| Feature | Detail |
|---|---|
| Stem separation | Vocals · Drums · Bass · Other (or + Guitar & Piano) |
| 3 AI models | Fast (htdemucs), Fine-tuned (htdemucs_ft), 6-stem (htdemucs_6s) |
| Drag & Drop | Drop an MP3 onto the app window |
| One-click playback | Play each stem from inside the app |
| Custom output folder | Choose where stems are saved |
| Live progress log | See exactly what Demucs is doing |

---

## 📋 Requirements

- **Python 3.9 – 3.12**
- **pip**
- ~3 GB disk space (PyTorch + Demucs models, downloaded on first run)
- GPU optional but speeds things up (CUDA or MPS on Apple Silicon)

---

## 🚀 Quick Start

### macOS / Linux

```bash
# 1. Open a terminal in this folder
cd path/to/audio-isolator

# 2. Make the script executable (first time only)
chmod +x run.sh

# 3. Run — installs everything automatically, then launches the GUI
./run.sh
```

### Windows

```
Double-click run.bat
```
or from Command Prompt / PowerShell:
```
cd path\to\audio-isolator
run.bat
```

---

## 🖥️ Manual Setup (if you prefer)

```bash
# Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Launch
python app.py
```

---

## 🎛️ Using the App — Step by Step

1. **Load an MP3** — drag & drop onto the drop zone, or click it to browse.
2. **Choose a model**:
   - `htdemucs` — fastest, 4 stems (Vocals, Drums, Bass, Other)
   - `htdemucs_ft` — fine-tuned, better quality, same 4 stems
   - `htdemucs_6s` — best quality, 6 stems (adds Guitar, Piano)
3. **Choose output folder** — defaults to `~/SoundSplit_Output`.
4. **Click "Separate Stems"** — the log shows live progress.
5. **When done**, stem cards appear at the bottom — click ▶ Play or 📂 Open.

> **First run note:** Demucs downloads its AI model (~300 MB – 1 GB) on first use. Subsequent runs are instant.

---

## 📁 Output Structure

```
~/SoundSplit_Output/
└── htdemucs/
    └── your_track_name/
        ├── vocals.mp3
        ├── drums.mp3
        ├── bass.mp3
        └── other.mp3
```

---

## ⚡ GPU Acceleration (optional)

By default Demucs uses CPU. For GPU acceleration:

**NVIDIA (CUDA):**
```bash
pip install torch torchaudio --index-url https://download.pytorch.org/whl/cu121
```

**Apple Silicon (MPS):** No extra steps — PyTorch uses MPS automatically on M1/M2/M3.

---

## 🛠️ Troubleshooting

| Problem | Fix |
|---|---|
| `demucs not found` | Run `pip install demucs` inside the venv |
| `No module named PyQt6` | Run `pip install PyQt6` |
| Very slow separation | Normal on CPU — a 3-min song takes ~5-10 min. Use GPU to speed up. |
| No output files | Check the log; ensure the output folder is writable |

---

## 📜 License

SoundSplit is MIT licensed. Demucs is MIT licensed (Meta AI Research).
