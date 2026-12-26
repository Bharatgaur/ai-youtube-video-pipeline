"""Run once on your own computer: opens a browser and saves credentials/youtube_token.json."""
from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow

from config.settings import settings

flow = InstalledAppFlow.from_client_secrets_file(settings.YOUTUBE_CLIENT_SECRET, settings.YOUTUBE_SCOPES)
creds = flow.run_local_server(port=0, access_type="offline", prompt="consent")
token = Path(settings.YOUTUBE_TOKEN)
token.parent.mkdir(parents=True, exist_ok=True)
token.write_text(creds.to_json(), encoding="utf-8")
print(f"Saved {token}")
