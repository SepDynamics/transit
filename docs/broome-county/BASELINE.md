# Broome County migration baseline

Baseline captured 2026-12-03 (America/Chicago), from workstation `/sep/transit-sentinel`
and the configured production host.

## Repository identity and branch

- Workstation commit: `cb73e34852b61369e2a4678d80003855f0c7d916`
- Starting branch: `main`; working branch created: `feat/broomecounty`
- Starting worktree status: `?? scripts/transit/task.md` only. The task brief was supplied before baseline capture.
- Production commit: `cb73e34852b61369e2a4678d80003855f0c7d916`
- Production worktree status: clean (`git status --short` returned no lines).

## Production runtime and release model

`docker ps` on production showed five containers, all up for approximately four
months: `transit-sentinel-valkey` (healthy), `transit-sentinel-frontend`
(healthy), `transit-sentinel-api` (healthy), `transit-sentinel-ingest`, and
`transit-sentinel-archive`.

The compose render proves that `archive`, `ingest`, and `api` bind-mount
`/sep/transit-sentinel/scripts` to `/app/scripts` and `src` to `/app/src`.
Therefore production runs mounted source code for those services; the matching
image layers are shadowed. `frontend` has no source bind mount. This is the O20
decision: a backend image-only release is not meaningful until the mounts are
removed or made explicitly data-only/image-relative.

The base compose sets `TRANSIT_SYSTEM_NAME=MBTA`, while the production overlay
sets the running `archive`, `ingest`, and `api` agency to `lametro` / `LA Metro`.
This is a configuration discrepancy to resolve before Broome cutover, not a
Broome implementation assumption.

Previous production release metadata captured:

- Production commit: `cb73e34852b61369e2a4678d80003855f0c7d916`
- Images: `transit-frontend:latest` `dd63f9a80a27`; `transit-archive:latest`
  `ebc7008e12bc`; `transit-api:latest` `b090d3327d10`; `transit-ingest:latest`
  `c8bf3241579a`; `redis:7-alpine` `8b81dd37ff02`.
- Compose file SHA-256: base `ec831552b27ce511be67665a550ff945f307c8507b08bf820fa9f0b54bab6705`;
  live override `a719ec6b19a3f3628561ecfaf6c18a6c4e96a4d06666930fba41100ddf1751eb`.
- The host `.env` exists but is not copied into the repository or this record;
  secrets remain on the host. Its exact values are therefore intentionally
  unknown here. Restore requires the host `.env`, the two compose files, the
  listed image IDs, and the mounted data directories.

## Host envelope

Captured during a normal-load sample, not a controlled peak:

| Measure | Value |
|---|---:|
| vCPU | 2 |
| RAM | 3.8 GiB total; 1.9 GiB used; 1.9 GiB available |
| Swap | 2.0 GiB total; 512 MiB used |
| Root disk | 77 GiB total; 38 GiB used; 39 GiB available |
| Container memory | Valkey 836.1 MiB / 1.172 GiB; ingest 269.2 MiB / 768 MiB; API 95.34 MiB / 900 MiB; archive 58.72 MiB / 384 MiB; frontend 6.35 MiB / 192 MiB |

## API latency baseline

Twenty HTTPS requests per endpoint were sampled against production on 2026-12-03.
These are end-to-end public timings, not localhost timings.

| Endpoint | p50 | p95 | max |
|---|---:|---:|---:|
| `/health` | 0.1671 s | 0.2250 s | 0.2306 s |
| `/api/status/network` | 0.1716 s | 0.1895 s | 0.2098 s |
| `/api/status/routes` | 0.3102 s | 0.3532 s | 0.9015 s |

The local API was not running on the workstation (`127.0.0.1:8000` refused the
connection), so no local latency number is claimed.

## Agency-specific assumptions inventory

- `scripts/transit/agencies.py` currently registers only `mbta` and `lametro`.
- `docker-compose.transit.yml` contains an MBTA system-name default; the live
  override contains LA Metro agency/system-name values.
- `scripts/transit/` consumers generally select the agency through
  `TRANSIT_AGENCY` and the adapter registry; no Broome adapter exists yet.
- `ops/systemd/user/` contains MBTA and LA Metro units. They are legacy/backend
  recovery references and must not run beside Compose.
- Frontend copy and runtime defaults describe the current MBTA/LA Metro lanes;
  Broome work must move customer-facing agency identity into configuration.

## Hygiene and regression classification

- Conflict markers were present in `README.md` and `docs/INVESTOR_BRIEF.md` and
  have been resolved on this branch.
- `make frontend-typecheck` passed.
- `make test-transit` passed: 225 tests.
- `make check-transit-case-packs` passed with the restored two-pack MBTA
  regression fixture; `make check-transit-case-packs-lametro` also passed with
  two case packs. The fixture restoration is recorded in the decision log.
- `docs/LIVE_DEPLOYMENT.md` described an MBTA host, but the live overlay and
  runtime selection observed during this baseline are LA Metro. The document is
  now treated as stale until reconciled in O01 follow-up.

## Baseline artifacts

- Verification command record: `output/broomecounty/verification/O01_baseline.log`
- Release/restore inventory: this document's “Previous production release metadata” section
- Execution order: `docs/broome-county/IMPLEMENTATION_PLAN.md`

## O01 exit status

`[x]` The review gate is satisfied: the baseline, complete suite classification,
production runtime evidence, branch, conflict cleanup, deployment-documentation
reconciliation, and release/restore inventory are recorded above.
