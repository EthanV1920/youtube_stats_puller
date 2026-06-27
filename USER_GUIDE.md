# User Guide

This guide is for running the app during a real stream.

If you want setup and implementation details, use [README.md](/Users/ethanvosburg/Documents/git/youtube_stats_puller/README.md).

## What This App Does

When you trigger a sponsor ad, this app captures YouTube live stats for that moment.

Current flow:

1. Start the app.
2. Start a stream session with the live `video_id`.
3. Fire a capture when the ad runs.
4. Check the capture result.

## Before You Start

You need:

- a valid `YOUTUBE_API_KEY`
- the live YouTube `video_id`
- the app running locally or in Docker
- a Google Sheet ID if you want live graph updates

If you are using 1Password, you also need:

- 1Password CLI installed
- `op signin` completed

## Quick Start

### Option 1: Local run

First-time setup:

```bash
make init-env
make setup
```

Then edit `.env` and set either:

- a plaintext `YOUTUBE_API_KEY`
- or a 1Password secret reference

Start the app:

```bash
make run
```

If using 1Password:

```bash
make run-op
```

### Option 2: Docker run

First-time setup:

```bash
make init-env
```

Then edit `.env` and set either:

- a plaintext `YOUTUBE_API_KEY`
- or a 1Password secret reference

Start the app:

```bash
make docker-up
```

If using 1Password:

```bash
make docker-up-op
```

## Where The App Lives

Once running:

- app: `http://127.0.0.1:8000`
- docs: `http://127.0.0.1:8000/docs`

## Daily Operator Flow

### 1. Start the app

Use one of:

```bash
make run
make run-op
make docker-up
make docker-up-op
```

### 2. Confirm the app is healthy

```bash
curl http://127.0.0.1:8000/health
```

Expected result:

```json
{"status":"ok"}
```

### 3. Start the stream session

Use the active YouTube live `video_id`.

```bash
curl -X POST http://127.0.0.1:8000/session/start \
  -H "Content-Type: application/json" \
  -d '{
    "video_id": "YOUR_LIVE_VIDEO_ID",
    "google_sheet_id": "YOUR_GOOGLE_SHEET_ID"
  }'
```

Expected result:

- response code `200`
- session status `active`

### 4. Verify the active session

```bash
curl http://127.0.0.1:8000/session/current
```

### 5. Fire a sponsor capture

When the ad runs, send:

```bash
curl -X POST http://127.0.0.1:8000/capture \
  -H "Content-Type: application/json" \
  -d '{
    "advertiser_id": "redbull",
    "event_id": "stream-2026-06-22-redbull-01",
    "ad_label": "30s mid-roll",
    "note": "boss fight ad read"
  }'
```

Expected result:

- response code `202`
- a returned capture `id`

If you need a single URL instead of a JSON POST, use the convenience endpoint:

```text
http://YOUR_HOST:8008/capture/quick?advertiser_id=hoka&event_id=WSER2026&ad_label=30sec%20fly%20ad&note=none
```

That starts the normal capture window using your configured duration and polling interval.

If you only want one immediate reading, use:

```text
http://YOUR_HOST:8008/capture/once?advertiser_id=hoka&event_id=WSER2026&ad_label=single%20reading&note=none
```

`/capture/once` still creates a capture row, writes one sample, updates Google Sheets if configured, and then completes. Use `%20` for spaces in URL values.

### 6. Check the capture result

```bash
curl http://127.0.0.1:8000/captures/1
```

### 7. End the stream session

When the stream is over:

```bash
curl -X POST http://127.0.0.1:8000/session/end
```

After this, capture requests return `409 No active stream session` until you start a new session.

If the session is attached to Google Sheets, the `sessions` tab updates the same session row with `status=ended` and an `ended_at` timestamp.

Important fields:

- `status`
- `sample_count`
- `summary.viewers_start`
- `summary.viewers_peak`
- `summary.viewers_avg`
- `summary.viewers_end`
- `summary.views_gained`

## Companion Setup

Use the Companion button to do two things:

1. show the ad in OBS
2. send the webhook to this app

Suggested webhook settings:

- Method: `POST`
- URL: `http://YOUR_HOST:8008/capture`
- Header: `Content-Type: application/json`

Example body:

```json
{
  "advertiser_id": "redbull",
  "event_id": "stream-2026-06-22-redbull-01",
  "ad_label": "30s mid-roll",
  "note": "boss fight ad read"
}
```

Rules:

- every webhook call creates a new capture with a new numeric `id`
- `event_id` is optional, generated if omitted, and may be reused for a fixed Companion button
- you must start a session before using the button

If your Companion action is easier to run as a single URL, use:

```text
http://YOUR_HOST:8008/capture/quick?advertiser_id=redbull&event_id=stream-2026-06-22-redbull-01&ad_label=30s%20mid-roll&note=boss%20fight%20ad%20read
```

For a one-sample check button, use `/capture/once` with the same query fields.

## 1Password Example

If you want the YouTube API key to come from 1Password, put this in `.env`:

```env
YOUTUBE_API_KEY=op://Private/youtube-stats-puller/api_key
```

Then start with:

```bash
make run-op
```

or:

```bash
make docker-up-op
```

## Google Sheets Live Graphs

If you attach a `google_sheet_id` when starting a session, the app writes to:

- `sessions`
- `samples`
- `captures`
- `current`

Build your manual graph tab from `samples` for live points and `captures` for final sponsor summaries.

To enable writing, set these in `.env`:

```env
GOOGLE_APPLICATION_CREDENTIALS=/app-secrets/service-account.json
GOOGLE_SHEETS_ENABLED=true
```

The Google Sheet must be shared with the service account email as an editor.

For Docker Compose, place the JSON file at `/opt/youtube-stats-puller/secrets/service-account.json` on the Docker host and use:

```env
GOOGLE_APPLICATION_CREDENTIALS=/app-secrets/service-account.json
```

## Common Problems

### Health check fails

The app is not running, or it failed during startup.

Fix:

- start it again with `make run` or `make docker-up`
- check logs if using Docker: `make docker-logs`

## Logs

The app logs to stdout. In Portainer, open the container and select `Logs`.

Useful log lines include:

- `started session`
- `ended session`
- `created capture`
- `started capture`
- `stored sample`
- `completed capture`
- `failed capture`
- `failed sheets write`

Keep `LOG_LEVEL=INFO` for normal use.

### `No active stream session`

You tried to fire a capture before calling `POST /session/start`.

Fix:

- start the session first

### Capture status is `failed`

Likely causes:

- invalid YouTube API key
- invalid `video_id`
- stream not live
- network error

Fix:

1. verify `.env`
2. verify the live `video_id`
3. restart the session
4. retry the capture

### 1Password secret does not resolve

Likely causes:

- not signed in with `op signin`
- wrong `op://...` reference
- used `make run` instead of `make run-op`

Fix:

1. run `op signin`
2. verify the secret reference
3. use the `-op` startup command

## Current Limits

- you must provide a `video_id`; `channel_id` lookup is not built yet
- Google Sheets export is not built yet
- CSV export is not built yet
- captures run in-process, not in a separate worker
