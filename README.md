# VideoGen: daily AI video pipeline for YouTube

One English-learning video a day, from script to scheduled YouTube upload, with no manual step.

**Gemini script → Google Text-to-Speech → Whisper word timing → FFmpeg video → thumbnail → YouTube (scheduled)**

Runs on GitHub Actions, so no computer needs to stay on.

## Features
- 20 to 30 minute stories: Gemini plans the plot, then writes it chapter by chapter
- Random genre, setting, hero, problem and twist; plans too close to an earlier story are rejected (`data/stories.json`)
- Google Chirp 3 HD voices
- Word-by-word highlighted captions, using the original script text
- Level rotates daily: beginner, intermediate, advanced
- One upload per day, even if the job is run twice (`data/history.json`)
- Fails loudly: a broken run turns the workflow red

## Run on Windows (Anaconda Prompt)
```bat
setup_windows.bat     :: once
run_local.bat         :: makes one video in output\, uploads nothing
```
Fill in `.env` and put `tts_service_account.json` in `credentials\` first. Upload with `python main.py`.

## Setup

### 1. Google side
1. Gemini API key: https://aistudio.google.com/apikey
2. In a Google Cloud project, enable **Cloud Text-to-Speech API** and **YouTube Data API v3**.
3. Create a **service account** key (JSON) for Text-to-Speech: save as `credentials/tts_service_account.json`.
4. Create an **OAuth client (Desktop app)**: save as `credentials/client_secret.json`.
5. Set the OAuth consent screen to **In production**. In *Testing*, the YouTube token expires every 7 days.

### 2. One-time sign-in (on your computer)
```bash
python -m venv venv
venv\Scripts\activate          # Linux/Mac: source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env         # add GEMINI_API_KEY  (Linux/Mac: cp)
python auth_youtube.py         # pick the channel in the browser
python main.py --check         # tests all three services, uploads nothing
```
FFmpeg must be installed for local runs.

### 3. GitHub secrets
Repository → Settings → Secrets and variables → Actions:

| Secret | Value |
|---|---|
| `GEMINI_API_KEY` | the key |
| `GOOGLE_TTS_SA_JSON` | full contents of `tts_service_account.json` |
| `YOUTUBE_TOKEN_JSON` | full contents of `youtube_token.json` |

Optional variables: `VIDEO_FORMAT` (`long` or `short`), `PUBLISH_TIME_IST` (default `19:30`), `GEMINI_MODEL`.

### 4. Go live
Actions → *Daily video* → Run workflow, first with `check`, then `skip-upload` (download and watch the video), then `upload`. After that it runs every day at about 09:47 IST and the video goes public at 19:30 IST.

## YouTube API audit
Videos uploaded through an API project that has not passed YouTube's compliance audit can be locked as private. After the first upload, confirm that it goes public at the scheduled time. If it stays locked, request the audit from YouTube.

## Local commands
```bash
python main.py --dry-run       # today's plan
python main.py --skip-upload   # make the video only
python -m pytest               # offline tests (pip install pytest)
```

Your own backgrounds: `assets/images/English/` (and `.../shorts/`). Without them a colour gradient is used.
