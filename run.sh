#!/usr/bin/env bash
# ─────────────────────────────────────────────────────────────────────────────
# SoundSplit — one-shot setup & launch script (macOS / Linux)
# ─────────────────────────────────────────────────────────────────────────────
set -e

VENV_DIR=".venv"

echo ""
echo "  ┌──────────────────────────────────────┐"
echo "  │        SoundSplit  ✦  Setup          │"
echo "  └──────────────────────────────────────┘"
echo ""

# 1. Python check
if ! command -v python3 &>/dev/null; then
    echo "❌  Python 3 not found. Install it from https://python.org"
    exit 1
fi
PY_VER=$(python3 -c "import sys; print(sys.version_info[:2])")
echo "✔  Python found: $(python3 --version)"

# 2. Create virtualenv if missing
if [ ! -d "$VENV_DIR" ]; then
    echo "→  Creating virtual environment…"
    python3 -m venv "$VENV_DIR"
fi

source "$VENV_DIR/bin/activate"

# 3. Upgrade pip quietly
echo "→  Upgrading pip…"
pip install --upgrade pip -q

# 4. Install dependencies
echo "→  Installing dependencies (this may take a few minutes on first run)…"
pip install -r requirements.txt -q

echo ""
echo "✔  All dependencies installed."
echo "→  Launching SoundSplit…"
echo ""

python app.py
