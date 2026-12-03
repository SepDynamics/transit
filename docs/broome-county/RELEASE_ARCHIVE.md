# Previous production release archive

Captured 2026-12-03 before Broome work. This is a metadata and restore record;
the production `.env` is deliberately not copied because it contains secrets.

- Commit: `cb73e34852b61369e2a4678d80003855f0c7d916`
- Compose files: `docker-compose.transit.yml` and
  `docker-compose.live-host.yml` (SHA-256 recorded in `BASELINE.md`)
- Images: `transit-frontend:latest` `dd63f9a80a27`,
  `transit-archive:latest` `ebc7008e12bc`, `transit-api:latest` `b090d3327d10`,
  `transit-ingest:latest` `c8bf3241579a`, `redis:7-alpine` `8b81dd37ff02`
- Runtime data remains on the host under the compose bind mounts and the
  `valkey-data` volume. No data was modified during capture.
- Host `.env`: present on production, contents intentionally redacted.

Restore procedure: check out the recorded commit on the host, restore the two
compose files and original `.env`, ensure the listed image IDs are available,
then run the documented compose start command and `make transit-smoke
ARGS="--base-url http://127.0.0.1:8000"`. Confirm the agency from the rendered
override before exposing traffic.
