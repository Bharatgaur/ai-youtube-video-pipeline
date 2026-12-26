"""Offline tests: no keys and no network needed."""
import json
import shutil
import subprocess
from datetime import date, datetime

import pytest

import main
from config.language_config import LANGUAGE_CONFIG
from config.settings import settings
from src.story_generator import generator
from src.video_generator import renderer
from src.youtube_uploader import uploader
from utils import run_tracker
from utils.run_tracker import IST
from utils.text_utils import chunk_text_by_bytes, fit_tags

LESSON = {"logline": "Riya loses her ticket at the station",
          "title": "The Lost Ticket at Pune Station", "description": "Riya loses her ticket.",
          "tags": ["english story"] * 3 + [f"long search tag number {i}" for i in range(40)],
          "thumbnail_text": "The lost ticket",
          "script": "Hello friends. Riya looked in her bag. Where is my ticket? She asked the guard for help."}
CFG = LANGUAGE_CONFIG["english"]


def fake_gemini(plans, chapter_words):
    plans = list(plans)

    def ask(prompt, as_json):
        if as_json:
            return json.dumps(plans.pop(0))
        return "word " * chapter_words
    return ask


def plan_reply(title, logline):
    return {"title": title, "logline": logline, "description": "d", "tags": ["a"],
            "thumbnail_text": "t", "chapters": ["x"] * 6}


def test_repeat_story_is_planned_again(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "STORIES_FILE", tmp_path / "stories.json")
    run_tracker.record_story("The Lost Ticket", "Riya loses her train ticket at Pune station")
    monkeypatch.setattr(generator, "ask_gemini", fake_gemini(
        [plan_reply("The Lost Ticket", "Something else entirely"),
         plan_reply("The Night Bakery", "A baker hears a song every midnight")], 600))
    lesson = generator.generate_lesson("english", CFG, "advance", "long")
    assert lesson["title"] == "The Night Bakery"
    assert len(lesson["script"].split()) == 3600


def test_short_story_is_rejected(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "STORIES_FILE", tmp_path / "stories.json")
    monkeypatch.setattr(generator, "ask_gemini", fake_gemini([plan_reply("A", "b c d")], 100))
    with pytest.raises(RuntimeError, match="too short"):
        generator.generate_lesson("english", CFG, "advance", "long")


def test_incomplete_reply_is_rejected():
    with pytest.raises(ValueError):
        generator.parse_json(json.dumps({"title": "x"}), ("title", "logline"))


def test_one_level_per_day_rotates():
    levels = [main.plan(date(2027, 1, d))[1] for d in (1, 2, 3, 4)]
    assert len(set(levels[:3])) == 3 and levels[0] == levels[3]


def test_tags_and_chunks_respect_limits():
    tags = fit_tags(LESSON["tags"])
    assert sum(len(t) + (2 if " " in t else 0) + 1 for t in tags) <= 450
    assert len(tags) == len(set(tags))
    assert all(len(c.encode()) <= 100 for c in chunk_text_by_bytes("One two three. " * 50, 100))


def test_publish_time_is_never_in_the_past():
    day = date(2027, 1, 5)
    early = uploader.publish_at(day, "19:30", datetime(2027, 1, 5, 9, 0, tzinfo=IST))
    late = uploader.publish_at(day, "19:30", datetime(2027, 1, 5, 21, 0, tzinfo=IST))
    assert early == "2027-01-05T19:30:00+05:30"
    assert late == "2027-01-05T21:30:00+05:30"


def test_captions_keep_script_words_when_whisper_mishears():
    heard = [{"word": w, "start": i, "end": i + 0.8} for i, w in enumerate("hello frends riya".split())]
    timed = renderer.align("Hello friends. Riya", heard)
    assert [t["word"] for t in timed] == ["Hello", "friends.", "Riya"]
    assert timed[0]["start"] <= timed[1]["start"] <= timed[2]["start"]


@pytest.mark.skipif(not shutil.which(settings.FFMPEG_PATH), reason="ffmpeg not installed")
def test_full_run_uploads_once_per_day(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "OUTPUT_DIR", tmp_path / "out")
    monkeypatch.setattr(settings, "HISTORY_FILE", tmp_path / "history.json")
    monkeypatch.setattr(settings, "VIDEO_FORMAT", "long")
    monkeypatch.setattr(settings, "STORIES_FILE", tmp_path / "stories.json")
    monkeypatch.setattr(settings, "MIN_MINUTES", 0)
    calls = []

    def fake_voice(text, voice, out):
        subprocess.run([settings.FFMPEG_PATH, "-y", "-loglevel", "error", "-f", "lavfi",
                        "-i", "sine=duration=6", str(out)], check=True)
        return out

    heard = [{"word": w, "start": i * 0.3, "end": i * 0.3 + 0.25}
             for i, w in enumerate(LESSON["script"].split())]
    monkeypatch.setattr("src.story_generator.generator.generate_lesson", lambda *a: dict(LESSON))
    monkeypatch.setattr("src.audio_generator.tts_engine.synthesize", fake_voice)
    monkeypatch.setattr(renderer, "transcribe", lambda audio: heard)
    monkeypatch.setattr(uploader, "get_service", lambda: "service")
    monkeypatch.setattr(uploader, "upload_video", lambda yt, video, body: calls.append(body) or "abc123")
    monkeypatch.setattr(uploader, "finish_upload", lambda *a: None)

    day = date(2027, 1, 5)
    assert main.run(day=day) == "abc123"
    assert main.run(day=day) == "abc123"          # second run the same day
    assert len(calls) == 1
    assert calls[0]["status"]["privacyStatus"] == "private"
    assert run_tracker.load_history()[0]["title"] == LESSON["title"]
    assert list((tmp_path / "out").glob("*.mp4"))
