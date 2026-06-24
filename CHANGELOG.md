# Changelog

## 0.2.1 - 2026-06-23

### Security

- Suppress `httpx` and `httpcore` INFO logs so request query strings cannot expose API keys in Docker or Portainer logs

## 0.2.0 - 2026-06-23

### Added

- Live Google Sheets integration with `sessions`, `samples`, `captures`, and `current` tabs
- Google Sheet attachment during stream session setup
- Session end endpoint with Google Sheets row updates
- Reusable capture webhook payloads with auto-incrementing capture IDs
- Generated event labels when `event_id` is omitted
- Application lifecycle logging for Docker and Portainer
- Portainer deployment guidance and persistent secret/data mounts

### Changed

- Every capture webhook call now creates a new capture
- Google Sheets writes remain non-blocking while SQLite stays the source of truth
- Existing SQLite databases receive lightweight startup migrations

### Known Limits

- `channel_id` to live `video_id` lookup is not implemented yet
- CSV export is not implemented yet
- Capture jobs run in-process rather than through a durable queue

## 0.1.0 - 2026-06-22

Initial working release.

### Added

- FastAPI service with health and version endpoints
- Active stream session management by YouTube `video_id`
- Sponsor capture webhook at `POST /capture` and `POST /captures`
- Background YouTube polling for capture windows
- SQLite persistence for sessions, advertisers, captures, and samples
- Capture summary metrics for viewers, views, likes, and comments
- Dockerfile and Docker Compose support
- Makefile shortcuts for local, Docker, and 1Password-backed runs
- 1Password CLI support for resolving `YOUTUBE_API_KEY`
- README and user guide

### Known Limits

- `channel_id` to live `video_id` lookup is not implemented yet
- CSV export is not implemented yet
- Google Sheets export is not implemented yet
- Capture jobs run in-process rather than through a durable queue
