#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -U pip
python -m pip install -r requirements.txt
python -m unittest discover -s tests -p 'test*.py'
python -m PyInstaller --noconfirm --clean --windowed --name FinAgent --collect-all cv2 --collect-all pytesseract app.py
echo "Готово: $(pwd)/dist/FinAgent.app"
