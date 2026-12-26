#!/usr/bin/env bash
# Fetch the current WGN-TV "SEVEN DAY FORECAST" graphic (browser-free, via WordPress REST API).
# Exit 0 = ok (prints STATUS: UPDATED or STATUS: UNCHANGED); non-zero = failure, previous image kept.
# Writes <repo-root>/wgn-7day.jpg.
set -u
DIR="$(cd "$(dirname "$0")" && pwd)"
REPO_ROOT="$(cd "$DIR/.." && pwd)"
OUT="$REPO_ROOT/wgn-7day.jpg"
SRC_FILE="$DIR/last_source.txt"
python3 -c "import PIL" 2>/dev/null || pip install --break-system-packages -q pillow
python3 - "$DIR" "$OUT" <<'PY'
import json, re, sys, os, io, hashlib, urllib.request, shutil, datetime
DIR = sys.argv[1]
OUT = sys.argv[2]
BASE = "https://wgntv.com/wp-json/wp/v2"
UA = {"User-Agent": "Mozilla/5.0 (compatible; dakboard-weather-fetch/1.0)"}
def get(url, binary=False):
    import time
    last = None
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=40) as r:
                b = r.read()
            return b if binary else json.loads(b)
        except Exception as e:
            last = e; time.sleep(5 * (attempt + 1))
    raise last
def fail(msg):
    print("ERROR: " + msg, file=sys.stderr); sys.exit(2)

# Pages that WGN's weather team attaches the 7-day graphic to / embeds in:
#   328204 = /weather/ ("Chicago Weather"), 1065979 = /weather/forecast/ ("7-Day Forecast")
PAGES = [328204, 1065979]
cands = {}  # media id -> (date_gmt, source_url, why)
try:
    for pid in PAGES:
        # (a) media attached to the page (every upload there is a 7-day graphic)
        for m in get(f"{BASE}/media?parent={pid}&per_page=5&orderby=date&order=desc&_fields=id,date_gmt,source_url,mime_type"):
            if m.get("mime_type", "").startswith("image/"):
                cands[m["id"]] = (m["date_gmt"], m["source_url"], f"attached to page {pid}")
        # (b) the image actually embedded in the page body
        p = get(f"{BASE}/pages/{pid}?_fields=content")
        for mid in re.findall(r'wp-image-(\d+)', p["content"]["rendered"])[:1]:
            m = get(f"{BASE}/media/{mid}?_fields=id,date_gmt,source_url,mime_type")
            cands[m["id"]] = (m["date_gmt"], m["source_url"], f"embedded in page {pid}")
except Exception as e:
    fail(f"WGN REST API request failed: {e!r}")

def is_seven_day(data):
    import subprocess, tempfile
    fd, tmp = tempfile.mkstemp(suffix=".jpg")
    os.close(fd)
    try:
        open(tmp, "wb").write(data)
        r = subprocess.run(["tesseract", tmp, "-", "--psm", "11"], capture_output=True, text=True)
        t = re.sub(r"[^A-Za-z0-9]", "", r.stdout or "").upper()
        return "SEVENDAY" in t or ("SEVEN" in t and "FORECAST" in t and "DAY" in t)
    finally:
        try:
            os.unlink(tmp)
        except Exception:
            pass

# WGN sometimes posts the 7-day graphic on a daily weather article instead of
# attaching/embedding it on pages 328204 and 1065979, and those pages can also
# attach 9-day graphics. Scan recent uploads and OCR-confirm every candidate.
since = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=4)).strftime("%Y-%m-%dT%H:%M:%S")
try:
    recent = get(f"{BASE}/media?per_page=100&orderby=date&order=desc&after={since}&_fields=id,date_gmt,source_url,mime_type")
except Exception as e:
    fail(f"WGN REST API request failed: {e!r}")
from PIL import Image
for m in recent:
    if not str(m.get("mime_type", "")).startswith("image/"):
        continue
    src = m.get("source_url") or ""
    fname = src.split("?")[0].rsplit("/", 1)[-1].lower()
    if not (fname.startswith("snapshot") or fname.startswith("wx") or "day" in fname):
        continue
    try:
        data = get(src, binary=True)
        im = Image.open(io.BytesIO(data)); im.load()
        w, h = im.size
        if w < 1000 or abs(w / h - 16 / 9) > 0.05:
            continue
        if is_seven_day(data):
            cands[m["id"]] = (m["date_gmt"], src, "recent WGN media upload")
    except Exception:
        continue

confirmed = {}
for mid, info in list(cands.items()):
    try:
        data = get(info[1], binary=True)
        if is_seven_day(data):
            confirmed[mid] = info
    except Exception:
        continue
cands = confirmed
if not cands:
    fail("no 7-day graphic candidates found (page/media structure may have changed)")
mid, (dgmt, url, why) = max(cands.items(), key=lambda kv: kv[1][0])
url = url.split("?")[0]

src_file = os.path.join(DIR, "last_source.txt")
out = OUT
prev = open(src_file).read().split("\n")[0].strip() if os.path.exists(src_file) else ""
if prev == url and os.path.exists(out):
    print(f"STATUS: UNCHANGED\nSOURCE: {url}"); sys.exit(0)

try:
    data = get(url, binary=True)
except Exception as e:
    fail(f"download of {url} failed: {e!r}")
try:
    from PIL import Image
    im = Image.open(io.BytesIO(data)); im.load()
    w, h = im.size
except Exception as e:
    fail(f"downloaded file is not a valid image: {e!r}")
if w < 1000 or abs(w / h - 16 / 9) > 0.05:
    fail(f"candidate {url} is {w}x{h}, not a 16:9 graphic; refusing to replace the previous image")
# DAKboard-friendly JPEG (convert PNG evening graphics too)
buf = io.BytesIO(); im.convert("RGB").save(buf, "JPEG", quality=92, optimize=True)
tmp = out + ".tmp"
open(tmp, "wb").write(buf.getvalue()); os.replace(tmp, out)
local = datetime.datetime.fromisoformat(dgmt).replace(tzinfo=datetime.timezone.utc).astimezone(datetime.timezone(datetime.timedelta(hours=-6)))
open(src_file, "w").write(f"{url}\nmedia_id={mid}\nwgn_upload_utc={dgmt}\nfound_via={why}\nfetched_at={datetime.datetime.now().isoformat(timespec='seconds')}\nsha256={hashlib.sha256(buf.getvalue()).hexdigest()}\n")
print(f"STATUS: UPDATED\nSOURCE: {url}\nSIZE: {w}x{h}, {len(buf.getvalue())} bytes\nUPLOADED_UTC: {dgmt}")
PY
