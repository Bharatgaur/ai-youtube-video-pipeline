"""Upload history: stops duplicate uploads and keeps Gemini from repeating itself."""
import json
from datetime import date, datetime, timedelta, timezone

from config.settings import settings

IST = timezone(timedelta(hours=5, minutes=30))


def today_ist() -> date:
    # CI machines run on UTC; the channel's calendar is Indian time.
    return datetime.now(IST).date()


def load_history() -> list:
    path = settings.HISTORY_FILE
    if not path.exists():
        return []
    # A damaged file must stop the run: treating it as empty could upload a duplicate.
    return json.loads(path.read_text(encoding="utf-8"))


def already_uploaded(day: date, video_format: str) -> dict | None:
    return next((h for h in load_history()
                 if h["date"] == day.isoformat() and h["format"] == video_format), None)


def record_upload(entry: dict) -> None:
    history = load_history() + [entry]
    path = settings.HISTORY_FILE
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(history, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)
