#!/bin/bash
# Double-click to run. First run creates a local environment and installs PyMuPDF.
cd "$(dirname "$0")"
if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 is not installed. Get it from https://www.python.org/downloads/"
  read -p "Press Enter to close..."; exit 1
fi
if [ ! -x .venv/bin/python ]; then
  echo "First run: setting up (one time only)..."
  python3 -m venv .venv && .venv/bin/python -m pip install -q --upgrade pip && \
  .venv/bin/python -m pip install -q -r requirements.txt || { read -p "Setup failed. Press Enter..."; exit 1; }
fi
.venv/bin/python pdf2img.py "$@"
