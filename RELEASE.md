# Release 0.2.1

Security patch for production logging.

## Fixed

- HTTP client INFO logs are now suppressed.
- YouTube API keys are no longer printed as part of request URLs in Docker or Portainer logs.
- Application lifecycle logs remain available at `INFO`.

## Verification

```bash
make test
make package
make docker-build
```

Expected version response:

```json
{"name":"youtube-stats-puller","version":"0.2.1"}
```

Redeploy the container after updating to this version.
