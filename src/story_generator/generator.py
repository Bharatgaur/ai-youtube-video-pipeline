"""Stage 1: Gemini plans a new story and writes it chapter by chapter."""
import difflib
import json
import logging
import random
import re
import time

from config.settings import settings
from src.story_generator import prompts, topics
from utils.run_tracker import load_stories
from utils.text_utils import clean_ai_text

logger = logging.getLogger("videogen")

WORDS_PER_MINUTE = 150          # Google voices at speaking rate 1.0, approximate
CHAPTER_WORDS = 500
STOPWORDS = set("a an and the of to in on at for with is are was her his their its who that when "
                "from into by as it he she they".split())


def _words(text):
    return {w for w in re.findall(r"[a-z]+", text.lower()) if w not in STOPWORDS}


def too_similar(title: str, logline: str, earlier: list) -> bool:
    for old in earlier:
        if difflib.SequenceMatcher(None, title.lower(), old["title"].lower()).ratio() > 0.75:
            return True
        a, b = _words(logline), _words(old.get("logline", ""))
        if a and b and len(a & b) / len(a | b) > 0.5:
            return True
    return False


def pick_ingredients(rng=None) -> dict:
    rng = rng or random.SystemRandom()
    return {"genre": rng.choice(topics.GENRES), "setting": rng.choice(topics.SETTINGS),
            "hero": rng.choice(topics.HEROES), "problem": rng.choice(topics.PROBLEMS),
            "twist": rng.choice(topics.TWISTS)}


def target_words(minutes: int, rate: float) -> int:
    return round(minutes * WORDS_PER_MINUTE * rate)


def ask_gemini(prompt: str, as_json: bool) -> str:
    if not settings.GEMINI_API_KEY:
        raise EnvironmentError("GEMINI_API_KEY is not set")
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=settings.GEMINI_API_KEY)
    config = types.GenerateContentConfig(
        temperature=1.0, response_mime_type="application/json" if as_json else "text/plain")
    last_error = None
    for model in dict.fromkeys([settings.GEMINI_MODEL, settings.GEMINI_FALLBACK_MODEL]):
        for attempt in range(1, settings.API_MAX_RETRIES + 1):
            try:
                text = client.models.generate_content(model=model, contents=prompt, config=config).text
                if text:
                    return text
                raise ValueError("empty reply")
            except Exception as exc:
                last_error = exc
                logger.warning(f"Gemini {model} attempt {attempt}: {exc}")
                time.sleep(10 * attempt)
    raise RuntimeError(f"Gemini failed: {last_error}")


def parse_json(raw: str, required: tuple) -> dict:
    data = json.loads(raw)
    missing = [k for k in required if not data.get(k)]
    if missing:
        raise ValueError(f"Gemini reply is missing {missing}")
    data["title"] = clean_ai_text(data["title"]).replace("<", "").replace(">", "")[:95]
    return data


def generate_lesson(language, cfg, level, video_format) -> dict:
    stories = load_stories()
    recent = "\n".join(f"- {s['title']}: {s.get('logline', '')}" for s in stories[-100:]) or "- (none yet)"
    base = {"host": cfg["host_names"][level], "channel": cfg["youtube"]["channel_name"],
            "level": cfg["level_labels"][level].lower()}
    short = video_format == "short"
    words = 100 if short else target_words(settings.STORY_MINUTES, cfg["tts_voice"][level][1])
    chapters = max(1, round(words / CHAPTER_WORDS))
    required = ("title", "logline", "description", "tags", "thumbnail_text",
                "script" if short else "chapters")

    for attempt in range(1, 5):               # new ingredients each time a plan is rejected
        template = prompts.SHORT if short else prompts.PLAN
        prompt = template.format(**base, **pick_ingredients(), recent=recent,
                                 minutes=settings.STORY_MINUTES, chapters=chapters)
        plan = parse_json(ask_gemini(prompt, as_json=True), required)
        if not too_similar(plan["title"], plan["logline"], stories):
            break
        logger.warning(f"Too close to an earlier story, planning again: {plan['title']}")
    else:
        raise RuntimeError("Could not get a new enough story in 4 attempts")

    if short:
        plan["script"] = clean_ai_text(plan["script"])
        return plan

    outlines = plan["chapters"]
    summary = json.dumps({k: plan.get(k) for k in ("title", "logline", "characters", "chapters")},
                         ensure_ascii=False)
    written = []
    for n, outline in enumerate(outlines, 1):
        position = prompts.LAST if n == len(outlines) else prompts.FIRST if n == 1 else prompts.MIDDLE
        logger.info(f"    chapter {n}/{len(outlines)}")
        prompt = prompts.CHAPTER.format(
            **base, plan=summary, so_far="\n".join(written) or "(nothing yet)", number=n,
            total=len(outlines), outline=outline, position=position, words=round(words / len(outlines)))
        written.append(clean_ai_text(ask_gemini(prompt, as_json=False)))

    plan["script"] = " ".join(written)
    count = len(plan["script"].split())
    needed = target_words(settings.MIN_MINUTES, cfg["tts_voice"][level][1])
    logger.info(f"    {count} words (need at least {needed})")
    if count < needed:
        raise RuntimeError(f"Story too short: {count} words, need {needed}. Run again.")
    return plan
