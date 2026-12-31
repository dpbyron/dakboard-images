# dakboard-images

Permanent, auto-updating images for Don's kitchen DAKboard.

## Live images

These raw GitHub URLs stay the same as the files are refreshed on `main`:

- Jude countdown: https://raw.githubusercontent.com/dpbyron/dakboard-images/main/jude-countdown.jpg
- WGN 7-day forecast: https://raw.githubusercontent.com/dpbyron/dakboard-images/main/wgn-7day.jpg

## How updates work

GitHub Actions (`.github/workflows/update-dakboard.yml`) refreshes the images on a schedule. Cron times are UTC and target Central Time:

- Jude countdown: daily at `07:00` UTC (~1:00 AM CT). `jude-countdown/update.sh` renders the graphic with `America/Chicago`.
- WGN 7-day forecast: daily at `12:00` UTC, `16:15` UTC, and `02:15` UTC (~6:00 AM CT, ~10:15 AM CT, and ~8:15 PM CT). `wgn-dakboard/update.sh` fetches the current WGN-TV seven-day graphic. Besides the two weather pages, it checks recent WGN uploads and uses Tesseract OCR to recognize a seven-day graphic posted on a daily weather article.

The workflow can also be started manually with **workflow_dispatch**, which refreshes both images. It commits `jude-countdown.jpg` and/or `wgn-7day.jpg` to `main` only when a file actually changed, so DAKboard can keep using the same URLs.

Source scripts and assets live in `jude-countdown/` and `wgn-dakboard/`. The live JPEGs are kept at the repository root.

## Jude countdown themes

Dates are America/Chicago calendar days.

- **Through December 31, 2026:** New Year's Eve theme. On NYE the graphic reads `IT'S NEW YEAR'S EVE!`.
- **January 1 through February 13, 2027:** Valentine's Day and Super Bowl LXI countdown. January 1 shows `44 DAYS TILL VALENTINE'S DAY & THE SUPER BOWL!`. February 13 uses the singular `1 DAY`.
- **February 14, 2027 and after:** day-of graphic, `IT'S VALENTINE'S DAY & SUPER BOWL SUNDAY!`. The count never goes negative; this plate stays up until a new theme is chosen.

Super Bowl LXI is Sunday, February 14, 2027 at SoFi Stadium in Inglewood, CA, kickoff 5:30 PM CT on ABC/ESPN. The secondary band uses the official Super Bowl LXI logo from the public Wikimedia/Wikipedia file `Super Bowl LXI Logo.svg` (NFL artwork) for this private kitchen display.

Render a specific date with:

```bash
./jude-countdown/update.sh 2027-01-01 -o /tmp/jude-jan1.jpg
python3 jude-countdown/test_render.py
```
