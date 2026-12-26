"""Stage 2: Google Cloud Text-to-Speech -> one MP3."""
import logging
import os
import re
import subprocess
import time
from pathlib import Path

from config.settings import settings
from utils.text_utils import chunk_text_by_bytes

logger = logging.getLogger("videogen")


def synthesize(text: str, voice_cfg: tuple, out_path: Path) -> Path:
    from google.cloud import texttospeech

    if not Path(settings.TTS_CREDENTIALS).exists():
        raise FileNotFoundError(f"TTS service account file not found: {settings.TTS_CREDENTIALS}")
    os.environ["GOOGLE_APPLICATION_CREDENTIALS"] = settings.TTS_CREDENTIALS

    client = texttospeech.TextToSpeechClient()
    voice_name, rate = voice_cfg
    voice = texttospeech.VoiceSelectionParams(language_code=voice_name[:5], name=voice_name)
    audio_cfg = texttospeech.AudioConfig(
        audio_encoding=texttospeech.AudioEncoding.MP3, speaking_rate=rate)

    parts = []
    for i, chunk in enumerate(chunk_text_by_bytes(text)):
        for attempt in range(1, settings.API_MAX_RETRIES + 1):
            try:
                response = client.synthesize_speech(
                    input=texttospeech.SynthesisInput(text=chunk), voice=voice, audio_config=audio_cfg)
                break
            except Exception as exc:
                # A skipped chunk would leave a hole in the story, so give up instead.
                if attempt == settings.API_MAX_RETRIES:
                    raise
                logger.warning(f"TTS attempt {attempt}: {exc}")
                time.sleep(3 * attempt)
        part = out_path.with_suffix(f".part{i}.mp3")
        part.write_bytes(response.audio_content)
        parts.append(part)

    concat(parts, out_path)
    for part in parts:
        part.unlink()
    return out_path


def duration_minutes(audio: Path) -> float:
    """Read the length from FFmpeg's own report (works without ffprobe)."""
    report = subprocess.run([settings.FFMPEG_PATH, "-i", str(audio)], capture_output=True,
                            text=True, errors="replace").stderr
    h, m, s = re.search(r"Duration: (\d+):(\d+):([\d.]+)", report).groups()
    return int(h) * 60 + int(m) + float(s) / 60


def concat(parts: list[Path], out_path: Path) -> None:
    listing = out_path.with_suffix(".txt")
    listing.write_text("".join(f"file '{p.resolve().as_posix()}'\n" for p in parts), encoding="utf-8")
    subprocess.run([settings.FFMPEG_PATH, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0",
                    "-i", str(listing), "-c:a", "libmp3lame", "-q:a", "2", str(out_path)], check=True)
    listing.unlink()
