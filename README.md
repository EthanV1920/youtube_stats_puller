# YouTube Live Sponsor Stats

FastAPI service for capturing YouTube live stats around sponsor ad events.

For day-to-day operation, use [USER_GUIDE.md](/Users/ethanvosburg/Documents/git/youtube_stats_puller/USER_GUIDE.md).

The intended flow is:

1. Start a stream session for the active YouTube live video.
2. Fire a sponsor capture when your Stream Deck / Companion button runs.
3. The app polls YouTube for the configured capture window.
4. The app stores every sample in SQLite and computes summary metrics for that sponsor event.

## What Exists Today

Current MVP endpoints:

- `GET /health`
- `GET /version`
- `POST /session/start`
- `POST /session/end`
- `GET /session/current`
- `POST /captures`
- `POST /capture`
- `GET /captures/{capture_id}`

Current MVP behavior:

- Uses SQLite as the source of truth.
- Starts one active stream session at a time.
- Creates capture jobs asynchronously in-process.
- Polls the YouTube Data API by `video_id`.
- Stores raw sample payloads plus rolled-up summary metrics.

Not built yet:

- `channel_id` to active live `video_id` resolution
- Google Sheets export
- CSV export
- Persistent background worker / queue

## Requirements

- Python `3.12`
- A YouTube Data API v3 key
- Internet access from the machine running the app
- Docker, if you want to run it in a container
- `make`, if you want the shortcut commands

## Fastest Start

### Local

```bash
make init-env
make setup
```

Edit `.env` and set `YOUTUBE_API_KEY`, then start the app:

```bash
make run
```

If `.env` contains a 1Password secret reference like `op://Private/youtube-stats-puller/api_key`, use:

```bash
make run-op
```

### Docker

```bash
make init-env
```

Edit `.env` and set `YOUTUBE_API_KEY`, then start the app:

```bash
make docker-up
```

If `.env` contains a 1Password secret reference like `op://Private/youtube-stats-puller/api_key`, use:

```bash
make docker-up-op
```

The API will come up on:

- `http://127.0.0.1:8008`
- docs: `http://127.0.0.1:8008/docs`

## Project Layout

- [app/main.py](/Users/ethanvosburg/Documents/git/youtube_stats_puller/app/main.py): FastAPI app entrypoint
- [app/routes/sessions.py](/Users/ethanvosburg/Documents/git/youtube_stats_puller/app/routes/sessions.py): session endpoints
- [app/routes/captures.py](/Users/ethanvosburg/Documents/git/youtube_stats_puller/app/routes/captures.py): capture endpoints
- [app/services/youtube.py](/Users/ethanvosburg/Documents/git/youtube_stats_puller/app/services/youtube.py): YouTube API client
- [app/services/capture.py](/Users/ethanvosburg/Documents/git/youtube_stats_puller/app/services/capture.py): polling and summary logic
- [app/db/models.py](/Users/ethanvosburg/Documents/git/youtube_stats_puller/app/db/models.py): SQLite schema

## Environment Variables

Copy [.env.example](/Users/ethanvosburg/Documents/git/youtube_stats_puller/.env.example) to `.env` and fill it in.

```env
APP_ENV=production
LOG_LEVEL=INFO
HOST_PORT=8008
HOST_DATA_PATH=/opt/youtube-stats-puller/data
HOST_SECRETS_PATH=/opt/youtube-stats-puller/secrets
DATABASE_URL=sqlite:////app-data/youtube_stats.db
YOUTUBE_API_KEY=
GOOGLE_APPLICATION_CREDENTIALS=/app-secrets/service-account.json
GOOGLE_SHEETS_ENABLED=true
CAPTURE_WINDOW_SECONDS=60
POLL_INTERVAL_SECONDS=15
```

`YOUTUBE_API_KEY` can be either:

- a plaintext API key
- a 1Password secret reference such as `op://Private/youtube-stats-puller/api_key`

Variable meanings:

- `APP_ENV`: environment label only
- `LOG_LEVEL`: stdout log level, usually `INFO`
- `HOST_PORT`: host port published by Docker Compose
- `HOST_DATA_PATH`: host directory mounted to `/app-data`
- `HOST_SECRETS_PATH`: host directory mounted to `/app-secrets`
- `DATABASE_URL`: SQLite path for the app database
- `YOUTUBE_API_KEY`: required for real capture polling
- `GOOGLE_APPLICATION_CREDENTIALS`: optional path to a Google service account JSON file
- `GOOGLE_SHEETS_ENABLED`: enables live Google Sheets writes when set to `true`
- `CAPTURE_WINDOW_SECONDS`: total capture duration
- `POLL_INTERVAL_SECONDS`: seconds between snapshots

