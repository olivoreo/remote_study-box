#!/bin/zsh
cd "$(dirname "$0")" || exit 1

echo "Close or disconnect Thonny before starting!"

if command -v python3 >/dev/null 2>&1; then
  PY="python3"
elif command -v python >/dev/null 2>&1; then
  PY="python"
else
  echo "[ERROR] Python 3 is not installed on this Mac."
  echo "Install from https://www.python.org/downloads/ or via Homebrew: brew install python"
  exit 1
fi

"$PY" -c "import serial" 2>/dev/null || "$PY" -m pip install pyserial
"$PY" pc_panel.py
