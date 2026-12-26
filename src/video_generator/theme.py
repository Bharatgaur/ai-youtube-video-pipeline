"""Fonts and backgrounds. Works with no asset files; uses yours if you add them."""
import random
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from config.settings import settings

PALETTES = [((15, 32, 65), (36, 95, 115)), ((45, 20, 70), (120, 45, 90)), ((10, 55, 50), (30, 110, 80)),
            ((60, 30, 15), (150, 80, 30)), ((20, 20, 35), (60, 60, 120)), ((70, 15, 30), (140, 50, 50))]

FONT_CANDIDATES = [
    settings.FONT_DIR / "Roboto_Condensed-Black.ttf",
    settings.FONT_DIR / "Roboto-Bold.ttf",
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    Path("C:/Windows/Fonts/arialbd.ttf"),
]


def font(size: int):
    for path in FONT_CANDIDATES:
        if path.exists():
            return ImageFont.truetype(str(path), size)
    return ImageFont.load_default(size)


def background(size: tuple, seed: int, short: bool = False) -> Image.Image:
    folder = settings.IMAGES_DIR / "English" / ("shorts" if short else "")
    images = sorted(f for f in folder.glob("*") if f.suffix.lower() in {".jpg", ".jpeg", ".png"})
    if images:
        img = Image.open(random.Random(seed).choice(images)).convert("RGB")
        scale = max(size[0] / img.width, size[1] / img.height)
        img = img.resize((round(img.width * scale), round(img.height * scale)))
        left, top = (img.width - size[0]) // 2, (img.height - size[1]) // 2
        img = img.crop((left, top, left + size[0], top + size[1]))
        return Image.blend(img, Image.new("RGB", size, (0, 0, 0)), 0.55)   # keep text readable

    c1, c2 = PALETTES[seed % len(PALETTES)]
    ramp = Image.linear_gradient("L").resize(size)
    return Image.composite(Image.new("RGB", size, c2), Image.new("RGB", size, c1), ramp)


def wrap(text: str, fnt, max_width: int) -> list[str]:
    draw = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    lines, current = [], ""
    for word in text.split():
        candidate = f"{current} {word}".strip()
        if current and draw.textlength(candidate, font=fnt) > max_width:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines
