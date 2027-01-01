#!/usr/bin/env python3
import sys, datetime, math, os
from zoneinfo import ZoneInfo
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(HERE)
SCALE = 0.70
FONT = os.path.join(HERE, "LuckiestGuy-Regular.ttf")
MONT_BLACK = os.path.join(HERE, "Montserrat-Black.ttf")
MONT_EXTRABOLD = os.path.join(HERE, "Montserrat-ExtraBold.ttf")
MONT_BOLD = os.path.join(HERE, "Montserrat-Bold.ttf")
NAVY = (8, 16, 42)
WHITE = (255, 255, 255)
CHAMPAGNE = (255, 244, 214)
GOLD_TOP = (255, 228, 132)
GOLD_BOT = (206, 142, 28)
BURGUNDY = (62, 8, 22)
BLUSH = (255, 228, 234)
ROSE_TOP = (255, 214, 224)
ROSE_BOT = (214, 64, 98)

# America/Chicago calendar dates. New Year's Eve art stays through Dec 31, 2026
# so a merge on that day cannot change the live graphic.
VALENTINE_THEME_START = datetime.date(2027, 1, 1)
VALENTINE_SUPER_BOWL = datetime.date(2027, 2, 14)
CHI = ZoneInfo("America/Chicago")
# Kitchen DAKboard crops ~5-6% off each side. Keep meaningful content inside
# a centered safe zone with at least this much horizontal margin.
H_SAFE_MARGIN = 0.10


def chicago_today():
    return datetime.datetime.now(CHI).date()


def safe_horizontal_bounds(width):
    """Inclusive [left, right] pixels with at least H_SAFE_MARGIN on each side."""
    left = int(math.ceil(width * H_SAFE_MARGIN - 1e-9))
    right = int(math.floor(width * (1.0 - H_SAFE_MARGIN) + 1e-9)) - 1
    return left, right


def safe_content_width(width):
    left, right = safe_horizontal_bounds(width)
    return right - left + 1


def save_plate(bg, out_path):
    rgb = bg.convert("RGB")
    if str(out_path).lower().endswith(".png"):
        rgb.save(out_path)
    else:
        rgb.save(out_path, quality=92)


def theme_for(today):
    if today < VALENTINE_THEME_START:
        return "nye"
    return "valentines"


def days_info(today):
    nye = datetime.date(today.year, 12, 31)
    if today == nye:
        return 0
    if today > nye:
        nye = datetime.date(today.year + 1, 12, 31)
    return (nye - today).days


def valentine_days(today):
    """Days until Feb 14, 2027. Never negative: day-of and later return 0."""
    return max(0, (VALENTINE_SUPER_BOWL - today).days)


def valentine_copy(today):
    days = valentine_days(today)
    if days <= 0:
        return {
            "days": 0,
            "headline": "IT'S VALENTINE'S DAY & SUPER BOWL SUNDAY!",
            "day_word": None,
        }
    unit = "DAY" if days == 1 else "DAYS"
    return {
        "days": days,
        "headline": f"{days} {unit} TILL VALENTINE'S DAY & THE SUPER BOWL!",
        "day_word": unit,
    }


def text_mask(text, font, pad=60):
    tmp = Image.new("L", (10, 10))
    d = ImageDraw.Draw(tmp)
    box = d.textbbox((0, 0), text, font=font)
    w, h = box[2] - box[0], box[3] - box[1]
    m = Image.new("L", (w + 2 * pad, h + 2 * pad), 0)
    ImageDraw.Draw(m).text((pad - box[0], pad - box[1]), text, font=font, fill=255)
    return m

def dilate(mask_l, px):
    if px <= 0:
        return mask_l
    a = np.array(mask_l)
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * px + 1, 2 * px + 1))
    return Image.fromarray(cv2.dilate(a, k))