For the current default values, one capture polls at offsets `0, 15, 30, 45, 60`.

## 1Password Setup

This project supports loading `YOUTUBE_API_KEY` from 1Password CLI with `op run`.

1. Save the YouTube API key in a 1Password item field, for example `api_key`.
2. Put the secret reference in `.env`:

```env
YOUTUBE_API_KEY=op://Private/youtube-stats-puller/api_key
```

3. Sign in to 1Password CLI:

```bash
op signin
```

4. Start the app with one of these commands:

```bash
make run-op
make docker-up-op
```

Notes:

- `make run` and `make docker-up` are for plaintext `.env` values
- `make run-op` and `make docker-up-op` resolve `op://...` references before launch
- `op run --env-file=.env` is the mechanism used under the hood

Official references:

- [1Password secret references](https://developer.1password.com/docs/cli/secret-reference)
- [1Password `op run`](https://developer.1password.com/docs/cli/reference/commands/run)

## Google Cloud Setup

### 1. Create or pick a project

In Google Cloud Console:

1. Create a new project or pick an existing one.
2. Go to `APIs & Services`.

### 2. Enable the API

Enable:

- `YouTube Data API v3`

### 3. Create an API key

1. Open `APIs & Services` -> `Credentials`
2. Create an API key
3. Restrict it to `YouTube Data API v3`
4. Put the key into `YOUTUBE_API_KEY` in `.env`

Notes:

- This app currently uses the public `videos.list` endpoint.
- You do not need OAuth for the current MVP.
- The app expects you to know the active `video_id` when starting a session.

## Google Sheets Setup

For live spreadsheet updates:

1. Enable the Google Sheets API in Google Cloud.
2. Create a service account.
3. Download the service account JSON credentials.
4. Share your target spreadsheet with the service account email as an editor.
5. Set `GOOGLE_APPLICATION_CREDENTIALS` to the JSON file path.
6. Set `GOOGLE_SHEETS_ENABLED=true`.

For Docker Compose, put the service account JSON at `/opt/youtube-stats-puller/secrets/service-account.json` on the Docker host and set:

```env
GOOGLE_APPLICATION_CREDENTIALS=/app-secrets/service-account.json
GOOGLE_SHEETS_ENABLED=true
```

The `secrets/` directory is gitignored.

When starting a session, include the spreadsheet ID:

```json
{
  "video_id": "YOUR_LIVE_VIDEO_ID",
  "google_sheet_id": "YOUR_GOOGLE_SHEET_ID"
}
```

The app ensures these tabs exist and writes to them:

- `sessions`
- `samples`
- `captures`
- `current`

Your manually-created graph tab should reference `samples` and `captures`.

## Local Development Setup

If you want the shortcut path, use `make init-env`, `make setup`, and `make run`.

### 1. Create a virtual environment

From the repo root:

```bash
/opt/homebrew/bin/python3.12 -m venv .venv
```

If `python3.12` is already on your path:

```bash
python3.12 -m venv .venv
```

### 2. Install dependencies

```bash
.venv/bin/python -m pip install -e '.[dev]'
```

### 3. Create your env file

```bash
cp .env.example .env
```

Then edit `.env` and set `YOUTUBE_API_KEY`.

### 4. Start the server

```bash
.venv/bin/uvicorn app.main:app --reload
```

If `.env` contains a 1Password secret reference, use:

```bash
make run-op
```

The API will be available at:

- `http://127.0.0.1:8000`

Interactive docs:

- `http://127.0.0.1:8000/docs`

## Makefile Shortcuts

The repo now includes a [Makefile](/Users/ethanvosburg/Documents/git/youtube_stats_puller/Makefile) so you do not need to remember the raw commands.

Available shortcuts:

```bash
make help
make init-env
make setup
make run
make run-op
make test
make package
make docker-build
make docker-up
make docker-up-op
make docker-down
make docker-logs
```

Recommended local flow:

```bash
make init-env
make setup
make run
```

Recommended 1Password-backed local flow:

```bash
make init-env
make setup
make run-op
```

Recommended Docker flow:

```bash
make init-env
make docker-up
```

Recommended 1Password-backed Docker flow:

```bash
make init-env
make docker-up-op
```

## Docker Setup

If you want the shortcut path, use `make docker-up`.

### Build the image

```bash
docker build -t youtube-stats-puller .
```

### Run the container

```bash
docker run --rm \
  -p 8008:8000 \
  --env-file .env \
  -v "/opt/youtube-stats-puller/data:/app-data" \
  -v "/opt/youtube-stats-puller/secrets:/app-secrets:ro" \
  youtube-stats-puller
```

Important note about the database path:

- The default Docker `DATABASE_URL=sqlite:////app-data/youtube_stats.db` writes to the mounted data directory.
- On the Docker host, that is `/opt/youtube-stats-puller/data/youtube_stats.db` unless you override `HOST_DATA_PATH`.
- The Google service account JSON should be at `/opt/youtube-stats-puller/secrets/service-account.json` unless you override `HOST_SECRETS_PATH`.

```env
DATABASE_URL=sqlite:////app-data/youtube_stats.db
```

## Docker Compose Setup

The repo includes [docker-compose.yml](/Users/ethanvosburg/Documents/git/youtube_stats_puller/docker-compose.yml) for an easier persistent container run.

Behavior:

- maps host port `8008` to container port `8000`
- reads environment variables from the shell running `docker compose`
- stores the SQLite database in `/opt/youtube-stats-puller/data/youtube_stats.db`
- mounts secrets from `/opt/youtube-stats-puller/secrets` to `/app-secrets`
- restarts automatically unless stopped

Start:

```bash
make docker-up
```

Start with 1Password-backed secrets:

```bash
make docker-up-op
```

Stop:

```bash
make docker-down
```

Logs:

```bash
make docker-logs
```

## Logging

The app logs to stdout, so Docker and Portainer collect the logs automatically.

Useful events logged:

- session start and end
- capture created, started, completed, or failed
- each stored sample
- rejected capture requests when no session is active
- Google Sheets write failures

Local Docker logs:

```bash
make docker-logs
```

Portainer logs:

- open the `youtube-stats-puller` container
- select `Logs`
- keep `LOG_LEVEL=INFO` unless you are troubleshooting

## Portainer Deployment Notes

Recommended Portainer setup:

- Deploy as a Stack using [docker-compose.yml](/Users/ethanvosburg/Documents/git/youtube_stats_puller/docker-compose.yml).
- Set environment variables in the Stack editor or Portainer env UI.
- Persist `/opt/youtube-stats-puller/data` as the host directory for `/app-data`.
- Mount `/opt/youtube-stats-puller/secrets` as the host directory for `/app-secrets`.
- Put the Google service account JSON at `/opt/youtube-stats-puller/secrets/service-account.json`.
- Set `GOOGLE_APPLICATION_CREDENTIALS=/app-secrets/service-account.json`.
- Do not expose host port `8008` publicly unless you add authentication or network restrictions.

Minimum environment variables:

```env
APP_ENV=production
LOG_LEVEL=INFO
HOST_PORT=8008
HOST_DATA_PATH=/opt/youtube-stats-puller/data
HOST_SECRETS_PATH=/opt/youtube-stats-puller/secrets
YOUTUBE_API_KEY=your-youtube-api-key
GOOGLE_SHEETS_ENABLED=true
GOOGLE_APPLICATION_CREDENTIALS=/app-secrets/service-account.json
CAPTURE_WINDOW_SECONDS=60
POLL_INTERVAL_SECONDS=15
```

Production database path:

```env
DATABASE_URL=sqlite:////app-data/youtube_stats.db
```

Security note:

- Put the service behind your LAN, VPN, reverse proxy with auth, or firewall rules. The `/capture` endpoint intentionally accepts repeated button presses, so it should not be open to the public internet.

## First-Time Run Checklist

Before sending captures, confirm:

1. `GET /health` returns `200`.
2. `.env` contains a valid `YOUTUBE_API_KEY`.
3. You know the exact YouTube live `video_id` for the active stream.
4. You can start a session successfully.

## How To Use The App

### 1. Start a stream session

Start one active session for the current live video:

```bash
curl -X POST http://127.0.0.1:8000/session/start \
  -H "Content-Type: application/json" \
  -d '{
    "video_id": "YOUR_LIVE_VIDEO_ID"
  }'
```

Expected result:

- A `200` response with the new active session record
- If the API key works, `video_title` and `channel_title` should populate

Current limitation:

- `channel_id` without `video_id` returns `501` because live video lookup is not implemented yet.

### 2. Check the active session

```bash
curl http://127.0.0.1:8000/session/current
```

### 2.5. End the active session

```bash
curl -X POST http://127.0.0.1:8000/session/end
```

After ending a session, `POST /capture` returns `409` until a new session is started.

If the session is attached to Google Sheets, the matching row in the `sessions` tab is updated with `status=ended` and `ended_at`.

### 3. Fire a capture

You can use either endpoint:

- `POST /captures`
- `POST /capture`
- `GET /capture/quick`, URL-only convenience endpoint for the normal capture window
- `GET /capture/once`, URL-only convenience endpoint for one immediate reading

Companion will likely use `POST /capture`.

Example:

```bash
curl -X POST http://127.0.0.1:8000/capture \
  -H "Content-Type: application/json" \
  -d '{
    "advertiser_id": "redbull",
    "event_id": "stream-2026-06-16-redbull-midroll-01",
    "ad_label": "30s mid-roll",
    "note": "mid-roll read during boss fight"
  }'
```

Field meanings:

- `advertiser_id`: internal sponsor/advertiser identifier
- `event_id`: optional external label for the fired event; generated if omitted
- `ad_label`: optional human label for the ad
- `note`: optional operator note

Expected result:

- `202 Accepted`
- Response includes the capture `id`
- The background job starts immediately

URL-only examples:

```bash
curl "http://127.0.0.1:8000/capture/quick?advertiser_id=hoka&event_id=WSER2026&ad_label=30sec%20fly%20ad&note=none"
```

Use `/capture/quick` when an ad starts. It uses the configured capture window and polling interval.

```bash
curl "http://127.0.0.1:8000/capture/once?advertiser_id=hoka&event_id=WSER2026&ad_label=single%20reading&note=none"
```

Use `/capture/once` when you only want one immediate YouTube reading. It creates a normal capture row with `window_seconds=0`, records one sample, updates Google Sheets if configured, and completes without waiting for the normal one-minute window.

For a browser, Stream Deck, or a Companion action that only accepts one URL, use:

```text
http://YOUR_HOST:8008/capture/quick?advertiser_id=hoka&event_id=WSER2026&ad_label=30sec%20fly%20ad&note=none
```

Spaces must be URL encoded as `%20`.

### 4. Check capture status

```bash
curl http://127.0.0.1:8000/captures/1
```

The response includes:

- status
- summary fields
- sample count
- error message if the capture failed

Capture statuses:

- `pending`
- `running`
- `completed`
- `failed`

## Companion / Stream Deck Setup

Current recommended button flow:

1. Action one: show the sponsor ad in OBS
2. Action two: fire the webhook to this app

For Companion Generic HTTP:

- Method: `POST`
- URL: `http://YOUR_HOST:8008/capture`
- Header: `Content-Type: application/json`
- Body:

```json
{
  "advertiser_id": "redbull",
  "event_id": "stream-2026-06-16-redbull-midroll-01",
  "ad_label": "30s mid-roll",
  "note": "mid-roll read during boss fight"
}
```

Important:

- every webhook call creates a new capture with a new numeric `id`
- `event_id` may be reused if you want one fixed Companion button body; if omitted, the app generates one
- Start the stream session before using the button, or the app returns `409 No active stream session`

## Data Stored

The SQLite database contains:

- `stream_sessions`
- `advertisers`
- `captures`
- `samples`

Each sample stores:

- `offset_seconds`
- `concurrent_viewers`
- `view_count`
- `like_count`
- `comment_count`
- raw JSON payload from YouTube

Each capture stores summary values:

- `viewers_start`
- `viewers_peak`
- `viewers_avg`
- `viewers_end`
- `viewers_delta`
- `views_gained`
- `likes_gained`
- `comments_gained`

## Running Tests

```bash
.venv/bin/pytest -q
```

## Troubleshooting

### `YOUTUBE_API_KEY is not configured`

Cause:

- `.env` is missing the key, or the process was started without loading `.env`

Fix:

- set `YOUTUBE_API_KEY` in `.env`
- restart the server

### `No active stream session`

Cause:

- You fired a capture before calling `POST /session/start`

Fix:

- start a session first

### Capture stays `failed`

Likely causes:

- invalid `video_id`
- invalid or restricted API key
- network failure while polling YouTube

Fix:

1. verify `POST /session/start` with the same `video_id`
2. confirm the stream is actually live
3. confirm the API key has `YouTube Data API v3` enabled

### `channel_id resolution is not implemented yet`

Cause:

- The current MVP does not auto-discover the active live video

Fix:

- start the session with `video_id`

### SQLite file is missing after Docker restart

Cause:

- the database was written inside the container filesystem

Fix:

- mount a host volume
- point `DATABASE_URL` to the mounted path

## Current Constraints And Design Notes

- Background capture jobs are in-process. If the app process dies, running captures die with it.
- The service currently assumes a single active stream session.
- The app currently depends on `video_id`, not `channel_id`.
- Google Sheets and CSV delivery are the next layers to build, but they are not wired yet.

## Recommended Current Operating Flow

1. Start the app.
2. Start your YouTube live stream.
3. Get the live `video_id`.
4. Call `POST /session/start`.
5. Test one manual `POST /capture`.
6. Verify `GET /captures/{id}` reaches `completed`.
7. Point Companion at `/capture`.

## Next Build Steps

The next sensible additions are:

1. `channel_id` to active live `video_id` resolution
2. CSV export endpoint
3. Google Sheets export
4. a durable worker model for captures
