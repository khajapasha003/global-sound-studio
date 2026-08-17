"""
pipeline/thumbnail.py
─────────────────────
Step 7: Compose a YouTube thumbnail from the hero scene image.

Layout:
  - Full-bleed hero image (blurred at edges)
  - Bold title text at top (white with black stroke)
  - Subtitle / badge at bottom-right
  - Toto & Mimi logo badge at top-left

Output: 1280×720 JPEG (YouTube recommended size).
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import requests, io, sys

_W, _H = 1280, 720
_FONT_URL = (
    "https://github.com/google/fonts/raw/main/ofl/outfit/"
    "Outfit%5Bwgt%5D.ttf"
)
_FONT_CACHE: dict = {}


def _get_font(size: int) -> ImageFont.FreeTypeFont:
    if size not in _FONT_CACHE:
        try:
            r = requests.get(_FONT_URL, timeout=10)
            r.raise_for_status()
            _FONT_CACHE[size] = ImageFont.truetype(
                io.BytesIO(r.content), size)
        except Exception:
            # fallback to PIL default
            _FONT_CACHE[size] = ImageFont.load_default()
    return _FONT_CACHE[size]


def _stroke_text(draw: ImageDraw.ImageDraw,
                 xy: tuple, text: str, font,
                 fill: str = "white", stroke_fill: str = "black",
                 stroke_width: int = 4):
    x, y = xy
    for dx in range(-stroke_width, stroke_width + 1):
        for dy in range(-stroke_width, stroke_width + 1):
            if dx != 0 or dy != 0:
                draw.text((x + dx, y + dy), text, font=font, fill=stroke_fill)
    draw.text((x, y), text, font=font, fill=fill)


def build(hero_image: Path, title: str, subtitle: str, out_path: Path) -> Path:
    """
    Compose thumbnail.
    hero_image : Path to the scene JPEG
    title      : Main bold title text
    subtitle   : Smaller badge text (bottom area)
    out_path   : Destination JPEG
    Returns out_path.
    """
    out_path.parent.mkdir(parents=True, exist_ok=True)

    if out_path.exists():
        print(f"   Cached thumbnail: {out_path.name}")
        return out_path

    # ── Load & resize hero image ──────────────────────────────────────────
    img = Image.open(hero_image).convert("RGB")
    img = img.resize((_W, _H), Image.LANCZOS)

    # Darken edges with a gradient vignette
    vignette = Image.new("RGBA", (_W, _H), (0, 0, 0, 0))
    vd = ImageDraw.Draw(vignette)
    for i in range(200):
        alpha = int(180 * (i / 200))
        vd.rectangle([i, i, _W - i, _H - i],
                     outline=(0, 0, 0, alpha))
    img = img.convert("RGBA")
    img = Image.alpha_composite(img, vignette).convert("RGB")

    draw = ImageDraw.Draw(img)

    # ── Title (top, large) ────────────────────────────────────────────────
    font_title = _get_font(90)
    # word-wrap title if long
    words = title.split()
    lines, line = [], []
    for w in words:
        test = " ".join(line + [w])
        bbox = draw.textbbox((0, 0), test, font=font_title)
        if bbox[2] > _W - 80 and line:
            lines.append(" ".join(line))
            line = [w]
        else:
            line.append(w)
    if line:
        lines.append(" ".join(line))

    y = 40
    for ln in lines:
        bbox = draw.textbbox((0, 0), ln, font=font_title)
        x = (_W - (bbox[2] - bbox[0])) // 2
        _stroke_text(draw, (x, y), ln, font=font_title, stroke_width=5)
        y += bbox[3] - bbox[1] + 8

    # ── Subtitle badge (bottom centre) ────────────────────────────────────
    font_sub = _get_font(48)
    bbox = draw.textbbox((0, 0), subtitle, font=font_sub)
    sw   = bbox[2] - bbox[0]
    pad  = 20
    bx   = (_W - sw - pad * 2) // 2
    by   = _H - 80
    # yellow rounded rect
    draw.rounded_rectangle([bx, by, bx + sw + pad * 2, by + 58],
                            radius=12, fill="#FFCC00")
    draw.text((bx + pad, by + 5), subtitle, font=font_sub, fill="#1a1a1a")

    # ── Toto & Mimi brand badge (top-left) ───────────────────────────────
    font_brand = _get_font(36)
    brand = "🐱 Toto & Mimi"
    draw.rounded_rectangle([20, 20, 280, 72], radius=10, fill="#FF6B35")
    draw.text((35, 28), brand, font=font_brand, fill="white")

    # ── Save ──────────────────────────────────────────────────────────────
    img.save(str(out_path), "JPEG", quality=95)
    print(f"   Thumbnail saved: {out_path.name}")
    return out_path
