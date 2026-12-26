#!/usr/bin/env bash
# Render today's (America/Chicago) Jude New Year's Eve countdown image.
# Usage: ./update.sh [YYYY-MM-DD] [-o output.jpg]
# Writes <repo-root>/jude-countdown.jpg unless -o is given.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$SCRIPT_DIR"
python3 -c "import cv2, PIL, numpy" 2>/dev/null || pip install --break-system-packages -q opencv-python-headless pillow numpy
for f in bg_clean.png title_cutout.png LuckiestGuy-Regular.ttf; do
  [ -f "$f" ] || { echo "ERROR: missing $f"; exit 2; }
done
python3 render.py "$@"
echo "OUTPUT: $REPO_ROOT/jude-countdown.jpg"
