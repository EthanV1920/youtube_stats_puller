# Release 0.1.0

This is the first usable release of YouTube Live Sponsor Stats.

## What Is Included

- Start a stream session with a YouTube live `video_id`
- Fire sponsor capture events from Companion or curl
- Poll YouTube live stats during the capture window
- Store raw samples and computed summaries in SQLite
- Run locally, with Docker Compose, or with 1Password-backed secrets

## Package Commands

Run tests:

```bash
make test
```

Build Python release artifacts:

```bash
make package
```

Build the Docker image:

```bash
make docker-build
```

Start with Docker Compose:

```bash
make docker-up
```

Start with 1Password-backed secrets:

```bash
make docker-up-op
```

## Release Verification

After starting the service, verify:

```bash
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/version
```

Expected version response:

```json
{"name":"youtube-stats-puller","version":"0.1.0"}
```
