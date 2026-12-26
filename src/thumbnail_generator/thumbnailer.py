"""Stage 4: a new thumbnail for every video, showing that video's own headline."""
from pathlib import Path

from PIL import ImageDraw

from src.video_generator.theme import background, font, wrap


def make_thumbnail(headline: str, level_label: str, out: Path, seed: int) -> Path:
    img = background((1280, 720), seed)
    draw = ImageDraw.Draw(img)
    big = font(120)
    lines = wrap(headline.upper(), big, 1160)[:3]
    y = 330 - 70 * len(lines)
    for line in lines:
        draw.text((640, y), line, font=big, fill=(255, 255, 255), anchor="ma",
                  stroke_width=6, stroke_fill=(0, 0, 0))
        y += 140
    badge = f"{level_label.upper()} ENGLISH"
    small = font(56)
    w = draw.textlength(badge, font=small)
    draw.rounded_rectangle([640 - w / 2 - 30, 560, 640 + w / 2 + 30, 650], 20, fill=(255, 215, 0))
    draw.text((640, 605), badge, font=small, fill=(0, 0, 0), anchor="mm")
    img.save(out, quality=90)
    return out