def styled_text(text, size, fill="gold", inner=None, outer=None, shadow=True,
                outline=None, inner_col=None, grad_top=None, grad_bot=None,
                font_path=None, shadow_offset=(16, 18), shadow_blur=6):
    """Return RGBA image of text with champagne inner outline + midnight-navy outer outline."""
    font = ImageFont.truetype(font_path or FONT, size)
    inner = inner if inner is not None else max(3, int(size * 0.045))
    outer = outer if outer is not None else max(4, int(size * 0.075))
    m = text_mask(text, font)
    m_in = dilate(m, inner)
    m_out = dilate(m_in, outer)
    W, H = m.size
    canvas = Image.new("RGBA", (W + 20, H + 20), (0, 0, 0, 0))
    if shadow:
        sh = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
        dark = Image.new("RGBA", m_out.size, (2, 6, 18, 170))
        sh.paste(dark, shadow_offset, m_out)
        sh = sh.filter(ImageFilter.GaussianBlur(shadow_blur))
        canvas.alpha_composite(sh)
    outer_col = outline if outline is not None else NAVY
    g = Image.new("RGBA", m_out.size, outer_col + (255,))
    canvas.paste(g, (8, 8), m_out)
    if inner_col is None:
        inner_col = CHAMPAGNE if fill == "gold" else WHITE
    wte = Image.new("RGBA", m_in.size, inner_col + (255,))
    canvas.paste(wte, (8, 8), m_in)
    if fill == "gold":
        top = grad_top if grad_top is not None else GOLD_TOP
        bot = grad_bot if grad_bot is not None else GOLD_BOT
        grad = np.zeros((H, W, 4), np.uint8)
        ys = np.linspace(0, 1, H)[:, None]
        for c in range(3):
            grad[..., c] = (top[c] * (1 - ys) + bot[c] * ys).astype(np.uint8)
        grad[..., 3] = np.array(m)
        canvas.alpha_composite(Image.fromarray(grad), (8, 8))
    else:
        col = WHITE if fill == "white" else (BLUSH if fill == "blush" else NAVY)
        f = Image.new("RGBA", m.size, col + (255,))
        canvas.paste(f, (8, 8), m)
    bb = canvas.getbbox()
    return canvas.crop(bb)


def paste_title(bg, scale=SCALE, ty=14):
    title = Image.open(os.path.join(HERE, "title_cutout.png")).convert("RGBA")
    tw, th = title.size
    nw, nh = int(round(tw * scale)), int(round(th * scale))
    # Leave room for the drop shadow so the title stays inside the safe zone.
    max_w = max(1, safe_content_width(bg.width) - 16)
    if nw > max_w:
        shrink = max_w / nw
        nw, nh = max(1, int(round(nw * shrink))), max(1, int(round(nh * shrink)))
    t = title.resize((nw, nh), Image.LANCZOS)
    sh_a = t.split()[3].point(lambda v: int(v * 0.35))
    shadow = Image.new("RGBA", t.size, (4, 8, 22, 0)); shadow.putalpha(sh_a)
    shadow = shadow.filter(ImageFilter.GaussianBlur(7))
    tx = (bg.width - nw) // 2
    bg.alpha_composite(shadow, (tx + 8, ty + 10))
    bg.alpha_composite(t, (tx, ty))
    return ty + nh


