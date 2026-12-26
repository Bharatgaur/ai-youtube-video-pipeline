"""Stage 3: captioned video. Whisper gives the timing; the words shown are from our own script."""
import difflib
import logging
import re
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw

from config.settings import settings
from src.video_generator.theme import background, font

logger = logging.getLogger("videogen")

WHITE, GOLD = (255, 255, 255), (255, 215, 0)


def transcribe(audio: Path) -> list[dict]:
    from faster_whisper import WhisperModel

    model = WhisperModel(settings.WHISPER_MODEL, device="cpu", compute_type="int8")
    segments, _ = model.transcribe(str(audio), language="en", word_timestamps=True)
    return [{"word": w.word.strip(), "start": w.start, "end": w.end}
            for s in segments for w in s.words]


def align(script: str, heard: list[dict]) -> list[dict]:
    """Put Whisper's timestamps on the script words, so captions never show mis-heard text."""
    words = script.split()
    norm = lambda w: re.sub(r"[^a-z0-9]", "", w.lower())
    matcher = difflib.SequenceMatcher(None, [norm(w) for w in words],
                                      [norm(h["word"]) for h in heard], autojunk=False)
    timed = [None] * len(words)
    for i, j, n in matcher.get_matching_blocks():
        for k in range(n):
            timed[i + k] = (heard[j + k]["start"], heard[j + k]["end"])

    total = heard[-1]["end"] if heard else 0.0
    i = 0
    while i < len(words):                      # spread unmatched words over the gap around them
        if timed[i] is None:
            j = i
            while j < len(words) and timed[j] is None:
                j += 1
            start = timed[i - 1][1] if i else 0.0
            end = timed[j][0] if j < len(words) else total
            step = max(end - start, 0.0) / (j - i)
            for k in range(i, j):
                timed[k] = (start + step * (k - i), start + step * (k - i + 1))
            i = j
        else:
            i += 1
    return [{"word": w, "start": s, "end": e} for w, (s, e) in zip(words, timed)]


def paginate(words: list[dict], fnt, max_width: int, lines_per_page: int) -> list[list[list[dict]]]:
    draw = ImageDraw.Draw(Image.new("RGB", (1, 1)))
    lines, line = [], []
    for item in words:
        text = " ".join(w["word"] for w in line + [item])
        if line and draw.textlength(text, font=fnt) > max_width:
            lines.append(line)
            line = []
        line.append(item)
    if line:
        lines.append(line)
    return [lines[i:i + lines_per_page] for i in range(0, len(lines), lines_per_page)]


def draw_frame(base: Image.Image, page, active, fnt) -> Image.Image:
    img = base.copy()
    draw = ImageDraw.Draw(img)
    width, height = img.size
    line_height = int(fnt.size * 1.45)
    y = (height - line_height * len(page)) // 2
    for line in page:
        x = (width - draw.textlength(" ".join(w["word"] for w in line), font=fnt)) / 2
        for item in line:
            draw.text((x, y), item["word"], font=fnt, fill=GOLD if item is active else WHITE,
                      stroke_width=2, stroke_fill=(0, 0, 0))
            x += draw.textlength(item["word"] + " ", font=fnt)
        y += line_height
    return img


def render(script: str, audio: Path, out: Path, short: bool, channel: str, seed: int) -> Path:
    size = (720, 1280) if short else (1280, 720)
    fnt = font(58 if short else 52)
    words = align(script, transcribe(audio))
    pages = paginate(words, fnt, size[0] - 120, 4 if short else 3)

    base = background(size, seed, short)
    header = ImageDraw.Draw(base)
    head_font = font(34)
    header.text(((size[0] - header.textlength(channel, font=head_font)) / 2, 90 if short else 40),
                channel, font=head_font, fill=GOLD)

    # Draw one picture per highlighted word, not one per frame: far faster.
    frames_dir = out.parent / f"{out.stem}_frames"
    frames_dir.mkdir(exist_ok=True)
    flat = [(page, item) for page in pages for line in page for item in line]
    entries = []
    for n, (page, item) in enumerate(flat):
        path = frames_dir / f"{n:05d}.png"
        draw_frame(base, page, item, fnt).save(path, compress_level=1)
        start = 0.0 if n == 0 else item["start"]
        end = flat[n + 1][1]["start"] if n + 1 < len(flat) else item["end"] + 1.0
        entries.append(f"file '{path.resolve().as_posix()}'\nduration {max(end - start, 0.001):.3f}\n")
    entries.append(f"file '{path.resolve().as_posix()}'\n")      # concat demuxer needs the last file twice
    listing = frames_dir / "list.txt"
    listing.write_text("".join(entries), encoding="utf-8")

    subprocess.run([settings.FFMPEG_PATH, "-y", "-loglevel", "error",
                    "-f", "concat", "-safe", "0", "-i", str(listing), "-i", str(audio),
                    "-vf", f"fps={settings.VIDEO_FPS},format=yuv420p",
                    "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-tune", "stillimage",
                    "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(out)], check=True)
    for f in frames_dir.iterdir():
        f.unlink()
    frames_dir.rmdir()
    return out
