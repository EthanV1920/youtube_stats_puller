# Release 0.2.0

This release adds live Google Sheets reporting and the session lifecycle needed for deployment.

## What Is Included

- Attach a Google spreadsheet ID when starting a stream session
- Create and update `sessions`, `samples`, `captures`, and `current` tabs
- Append live sample rows while captures are running
- Append final sponsor capture summaries
- End sessions through `POST /session/end`
- Reuse the same Companion webhook payload repeatedly
- Track every capture using its auto-incrementing numeric `id`
- View lifecycle and failure logs through Docker or Portainer

## Package Commands

```bash
make test
make package
make docker-build
```

## Release Verification

```bash
curl http://127.0.0.1:8000/health
curl http://127.0.0.1:8000/version
```

Expected version response:

```json
{"name":"youtube-stats-puller","version":"0.2.0"}
```

## Deployment Notes

- Persist `/app-data`.
- Mount the Google service account JSON read-only under `/app-secrets`.
- Set `GOOGLE_APPLICATION_CREDENTIALS=/app-secrets/service-account.json`.
- Keep the service behind LAN, VPN, firewall, or authenticated reverse proxy access.
