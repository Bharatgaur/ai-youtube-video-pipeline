"""Stage 5: upload as private with a scheduled publish time, then thumbnail and playlist."""
import logging
import time
from datetime import date, datetime, timedelta
from pathlib import Path

from config.settings import settings
from utils.run_tracker import IST
from utils.text_utils import fit_tags

logger = logging.getLogger("videogen")

DISCLOSURE = "\n\nThis lesson uses AI-written text and an AI voice."


def publish_at(day: date, hhmm: str, now: datetime | None = None) -> str:
    """Today at hhmm IST. YouTube needs a future time, so a late run publishes in 30 minutes."""
    now = now or datetime.now(IST)
    hour, minute = map(int, hhmm.split(":"))
    slot = datetime(day.year, day.month, day.day, hour, minute, tzinfo=IST)
    return max(slot, now + timedelta(minutes=30)).isoformat(timespec="seconds")


def build_body(lesson: dict, yt_cfg: dict, when: str, short: bool) -> dict:
    title = lesson["title"] + (" #Shorts" if short else "")
    description = lesson["description"].replace("<", "").replace(">", "") + DISCLOSURE
    return {
        "snippet": {
            "title": title[:100],
            "description": description[:4900],
            "tags": fit_tags(list(lesson["tags"]) + yt_cfg["tags"]),
            "categoryId": yt_cfg["category_id"],
            "defaultLanguage": yt_cfg["default_language"],
            "defaultAudioLanguage": yt_cfg["default_language"],
        },
        "status": {
            "privacyStatus": "private",
            "publishAt": when,
            "selfDeclaredMadeForKids": False,
            "containsSyntheticMedia": True,
        },
    }


def get_service():
    """Load the saved token. Sign-in itself is done once with auth_youtube.py."""
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from googleapiclient.discovery import build

    token = Path(settings.YOUTUBE_TOKEN)
    if not token.exists():
        raise FileNotFoundError("No YouTube token. Run: python auth_youtube.py")
    creds = Credentials.from_authorized_user_file(str(token), settings.YOUTUBE_SCOPES)
    if not creds.valid:
        creds.refresh(Request())          # raises invalid_grant if the token was revoked or expired
        token.write_text(creds.to_json(), encoding="utf-8")
    return build("youtube", "v3", credentials=creds)


def upload_video(youtube, video: Path, body: dict) -> str:
    from googleapiclient.errors import HttpError
    from googleapiclient.http import MediaFileUpload

    media = MediaFileUpload(str(video), chunksize=8 * 1024 * 1024, resumable=True, mimetype="video/mp4")
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    response, retry = None, 0
    while response is None:
        try:
            _, response = request.next_chunk()
        except HttpError as exc:
            if exc.resp.status not in (500, 502, 503, 504) or retry >= 6:
                raise
            retry += 1
            time.sleep(2 ** retry)
        except (ConnectionError, TimeoutError):
            if retry >= 6:
                raise
            retry += 1
            time.sleep(2 ** retry)
    return response["id"]


def finish_upload(youtube, video_id: str, thumbnail: Path, playlist_id: str) -> None:
    """Thumbnail and playlist are extras: a failure here must not cause a second upload."""
    from googleapiclient.http import MediaFileUpload

    if thumbnail:
        try:
            youtube.thumbnails().set(videoId=video_id, media_body=MediaFileUpload(str(thumbnail))).execute()
        except Exception as exc:
            logger.warning(f"Thumbnail not set (is the channel phone-verified?): {exc}")
    if playlist_id:
        try:
            youtube.playlistItems().insert(part="snippet", body={"snippet": {
                "playlistId": playlist_id,
                "resourceId": {"kind": "youtube#video", "videoId": video_id}}}).execute()
        except Exception as exc:
            logger.warning(f"Not added to playlist: {exc}")
