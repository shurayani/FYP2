#!/usr/bin/env bash
# Builds the IPECS desktop app on macOS / Linux. Run setup_mac_linux.sh once before this.
# Result: desktop/dist/IPECS/IPECS (Linux) or desktop/dist/IPECS.app (macOS)
set -e
cd "$(dirname "$0")/.."
[ -f .venv/bin/activate ] || { echo "Please run setup_mac_linux.sh first."; exit 1; }
source .venv/bin/activate
python -m pip install -r requirements.txt -r desktop/requirements-desktop.txt
python -m PyInstaller --noconfirm --clean desktop/ipecs.spec --distpath desktop/dist --workpath desktop/build

if [ "$(uname)" = "Darwin" ]; then HOME_DIR="$HOME/Library/Application Support/IPECS"; else HOME_DIR="${XDG_DATA_HOME:-$HOME/.local/share}/IPECS"; fi
mkdir -p "$HOME_DIR/data" "$HOME_DIR/receipts"
[ -f "$HOME_DIR/.env" ] || { [ -f .env ] && cp .env "$HOME_DIR/.env"; } || true
if [ ! -f "$HOME_DIR/data/ipecs.db" ] && [ -f data/ipecs.db ]; then
  cp data/ipecs.db "$HOME_DIR/data/"; cp -R receipts/. "$HOME_DIR/receipts/"
  cp data/*.txt data/settings.json "$HOME_DIR/data/" 2>/dev/null || true
  echo "Copied your existing database and receipt images to $HOME_DIR"
fi
echo "Done. App is in desktop/dist/"
