"""All paths and environment variables. Values come from .env (local) or GitHub secrets (CI)."""
import os
from pathlib import Path

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).parent.parent / ".env")
except ImportError:
    pass


def _env(name, default=""):
    # GitHub passes unset repository variables as empty strings, so fall back on those too.
    return os.getenv(name) or default


class Settings:
    ROOT_DIR = Path(__file__).parent.parent
    ASSETS_DIR = ROOT_DIR / "assets"
    FONT_DIR = ASSETS_DIR / "fonts"
    IMAGES_DIR = ASSETS_DIR / "images"
    OUTPUT_DIR = ROOT_DIR / "output"
    LOG_DIR = ROOT_DIR / "logs"
    CREDENTIALS_DIR = ROOT_DIR / "credentials"
    HISTORY_FILE = ROOT_DIR / "data" / "history.json"

    GEMINI_API_KEY = _env("GEMINI_API_KEY")
    GEMINI_MODEL = _env("GEMINI_MODEL", "gemini-3.8-flash")
    GEMINI_FALLBACK_MODEL = _env("GEMINI_FALLBACK_MODEL", "gemini-3.5-flash-lite")

    # Two different Google files: a service account (voices) and an OAuth token (YouTube).
    TTS_CREDENTIALS = _env("GOOGLE_APPLICATION_CREDENTIALS", str(CREDENTIALS_DIR / "tts_service_account.json"))
    YOUTUBE_CLIENT_SECRET = _env("YOUTUBE_CLIENT_SECRET", str(CREDENTIALS_DIR / "client_secret.json"))
    YOUTUBE_TOKEN = _env("YOUTUBE_TOKEN", str(CREDENTIALS_DIR / "youtube_token.json"))
    YOUTUBE_SCOPES = [
        "https://www.googleapis.com/auth/youtube.upload",
        "https://www.googleapis.com/auth/youtube.force-ssl",
    ]

    FFMPEG_PATH = _env("FFMPEG_PATH", "ffmpeg")
    WHISPER_MODEL = _env("WHISPER_MODEL", "base")
    VIDEO_FORMAT = _env("VIDEO_FORMAT", "long")      # long | short
    PUBLISH_TIME_IST = _env("PUBLISH_TIME_IST", "19:30")
    STORY_MINUTES = int(_env("STORY_MINUTES", "25"))     # aim
    MIN_MINUTES = 20                                     # never publish shorter than this
    STORIES_FILE = ROOT_DIR / "data" / "stories.json"    # every story ever made
    VIDEO_FPS = 24
    API_MAX_RETRIES = 3


settings = Settings()
