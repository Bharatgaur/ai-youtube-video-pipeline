"""
VideoGen: one English-learning video per day.

    python main.py                 # make today's video and schedule it on YouTube
    python main.py --skip-upload   # make the video only
    python main.py --dry-run       # show the plan, call no APIs
    python main.py --check         # test the keys, upload nothing
"""
import argparse
import logging
import sys
from datetime import datetime

from config.language_config import LANGUAGE_CONFIG
from config.settings import settings
from utils.logger import setup_logger
from utils.run_tracker import already_uploaded, record_story, record_upload, today_ist

logger = setup_logger("videogen", settings.LOG_DIR / "pipeline.log")


def plan(day):
    cfg = LANGUAGE_CONFIG["english"]
    number = day.toordinal()
    return cfg, cfg["levels"][number % len(cfg["levels"])], number


def run(skip_upload=False, force=False, day=None):
    day = day or today_ist()
    video_format = settings.VIDEO_FORMAT
    if video_format not in ("long", "short"):
        raise ValueError("VIDEO_FORMAT must be 'long' or 'short'")
    short = video_format == "short"
    cfg, level, number = plan(day)

    done = already_uploaded(day, video_format)
    if done and not skip_upload and not force:
        logger.info(f"Already uploaded today: https://youtu.be/{done['video_id']} (nothing to do)")
        return done["video_id"]

    from src.audio_generator.tts_engine import duration_minutes, synthesize
    from src.story_generator.generator import generate_lesson
    from src.thumbnail_generator.thumbnailer import make_thumbnail
    from src.video_generator.renderer import render
    from src.youtube_uploader import uploader

    # Sign in first: better to fail in seconds than after ten minutes of rendering.
    youtube = None if skip_upload else uploader.get_service()

    out = settings.OUTPUT_DIR
    out.mkdir(parents=True, exist_ok=True)
    stem = f"{day:%Y%m%d}_{datetime.now():%H%M%S}_{level}_{video_format}"   # never overwrites

    logger.info(f"1/5 Script ({level}, {video_format})")
    lesson = generate_lesson("english", cfg, level, video_format)
    (out / f"{stem}.txt").write_text(f"{lesson['title']}\n\n{lesson['script']}", encoding="utf-8")

    logger.info("2/5 Voice")
    audio = synthesize(lesson["script"], cfg["tts_voice"][level], out / f"{stem}.mp3")
    if not short:
        minutes = duration_minutes(audio)
        logger.info(f"    narration: {minutes:.1f} minutes")
        if minutes < settings.MIN_MINUTES:
            raise RuntimeError(f"Narration is only {minutes:.1f} minutes. Raise STORY_MINUTES and run again.")

    record_story(lesson["title"], lesson["logline"])

    logger.info("3/5 Video")
    video = render(lesson["script"], audio, out / f"{stem}.mp4", short,
                   cfg["youtube"]["channel_name"], number)

    logger.info("4/5 Thumbnail")
    thumbnail = None if short else make_thumbnail(
        lesson["thumbnail_text"], cfg["level_labels"][level], out / f"{stem}.jpg", number)

    if skip_upload:
        logger.info(f"Upload skipped. Video: {video}")
        return None

    logger.info("5/5 Upload")
    when = uploader.publish_at(day, settings.PUBLISH_TIME_IST)
    body = uploader.build_body(lesson, cfg["youtube"], when, short)
    video_id = uploader.upload_video(youtube, video, body)
    record_upload({"date": day.isoformat(), "format": video_format, "level": level,
                   "title": lesson["title"], "video_id": video_id, "publish_at": when})
    uploader.finish_upload(youtube, video_id, thumbnail,
                           cfg["youtube"]["playlist_ids"].get("short" if short else level, ""))
    logger.info(f"Scheduled for {when}: https://youtu.be/{video_id}")
    return video_id


def check() -> bool:
    """One tiny call to each service."""
    from src.audio_generator.tts_engine import synthesize
    from src.youtube_uploader.uploader import get_service

    def gemini():
        from google import genai
        genai.Client(api_key=settings.GEMINI_API_KEY).models.generate_content(
            model=settings.GEMINI_MODEL, contents="Say OK")

    def voice():
        settings.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        cfg = LANGUAGE_CONFIG["english"]["tts_voice"]["beginner"]
        synthesize("Hello.", cfg, settings.OUTPUT_DIR / "check.mp3")

    def channel():
        me = get_service().channels().list(part="snippet", mine=True).execute()
        logger.info(f"Signed in to channel: {me['items'][0]['snippet']['title']}")

    ok = True
    for name, test in [("Gemini", gemini), ("Text-to-Speech", voice), ("YouTube", channel)]:
        try:
            test()
            logger.info(f"OK   {name}")
        except Exception as exc:
            ok = False
            logger.error(f"FAIL {name}: {exc}")
    return ok


if __name__ == "__main__":
    p = argparse.ArgumentParser(description="VideoGen: one video per day")
    p.add_argument("--skip-upload", action="store_true")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--check", action="store_true")
    p.add_argument("--force", action="store_true", help="upload even if today is already done")
    p.add_argument("--date", type=lambda s: datetime.strptime(s, "%Y-%m-%d").date())
    args = p.parse_args()

    if args.dry_run:
        day = args.date or today_ist()
        _, level, _ = plan(day)
        print(f"{day}: 1 {settings.VIDEO_FORMAT} video, {level} level, publish {settings.PUBLISH_TIME_IST} IST")
        sys.exit(0)
    if args.check:
        sys.exit(0 if check() else 1)
    try:
        run(skip_upload=args.skip_upload, force=args.force, day=args.date)
    except Exception as exc:
        logger.exception(f"Run failed: {exc}")
        sys.exit(1)          # a non-zero exit makes GitHub email you