def render_nye(today, out_path):
    bg = Image.open(os.path.join(HERE, "bg_clean.png")).convert("RGBA")
    title_bottom = paste_title(bg)

    days = days_info(today)
    ribbon_top = 660
    top = title_bottom + 6
    avail_h = ribbon_top - 12 - top
    max_w = safe_content_width(bg.width)
    if days == 0:
        img = styled_text("IT'S NEW YEAR'S EVE!", 150, fill="gold")
        s = min(1.0, max_w / img.width, avail_h / img.height)
        img = img.resize((int(img.width * s), int(img.height * s)), Image.LANCZOS)
        bg.alpha_composite(img, ((bg.width - img.width) // 2, top + (avail_h - img.height) // 2))
    else:
        num = styled_text(str(days), 260, fill="gold")
        words = styled_text(("DAY" if days == 1 else "DAYS") + " TILL NEW YEAR'S EVE!", 92, fill="white", inner=0)
        gap = 24
        bw = num.width + gap + words.width
        bh = max(num.height, words.height)
        avail_h = ribbon_top - 12 - top
        s = min(1.0, max_w / bw, avail_h / bh)
        if s < 1.0:
            num = num.resize((max(1, int(num.width * s)), max(1, int(num.height * s))), Image.LANCZOS)
            words = words.resize((max(1, int(words.width * s)), max(1, int(words.height * s))), Image.LANCZOS)
            gap = int(gap * s)
            bw = num.width + gap + words.width
            bh = max(num.height, words.height)
        x = (bg.width - bw) // 2
        y = top + (avail_h - bh) // 2
        bg.alpha_composite(num, (x, y + (bh - num.height) // 2))
        bg.alpha_composite(words, (x + num.width + gap, y + (bh - words.height) // 2))
    save_plate(bg, out_path)
    return days


def _fit(img, max_w, max_h):
    s = min(1.0, max_w / img.width, max_h / img.height)
    if s < 1.0:
        img = img.resize((max(1, int(img.width * s)), max(1, int(img.height * s))), Image.LANCZOS)
    return img


def _valentine_text(text, size, font_path=None):
    """White Montserrat type with a subtle dark outline for the red plate."""
    outline = (36, 4, 14)
    return styled_text(
        text, size, fill="white",
        inner=1,
        outer=max(3, int(size * 0.035)),
        outline=outline, inner_col=WHITE,
        font_path=font_path or MONT_EXTRABOLD,
        shadow_offset=(6, 7), shadow_blur=3,
    )


def _valentine_number(text, size=200):
    """Heaviest Montserrat weight, normal tracking, digits kept distinct."""
    return _valentine_text(text, size, font_path=MONT_BLACK)


def _draw_details_band(bg):
    band_top = 724
    band_bottom = bg.height - 28
    safe_left, safe_right = safe_horizontal_bounds(bg.width)
    # Keep the rounded plate, outline, and soft shadow inside the 10% safe zone.
    panel_left = safe_left + 8
    panel_right = safe_right - 8
    overlay = Image.new("RGBA", bg.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    # ribbon shadow
    d.rounded_rectangle((panel_left + 6, band_top + 10, panel_right - 6, band_bottom + 8), radius=28, fill=(28, 4, 12, 120))
    overlay = overlay.filter(ImageFilter.GaussianBlur(6))
    bg.alpha_composite(overlay)

    band = Image.new("RGBA", bg.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(band)
    d.rounded_rectangle((panel_left, band_top, panel_right, band_bottom), radius=30, fill=(78, 10, 28, 235))
    d.rounded_rectangle((panel_left, band_top, panel_right, band_bottom), radius=30, outline=(255, 176, 196, 230), width=4)
    d.rounded_rectangle((panel_left + 12, band_top + 12, panel_right - 12, band_bottom - 12), radius=22, outline=(255, 214, 224, 90), width=2)
    bg.alpha_composite(band)

    logo = Image.open(os.path.join(HERE, "super_bowl_lxi_logo.png")).convert("RGBA")
    logo_h = 168
    logo_w = int(round(logo.width * (logo_h / logo.height)))
    logo = logo.resize((logo_w, logo_h), Image.LANCZOS)
    lx = panel_left + 22
    ly = band_top + ((band_bottom - band_top) - logo_h) // 2
    bg.alpha_composite(logo, (lx, ly))

    line1 = _valentine_text("SUPER BOWL LXI  ·  SOFI STADIUM  ·  INGLEWOOD, CA", 42, font_path=MONT_BOLD)
    line2 = _valentine_text("SUN FEB 14  ·  5:30 PM CT  ·  ABC/ESPN", 42, font_path=MONT_BOLD)
    text_left = lx + logo_w + 18
    text_right = panel_right - 22
    avail_w = text_right - text_left
    line1 = _fit(line1, avail_w, 78)
    line2 = _fit(line2, avail_w, 78)
    gap = 12
    block_h = line1.height + gap + line2.height
    ty = band_top + ((band_bottom - band_top) - block_h) // 2
    cx = text_left + avail_w // 2
    bg.alpha_composite(line1, (cx - line1.width // 2, ty))
    bg.alpha_composite(line2, (cx - line2.width // 2, ty + line1.height + gap))
    return band_top


def render_valentines(today, out_path):
    bg = Image.open(os.path.join(HERE, "bg_valentines.png")).convert("RGBA")
    # ~27% smaller than the NYE title scale, which frees vertical room for the countdown.
    title_bottom = paste_title(bg, scale=0.51, ty=18)
    band_top = 724
    copy = valentine_copy(today)
    top = title_bottom + 8
    avail_h = band_top - 18 - top

    max_w = safe_content_width(bg.width)
    event_max_w = min(1160, max_w)
    if copy["days"] <= 0:
        line1 = _valentine_text("IT'S VALENTINE'S DAY", 96)
        line2 = _valentine_text("& SUPER BOWL SUNDAY!", 96)
        line1 = _fit(line1, event_max_w, avail_h // 2)
        line2 = _fit(line2, event_max_w, avail_h // 2)
        gap = 10
        block_h = line1.height + gap + line2.height
        y = top + (avail_h - block_h) // 2
        bg.alpha_composite(line1, ((bg.width - line1.width) // 2, y))
        bg.alpha_composite(line2, ((bg.width - line2.width) // 2, y + line1.height + gap))
    else:
        num = _valentine_number(str(copy["days"]), 196)
        unit = _valentine_text(copy["day_word"] + " TILL", 78)
        line2 = _valentine_text("VALENTINE'S DAY & THE SUPER BOWL!", 68)
        # scale the number + unit as a row, then the event line
        gap = 24
        row_w = num.width + gap + unit.width
        row_h = max(num.height, unit.height)
        s = min(1.0, max_w / row_w, (avail_h * 0.62) / row_h)
        if s < 1.0:
            num = num.resize((max(1, int(num.width * s)), max(1, int(num.height * s))), Image.LANCZOS)
            unit = unit.resize((max(1, int(unit.width * s)), max(1, int(unit.height * s))), Image.LANCZOS)
            gap = int(gap * s)
            row_w = num.width + gap + unit.width
            row_h = max(num.height, unit.height)
        line2 = _fit(line2, event_max_w, max(40, avail_h - row_h - 12))
        block_h = row_h + 12 + line2.height
        y = top + max(0, (avail_h - block_h) // 2)
        x = (bg.width - row_w) // 2
        bg.alpha_composite(num, (x, y + (row_h - num.height) // 2))
        bg.alpha_composite(unit, (x + num.width + gap, y + (row_h - unit.height) // 2))
        bg.alpha_composite(line2, ((bg.width - line2.width) // 2, y + row_h + 12))

    _draw_details_band(bg)
    save_plate(bg, out_path)
    return copy["days"]


def render(today, out_path):
    if theme_for(today) == "nye":
        return render_nye(today, out_path)
    return render_valentines(today, out_path)


if __name__ == "__main__":
    args = sys.argv[1:]
    out = os.path.join(REPO_ROOT, "jude-countdown.jpg")
    if "-o" in args:
        i = args.index("-o"); out = args[i + 1]; del args[i:i + 2]
    today = datetime.date.fromisoformat(args[0]) if args else chicago_today()
    d = render(today, out)
    print(f"STATUS: RENDERED date={today.isoformat()} days={d} theme={theme_for(today)} output={out}")
