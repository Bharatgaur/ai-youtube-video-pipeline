"""Stage 1: Gemini writes the lesson (script + title + description + tags) as JSON."""
import json
import logging
import time

from config.settings import settings
from src.story_generator.prompts import PROMPT, STRUCTURE, STYLES
from src.story_generator.topics import TOPICS
from utils.run_tracker import load_history
from utils.text_utils import clean_ai_text

logger = logging.getLogger("videogen")

REQUIRED = ("title", "description", "tags", "thumbnail_text", "script")


def build_prompt(language, cfg, level, video_format, day_number, history):
    topics = TOPICS[language]["story" if video_format == "long" else "shorts"]
    recent = "\n".join(f"- {h['title']}" for h in history[-30:]) or "- (none yet)"
    return PROMPT.format(
        host=cfg["host_names"][level],
        channel=cfg["youtube"]["channel_name"],
        kind="video lesson" if video_format == "long" else "YouTube Short (under 60 seconds)",
        level=cfg["level_labels"][level].lower(),
        topic=topics[day_number % len(topics)],
        style=STYLES[day_number % len(STYLES)],
        words=cfg["words"][video_format],
        structure=STRUCTURE[video_format],
        recent=recent,
    )


def parse_lesson(raw: str) -> dict:
    data = json.loads(raw)
    missing = [k for k in REQUIRED if not data.get(k)]
    if missing:
        raise ValueError(f"Gemini reply is missing {missing}")
    data["script"] = clean_ai_text(data["script"])
    data["title"] = clean_ai_text(data["title"]).replace("<", "").replace(">", "")[:95]
    return data


def generate_lesson(language, cfg, level, video_format, day_number) -> dict:
    if not settings.GEMINI_API_KEY:
        raise EnvironmentError("GEMINI_API_KEY is not set")
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=settings.GEMINI_API_KEY)
    prompt = build_prompt(language, cfg, level, video_format, day_number, load_history())
    last_error = None
    for model in dict.fromkeys([settings.GEMINI_MODEL, settings.GEMINI_FALLBACK_MODEL]):
        for attempt in range(1, settings.API_MAX_RETRIES + 1):
            try:
                response = client.models.generate_content(
                    model=model, contents=prompt,
                    config=types.GenerateContentConfig(response_mime_type="application/json"),
                )
                return parse_lesson(response.text)
            except Exception as exc:
                last_error = exc
                logger.warning(f"Gemini {model} attempt {attempt}: {exc}")
                time.sleep(5 * attempt)
    raise RuntimeError(f"Script generation failed: {last_error}")
