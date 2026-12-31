#!/usr/bin/env bash
# Render today's (America/Chicago) Jude countdown image.
# Through Dec 31, 2026 CT this is the New Year's Eve graphic.
# From Jan 1, 2027 CT it counts down to Valentine's Day and Super Bowl LXI.
# Usage: ./update.sh [YYYY-MM-DD] [-o output.jpg]
# Writes <repo-root>/jude-countdown.jpg unless -o is given.
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$SCRIPT_DIR"
python3 -c "import cv2, PIL, numpy" 2>/dev/null || pip install --break-system-packages -q opencv-python-headless pillow numpy
for f in bg_clean.png bg_valentines.png title_cutout.png super_bowl_lxi_logo.png LuckiestGuy-Regular.ttf Montserrat-Black.ttf Montserrat-ExtraBold.ttf Montserrat-Bold.ttf; do
  [ -f "$f" ] || { echo "ERROR: missing $f"; exit 2; }
done
python3 render.py "$@"
echo "OUTPUT: $REPO_ROOT/jude-countdown.jpg"
