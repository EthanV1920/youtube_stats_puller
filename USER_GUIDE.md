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
    "video_id": "YOUR_LIVE_VIDEO_ID"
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

### 6. Check the capture result

```bash
curl http://127.0.0.1:8000/captures/1
```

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
- URL: `http://YOUR_HOST:8000/capture`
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

- `event_id` should be unique for each ad fire
- you must start a session before using the button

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

## Common Problems

### Health check fails

The app is not running, or it failed during startup.

Fix:

- start it again with `make run` or `make docker-up`
- check logs if using Docker: `make docker-logs`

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
