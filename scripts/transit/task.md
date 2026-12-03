# Transit Sentinel — Broome County Execution Plan

## At a glance

**M0–M3 and O08a verified locally on `feat/broomecounty`. O08b is next.**
The ten distinct schedule archives now have compiled topology and historical
comparisons. The current schedule has structural and scheduled baselines.
Observed realtime remains unavailable.

| Where | Status |
|---|---|
| **Done** | **O01–O04** established the baseline, registered the Broome adapter, acquired the corpus, and validated the GTFS reader. |
| **Done** | **O08a, O06, O05, O07** verified the package contract with a fixture, compiled topology, compared historical schedules, and built baselines. |
| **Next** | **[O08b](#o08b--package-compiler-and-make-targets)** assembles and benchmarks the actual reproducible package. |
| **Later** | **O09–O14** adapt the runtime and build the local demo. **M7–M8** cover production and customer rehearsals. |
| **County permissions (TB)** | Usage notice sent December 3. File the exact sent copy and record the county reply when available. Keep derived outputs local while public use is pending. [Governance note](../../docs/broome-county/DATA_GOVERNANCE_NOTE.md) |
| **Realtime (TA)** | Authorization remains open. Scheduled data and simulation can support the demo. |

The earliest recovered service starts May 7, 2025. The historical compiler
normalizes one archived feed's interleaved stop times. The topology distinguishes
published transfer rules from straight-line candidates. The map review found
candidate links crossing mapped water, so inferred walkability remains
unverified.

[Status ledger](#2-status-ledger) · [Execution order](#4-milestones-and-execution-order) · [Parallel tracks](#6-parallel-tracks) · [Definition of done](#10-definition-of-done)

---

| Field | Value |
|---|---|
| Plan revision | 3 |
| Target customer | Broome County Department of Public Transportation (BC Transit) |
| Development environment | Local workstation — all compilation, validation, image builds |
| Production environment | Existing DigitalOcean droplet — serves only |
| Primary objective | Broome County as the first *compiled agency package*, not a fourth hardcoded deployment |
| Last updated | 2026-12-03 |

---

## 1. How to use this document

### 1.1 Status vocabulary

Use exactly these marks inside checkboxes. Nothing else.

| Mark | Meaning |
|---|---|
| `[ ]` | not started |
| `[~]` | in progress — **append `— <initials> <date>` and one line of state** |
| `[!]` | blocked — **append the blocker in one line** |
| `[x]` | done and **verified by the exit gate**, not by belief |

A checkbox is only `[x]` when the objective's exit gate has been run and passed in
the current tree. If the gate passes but an artifact is missing, the item is `[~]`.

### 1.2 Session resume protocol

Use these four steps to resume a work session.

1. **Read At a glance and §2.** Follow the next local objective in §4. Track
   county outreach and realtime separately.
2. **Run the smoke gate:**
   ```bash
   make test-transit && make frontend-typecheck
   ```
   If this fails, that is the work — fix the tree before adding to it.
3. **Read the newest three entries of §7 (Decision log).** They usually explain why
   something is half-built.
4. **Read the active objective's block in full** and check its assumptions
   against the current branch and verification artifacts.

At the end of every session, update At a glance, the relevant ledger row and
checklists, and the decision log when an implementation choice changed.

### 1.3 Exit gate convention

Every objective has a **Gate** — a command that either exits 0 or does not. Gates
that cannot be shell commands are marked `REVIEW:` and require a named artifact
that a stranger could read to confirm the claim.

Record gate output in the objective's verification artifact, not in chat:

```text
output/broomecounty/verification/O<nn>_<slug>.log
```

### 1.4 Hard constraints (carried from the original brief, unchanged)

- Use the existing repository and droplet. **No new droplet, no Kubernetes, no
  PostgreSQL, no GPU in the serving path.**
- MBTA and LA Metro stay green. Existing case packs are the regression reference.
- Expensive work happens locally. The droplet receives artifacts, never source
  archives.
- Always distinguish **scheduled / live / historical / simulated / replay** data.
  Never let one masquerade as another.
- Never present missing telemetry as healthy service. Absent data is `unavailable`.
- Every optimization and every claim needs a measurement behind it.

---

## 2. Status ledger

Rows follow the execution order in §4. Gate summaries point to the full
criteria in §5.

| ID | Objective | Milestone | Env | Status | Gate |
|---|---|---|---|---|---|
| O01 | Existing system baseline | **M0** | both | `[x]` | `REVIEW` `docs/broome-county/BASELINE.md` |
| O02 | Broome County agency adapter | **M1** | local | `[x]` | `make test-transit` + `transit-archive --agency broomecounty` |
| O03 | Historical GTFS corpus | **M2** | local | `[x]` | `REVIEW` `output/broomecounty/acquisition_report.json` |
| O04 | Normalize + validate datasets | **M2** | local | `[x]` | `REVIEW` `data_quality_report.json` findings classified and all acceptance checks true |
| O08a | Package schema + validator | **M4** | local | `[x]` | `make check-transit-agency-package` + `make test-transit` |
| O06 | Network topology compiler | **M3** | local | `[x]` | `make test-transit` + compile run |
| O05 | Historical network evolution | **M3** | local | `[x]` | `REVIEW` `version_timeline.json` ≥ 3 versions |
| O07 | Structural + scheduled baselines | **M3** | local | `[x]` | `REVIEW` `baseline_confidence.json` |
| O08b | Package compiler + Make targets | **M4** | local | `[ ]` **Next** | Compile, verify, check package, compare member checksums across builds |
| O09 | Explicit operating modes | **M5** | local | `[ ]` | `REVIEW` mode in every `/api` envelope |
| O10 | Compiled-package loader | **M5** | local | `[ ]` | `transit-api` boots from package only |
| O11 | Broome scoring configuration | **M5** | local | `[ ]` | `make check-transit-case-packs-lametro` still green |
| O12 | Demonstration case packs (BC-001..010) | **M6** | local | `[ ]` | `make check-transit-case-packs-broomecounty` |
| O13 | Public frontend reconfigured | **M6** | local | `[ ]` | `REVIEW` browser pass, no prior-agency strings |
| O14 | Operational demonstration flow | **M6** | local | `[ ]` | `REVIEW` scripted demo run |
| O17 | Runtime processing optimization | **M7** | local | `[ ]` | `REVIEW` perf report vs M0 baseline |
| O18 | Production compose overlay | **M7** | local | `[ ]` | `docker compose ... config --quiet` |
| O19 | Local integration verification | **M7** | local | `[ ]` | `make check-all` + scenario suite |
| O20 | Production release build | **M7** | local | `[ ]` | `sha256sum -c checksums.sha256` |
| O21 | Transfer + droplet sync | **M7** | both | `[ ]` | `REVIEW` revision match |
| O22 | Production cutover | **M7** | droplet | `[ ]` | `curl -fsS http://127.0.0.1:8000/health` |
| O23 | Production perf + recovery | **M7** | droplet | `[ ]` | `REVIEW` `PRODUCTION_VERIFICATION.md` |
| O15 | Droplet feed monitoring | **M7** | both | `[ ]` | `REVIEW` monitor state transitions |
| O24 | Package update lifecycle | **M7** | both | `[ ]` | `make broome-verify` |
| O25 | Customer demo readiness | **M8** | production | `[ ]` | `REVIEW` demo script dry run |
| **TA** | **Realtime authorization track** | parallel | — | `[ ]` | `REVIEW` `REALTIME_INTEGRATION.md` |
| **TB** | **County outreach / permissions track** | parallel | — | `[~]` — Codex 2026-12-03. Usage notice sent. Exact sent copy and county reply pending. | `REVIEW` governance note with terms, sent request, and response status |

---

## 3. Current workspace and production baseline

Workspace checked December 3, 2026. Production observations are from O01.

### 3.1 What actually exists

- **Agencies:** `scripts/transit/agencies.py` registers `mbta`, `lametro`, and
  `broomecounty`. The Broome adapter archives the official static feed, skips
  absent realtime URLs, and reports unavailable realtime telemetry.
- **Makefile:** `check-transit-agency-package` validates the package directory. Other working targets:
  `transit-archive`, `transit-ingest`, `transit-api`, `transit-replay`,
  `transit-compile-topology`, `transit-build-baselines`, `transit-demo-seed`,
  `transit-smoke`, `transit-live-health`, `transit-proof-window`,
  `check-all`, `check-transit`, `check-transit-case-packs`,
  `check-transit-case-packs-lametro`. O08b adds package compilation and acquisition commands.
- **Topology compiler:** `compile_topology.py` takes positional `source` + `output`
  and flags `--feed-label`, `--max-nearby-walk-meters` (default 250),
  `--walking-speed-mps` (default 1.2), `--station-transfer-floor-seconds`
  (default 60). It streams `stop_times` and expects each trip's rows to be
  grouped and sequenced. Use `--normalize-stop-times` for validated archives with interleaved rows.
- **GTFS parsing:** `load_gtfs_catalog` in `feeds.py` reads `routes`, `trips`,
  `stops`, `stop_times`, `transfers`, `calendar`, `shapes`, `agency`,
  `calendar_dates`, `frequencies`, and `feed_info`. Calendar queries apply
  exceptions and the GTFS service-day clock. Stop times retain their source
  strings and support hours through 47.
- **Feeds on disk:** MBTA and Broome County. Broome's ZIPs and local evidence
  are in Git-ignored directories. See the
  [archive manifest](../../output/broomecounty/archive_manifest.json).
- **Case packs:** both MBTA and LA Metro regression suites pass. Broome's ten
  case packs are scheduled for O12.
- **Frontend:** `apps/frontend/src/pages/` contains `StatusPage/` and
  `LiveConsole/`. Routing is a two-value hash switch (`#status`, `#ops`) in
  `App.tsx`. MapLibre is installed and `StatusPage` lazy-loads `TransitMap`.
  O13/O14 still need the Broome views and navigation.
- **Compose:** `docker-compose.transit.yml` is a single stack with
  `TRANSIT_SYSTEM_NAME: "MBTA"` hardcoded on the `api` service. The archive,
  ingest, and API services bind-mount `./scripts` and `./src` over the image. The O01
  baseline observed the LA Metro production overlay. O18 needs an image-based
  Broome configuration before O20/O21. [Production baseline](../../docs/broome-county/BASELINE.md)
- **Ops units:** per-agency systemd units exist under `ops/systemd/user/` for mbta
  and lametro. O22 must confirm none survive cutover.

---

## 4. Milestones and execution order

Follow this order. Objective numbers keep their original meaning. O08a belongs
to M4 and comes first in the remaining local work so its contract guides M3.

```text
M0  Truth & hygiene              O01                     complete
M1  Adapter + first real feed    O02                     complete
M2  Corpus + validation          O03 → O04               complete
M4  Package schema + validator   O08a                    complete
M3  Network understanding       O06 → O05 → O07         complete
M4  Package compiler             O08b                    next, local
M5  Runtime adaptation           O09 → O10 → O11         local
M6  Demonstration surface        O12 → O13 → O14         local
M7  Production                   O17 → O18 → O19 → O20 →
                                 O21 → O22 → O23 → O15 → O24   both
M8  Customer readiness           O25                     production

TA  Realtime authorization       parallel, optional for the scheduled demo
TB  County outreach              notice sent, public use decision pending
```

O06 gives O05 stable route and stop identities. O08b packages the outputs from
O05–O07. O17 compares the package runtime to the O01 baseline, and O15 sets up
monitoring once the package is running on the droplet. The local work can
proceed while the county replies. Use the TB decision to clear public release.

---

## 5. Objective blocks

Each block lists its goal, prerequisites, work, gate, artifacts, and traps.
Use §4 to choose the next block, then work through that block's checkboxes.

---

### M0 — Truth and hygiene

---

#### O01 — Establish the existing system baseline

**Goal:** a written, dated record of what the system does today, so every later
claim of "improvement" or "no regression" is falsifiable.

**Depends on:** nothing.

**Work**

- [x] Record `git rev-parse HEAD` and `git status --short` for the workstation.
- [x] Record the droplet's commit and `docker ps` output.
- [x] **Resolve the compose bind-mount question** (see §3.1). Decide and write
      down: does the droplet run image code or mounted code? This determines
      whether O20's image build is meaningful. Add the decision to §10.
- [x] Capture `docker stats --no-stream`, `free -h`, `df -h`, `nproc` on the
      droplet, during normal load.
- [x] Time the current API: `/health`, `/api/status/network`, and one heavier
      read. Record p50/p95 over ≥ 20 requests.
- [x] Inventory every MBTA- and LA-Metro-specific assumption: grep `agencies.py`
      consumers, `TRANSIT_SYSTEM_NAME`, frontend copy, systemd units, compose.
- [x] Resolve conflict markers in `README.md` and `docs/INVESTOR_BRIEF.md`.
- [x] Run and classify the existing suite. The missing MBTA fixtures were
      restored from the last known fixture commit for the two-pack test
      contract; `make test-transit` and both agency case-pack gates are green.
- [x] Reconcile `docs/LIVE_DEPLOYMENT.md` with the compose file as it actually is.
- [x] Create branch `feat/broomecounty` from the recorded commit.
- [x] Archive the previous production release: compose file, env, image tags,
      data package, and a restore note.

**Gate:** `REVIEW` — `docs/broome-county/BASELINE.md` exists and answers every
line above with a concrete value or an explicit "unknown, because…".

**Artifacts**

```text
docs/broome-county/BASELINE.md
docs/broome-county/IMPLEMENTATION_PLAN.md   (this file's §4, copied with dates)
output/broomecounty/verification/O01_baseline.log
```

**Traps**

- `docker stats` on an idle droplet is not a baseline. Sample during the busiest
  observed window, or state that the sample is idle.
- Do not "fix" the missing mbta case pack by deleting the Makefile target; the
  regression value is the point.

---

### M1 — Adapter and first real feed

---

#### O02 — Broome County as a supported agency

**Goal:** `broomecounty` is selectable through the same mechanism as `mbta` and
`lametro`, and a missing realtime feed is a normal state rather than a crash.

**Depends on:** O01.

**Work**

- [x] Add a `broomecounty` entry to `TRANSIT_AGENCY_ADAPTERS` in `agencies.py`
      with `system_name="BC Transit"`, `timezone_name="America/New_York"`,
      `archive_root="data/feeds/broomecounty"`,
      `static_feed_filename="BCT_GTFS.zip"`, and **no** realtime URLs.
- [x] Add explicit capability flags to `TransitAgencyAdapter`
      (e.g. `supports_vehicle_positions`, `supports_trip_updates`,
      `supports_alerts`, `supports_realtime`), defaulting to the current
      behaviour for mbta/lametro. Do not infer capability from a URL being set.
- [x] Audit `archive.py` `FeedTarget` construction: confirm a `None` URL is
      skipped, not fetched. If it is fetched, fix it here — this is the whole
      point of the objective.
- [x] Audit `ingest.py` for required-realtime assumptions: what happens with zero
      vehicles, zero trip updates, zero alerts? Missing must be recorded as
      `unavailable`, never as zero-delay or healthy.
- [x] Verify the county feed URL resolves *today* and record the response headers,
      `Content-Length`, and `Last-Modified`:
      `https://www.gobroomecounty.com/sites/default/files/dept/transit/BCT_GTFS.zip`
- [x] Confirm the archive service can fetch and store it into
      `data/feeds/broomecounty/current/`.
- [x] Register the agency in the runtime config path so the API reports
      `broomecounty` / `BC Transit` rather than an MBTA default.
- [x] Grep the API and frontend for agency-name literals that now need to come
      from config instead. Fix the ones on the Broome path.
- [x] Add `registry/broomecounty.yaml` with the agency definition, feed URL,
      refresh interval, and capability block.
- [x] Tests: adapter selection, missing-realtime tolerance, capability reporting.

**Gate**

```bash
make test-transit
make transit-archive ARGS="--agency broomecounty --once"
ls -l data/feeds/broomecounty/current/BCT_GTFS.zip
```

Pass condition: suite green, archive run exits 0 with **no** attempt to fetch a
nonexistent realtime feed, and the zip exists with a nonzero size.

**Artifacts**

```text
data/feeds/broomecounty/current/BCT_GTFS.zip
data/feeds/broomecounty/current/manifest.json
registry/broomecounty.yaml
tests/transit/test_broomecounty_adapter.py
```

**Traps**

- The three realtime filenames have dataclass defaults, so "URL is None" does not
  by itself mean "not expected". Check the consumer, not the definition.
- Do not copy MBTA's `_enhanced.json` naming into the Broome adapter — it implies
  a format the county does not publish.

---

### M2 — Corpus and validation

---

#### O03 — Build the historical GTFS corpus

**Goal:** every obtainable Broome County feed version on local disk, immutable,
checksummed, and dated by *actual service dates* rather than by filename.

**Depends on:** O02.

**Work**

- [x] Build `output/broomecounty/source_inventory.json` covering the nine known
      filenames plus anything discoverable through Transitland
      (`f-broome~county~ny~us` / `o-dr6p-broomecounty`).
- [x] Attempt every URL. Record status code, redirect chain, `Content-Length`,
      `Last-Modified`, `ETag`, and retrieval timestamp for each.
- [x] Store each success immutably under `data/feeds/broomecounty/archive/<date>/`
      with the original filename preserved and the file set read-only.
- [x] SHA-256 every archive. Flag duplicates by checksum — a filename date is not a
      version.
- [x] Open each archive and extract real coverage: min/max `feed_start_date` and
      `feed_end_date` from `feed_info.txt`, else min/max `calendar.txt` ranges,
      else min/max `calendar_dates.txt`. Record it; this is the authoritative date.
- [x] Note publisher version identifiers where present (`feed_version`).
- [x] Record missing/invalid archives explicitly with the failure mode.
- [x] Record observed licensing: the county's GTFS page terms, and whether
      redistribution of derived artifacts is permitted.
- [x] Send the usage notification the county's GTFS page requests (also track TB).
      The sender confirmed delivery was initiated on 2026-12-03.

**Gate:** `REVIEW` — `acquisition_report.json` accounts for all nine known
sources with one of: `ok`, `http_<code>`, `invalid_zip`, `duplicate_of:<sha>`.

**Result (2026-12-03):** Passed. All nine original historical URLs returned
HTTP 403 after redirect. The Mobility Database and the county current feed
yielded ten distinct ZIPs. Their SHA-1 values match ten of the 28 Transitland
version records. Transitland downloads returned HTTP 401. The Wayback
availability queries returned no captures and the CDX request timed out. All
local versions have publisher-declared coverage in `feed_info.txt`, with
start dates from 2025-05-07 through 2026-08-21.

**Artifacts**

```text
data/feeds/broomecounty/current/
data/feeds/broomecounty/archive/<service-start-date>/<sha256>/<filename>
output/broomecounty/source_inventory.json
output/broomecounty/archive_manifest.json
output/broomecounty/acquisition_report.json
output/broomecounty/verification/O03_acquisition.log
docs/broome-county/DATA_GOVERNANCE_NOTE.md
```

**Traps**

- Filename dates (`081623`) are publication hints, not service windows. Two
  files can describe the same service dates.
- An archive that 404s today may exist in the Wayback Machine; record attempts,
  do not fabricate coverage.
- Nothing here ever goes to the droplet. Only derived packages do.

---

#### O04 — Normalize and validate the datasets

**Goal:** a feed reader that handles the GTFS the county actually publishes,
with a written record of every deviation from the spec.

**Depends on:** O03.

**Work**

- [x] Add `agency.txt` parsing (agency id, name, url, timezone, lang) in `load_gtfs_catalog`.
- [x] Add `calendar_dates.txt` parsing and apply `exception_type` 1/2 on top of
      `calendar.txt`. Without this, holidays are wrong.
- [x] Add `feed_info.txt` parsing (publisher, version, start/end, lang).
- [x] Add `frequencies.txt` parsing if present; headway-based trips must not be
      silently dropped.
- [x] Add a GTFS time parser: `HH:MM:SS` with `HH` up to 47, returning seconds
      since service-day midnight. Keep the raw string for provenance.
- [x] Handle BOM (`utf-8-sig`), CRLF, ragged rows, empty optional columns, and
      numeric fields containing whitespace.
- [x] Emit calendar queries in `America/New_York`, resolving DST transitions on a
      given date rather than assuming a fixed UTC offset.
- [x] Validation checks, each producing a machine-readable finding:
  - [x] every trip resolves to an existing route;
  - [x] every stop_time resolves to an existing trip and stop;
  - [x] `stop_sequence` strictly increasing per trip;
  - [x] coordinates present, in-range, and inside a sane Broome County bounding box;
  - [x] shapes referenced by trips exist, or the trip is listed as shape-less;
  - [x] transfers reference existing stops;
  - [x] `calendar` plus `calendar_dates` yields ≥ 1 active service day per trip.
- [x] Run the MobilityData canonical GTFS validator on the current archive and
      store the raw report. Do not suppress its errors; classify them.
- [x] Cross-check entity counts against the Transitland version that reports
      23 routes / 797 stops — as a *version-specific* check, not a hardcoded
      expectation.

**Gate:** `REVIEW` — `data_quality_report.json` lists every finding with a
severity and a disposition, and all `acceptance` checks read `true`.

**Result (2026-12-03):** Local checks covered the ten distinct ZIPs and found
no broken references, duplicate stop sequences, invalid stop coordinates, or
trips without active service. The October 23, 2025 snapshot has 16 input rows
out of sequence, which sort into valid trip sequences. All ten ZIPs carry
calendar exceptions and publisher feed metadata. Their frequency tables have
headers and zero periods.

MobilityData's canonical validator 9.0.1 reported zero errors, four warnings
for missing recommended headsigns, and nine informational notices. One
transfer has a published 30-second minimum over about 108 meters. Review it
during topology compilation before using that minimum as a walking estimate.
The current ZIP matches Transitland's 23 routes and 797 stops for the exact
SHA-1 version.

**Artifacts**

```text
output/broomecounty/validation/current_validation.json
output/broomecounty/validation/historical_validation.json
output/broomecounty/validation/entity_counts.json
output/broomecounty/validation/data_quality_report.json
scripts/transit/validate_broomecounty.py
tests/transit/test_broomecounty_feeds.py
output/broomecounty/verification/O04_validation.log
```

**Traps**

- `load_gtfs_catalog` reads whole files into memory. `stop_times.txt` for a small
  agency is fine; keep it that way rather than importing a streaming abstraction
  two other modules do not use.
- Treating the validator's `foreign_key_violation` output as noise is how bad
  topology gets built. Resolve or document each one.

---

### M3 — Network understanding

---

#### O06 — Compile the Broome County network topology

**Goal:** one compiled, queryable network artifact per feed version, produced by
the existing compiler.

**Depends on:** O04 and the O08a package contract.

**Work**

- [x] Run the existing compiler against the current feed unchanged:
      ```bash
      make transit-compile-topology ARGS="\
        data/feeds/broomecounty/current/BCT_GTFS.zip \
        output/broomecounty/topology/topology.json.gz \
        --feed-label broomecounty"
      ```
- [x] Confirm it completes without pre-normalization. If it fails on stop_time
      grouping or ordering, record the exact failure and add only the minimal
      normalization step required — do not rewrite the compiler.
- [x] Verify the compiled output: route count, stop count, ordered stop sequences
      per pattern, and ride edges with sane travel times.
- [x] Check that BCT's route/direction conventions match the compiler's
      assumptions (`direction_id` present and meaningful, `trip_headsign` usable).
- [x] Record transfer inference results at the default 250 m / 1.2 m/s and note
      whether downtown Binghamton transfers are inferred or explicitly listed in
      `transfers.txt`.
- [x] Emit the companion artifacts: route patterns, transfer graph, geometry,
      critical nodes, route alternatives.
- [x] Confirm the artifact loads under the existing
      `TRANSIT_ADVISORY_TOPOLOGY_PATH` consumer.
- [x] Run the topology test target and keep it green.

**Gate**

```bash
make test-transit
make transit-compile-topology ARGS="data/feeds/broomecounty/current/BCT_GTFS.zip output/broomecounty/topology/topology.json.gz --feed-label broomecounty"
python3 -c "import gzip,json;d=json.load(gzip.open('output/broomecounty/topology/topology.json.gz'));print(d['feed_label'],len(d['routes']),len(d['stops']))"
```

Pass condition: exit 0, and route/stop counts match the validated feed counts
from O04 exactly.

**Result (2026-12-03).** The current ZIP compiled unchanged and its route and
stop counts matched O04. All ten archive variants compiled with matching
counts. Only the October 23, 2025 ZIP needed opt-in stop-time sorting. Route
directions use both published direction IDs. Four trips lack headsigns.
Ride edges with valid timed endpoints had positive durations. Other
durations remain unavailable. The existing API consumer loaded the artifact.

BC Junction contains agency-defined and inferred transfers. The compiler's
walking floor raised the published Washington/Main transfer from 30 to 90
seconds. A local overlay with USGS hydrography identified straight-line
transfer candidates crossing mapped water. Those links represent structural
possibilities with unverified pedestrian access. See
`output/broomecounty/verification/O06_topology.log`.

**Artifacts**

```text
output/broomecounty/topology/topology.json.gz
output/broomecounty/topology/route_patterns.json
output/broomecounty/topology/transfer_graph.json.gz
output/broomecounty/topology/network_geometry.geojson.gz
output/broomecounty/topology/critical_nodes.json
output/broomecounty/topology/route_alternatives.json
```

**Traps**

- The compiler infers "nearby stop" transfers from geometry. On a small network a
  250 m radius can invent transfers across a river or a rail line. Sanity-check a
  sample against the map before trusting downstream transfer metrics.
- Counts that "roughly match" are not a match. Exact equality is the gate.

---

#### O05 — Analyze historical network evolution

**Goal:** any two archived versions can be compared, with changes attributable to
their source archives.

**Depends on:** O06.

**Work**

- [x] Compile topology for every usable archive into
      `output/broomecounty/topology/versions/<service_date>/`.
- [x] Build `version_timeline.json`: version id, source sha256, service window,
      route count, stop count, trip count.
- [x] Route matching across versions: match on `route_id`, then on
      short-name/normalized long-name, then on stop-sequence similarity. Record
      which method matched each pair.
- [x] Stop matching across versions: match on `stop_id`, then on
      parent station, then on coordinate proximity (≤ 30 m) plus name similarity.
      Record renames and relocations separately.
- [x] Identify added, removed, and renamed routes and stops.
- [x] Detect geometry changes for matched routes (shape point deltas, length
      delta beyond a stated threshold).
- [x] Compute per-version: scheduled trips per service day, departures per route
      per period, first/last departure, geographic bounding box and stop
      distribution.
- [x] Compute connectivity deltas: reachable stop pairs, transfer opportunities.
- [x] Classify every change as `service`, `structural`, or `metadata-only`, and
      keep the classification rule in code, not in prose.
- [x] Publish precomputed change records so the runtime never parses old zips.

**Gate:** `REVIEW` — `version_timeline.json` has ≥ 3 versions with distinct
service windows, and `route_changes.json` classifies 100 % of route deltas.

**Result (2026-12-03).** The timeline covers ten unique ZIPs across eight
distinct service windows. All 45 version pairs have classified comparisons.
Departure schedule deltas compare shared dates where coverage overlaps.
Per-version schedule statistics cover the full published service window.
Nearby transfer candidates contribute to structural reachability estimates.
See `output/broomecounty/verification/O05_history.log`.

**Artifacts**

```text
output/broomecounty/history/version_timeline.json
output/broomecounty/history/route_changes.json
output/broomecounty/history/stop_changes.json
output/broomecounty/history/service_changes.json
output/broomecounty/history/connectivity_changes.json
output/broomecounty/history/historical_statistics.json
```

**Traps**

- Overlapping service windows are normal (a new feed published before the old one
  expires). Order versions by service start, not by download date.
- Historical schedule change is not observed operational performance. Never phrase
  a route removal as "service degradation".
- Two archives with identical checksums are one version, not two data points.

---

#### O07 — Structural and scheduled baselines

**Goal:** an expected-normal representation of scheduled operations, clearly not
a reliability claim.

**Depends on:** O05, O06.

**Work**

- [x] Keep the three baseline categories physically separate in the output:
      structural (topology/connectivity), scheduled (GTFS-derived expectations),
      observed (empty for Broome until realtime exists).
- [x] Extend or supplement `build_baselines.py`, which today consumes *evidence*
      records. Do not feed historical GTFS into the evidence path — it would
      launder schedule into observation.
- [x] Per route, direction, and service period compute: scheduled headway
      distribution, segment travel times, trip duration distribution, first/last
      departure.
- [x] Compute scheduled dwell time where `stop_times` carries arrival ≠ departure.
- [x] Compute transfer margins for each feasible connection at shared stops.
- [x] Compute service frequency per route and attach the consequence model input:
      for a 60-minute route a missed trip is categorically different from a
      10-minute route.
- [x] Identify low-redundancy routes and periods (single route, no alternative
      within a walking radius).
- [x] Emit `baseline_confidence.json` stating, per metric, the source (GTFS
      version, sha256), the sample size, and the confidence level — with every
      observed-data field explicitly `unavailable`.
- [x] Weekday / Saturday / Sunday / holiday variants must differ; assert that in
      a test.

**Gate:** `REVIEW` — every route in the current feed has a scheduled baseline
entry, and `baseline_confidence.json` contains no metric claiming observed data.

**Result (2026-12-03).** Every current-feed route has a scheduled entry.
Weekday, Saturday, Sunday, and exception-date profiles differ. Transfer
margins cover explicitly timed shared-stop connections with up to one hour
of margin on the same service date. Observed data has zero samples and
availability `unavailable`. See
`output/broomecounty/verification/O07_baselines.log`.

**Artifacts**

```text
output/broomecounty/baselines/structural_baseline.json
output/broomecounty/baselines/scheduled_baseline.json
output/broomecounty/baselines/transfer_baseline.json
output/broomecounty/baselines/route_profiles.json
output/broomecounty/baselines/baseline_confidence.json
```

**Traps**

- A weekday/Saturday difference in trip counts is the fastest sanity check that
  calendar handling works. If they match exactly, `calendar.txt` is being ignored.
- Do not compute "on-time performance" here. There is no observed data.

---

### M4 — Package pipeline (the architectural spine)

---

#### O08a — Package schema, manifest, and validator

**Goal:** the artifact contract everything else writes into, defined before
anything writes into it.

**Depends on:** O04.

**Work**

- [x] Write `docs/broome-county/PACKAGE_SCHEMA.md` — the authoritative spec:
      file list, required vs optional members, types, versioning rules, and the
      compatibility policy (what a schema bump means for an old package).
- [x] Define `manifest.json` (schema below) with every count generated from the
      compiled artifacts, never hand-written.
- [x] Decide the capability block semantics: capability is a statement about
      *available data*, derived from the compile, not from config.
- [x] Implement the validator: verify checksums, verify required members exist,
      verify declared counts equal actual counts, verify schema version is
      supported, verify `compiler_git_commit` is a real commit.
- [x] Add `make check-transit-agency-package AGENCY=<key>` that validates a
      package directory and exits nonzero on any mismatch.
- [x] Exercise the validator against a representative Broome-shaped fixture
      before the O08b compiler produces the actual package.
- [x] Add tests: tampered checksum, missing member, wrong count, unsupported
      schema version, truncated gzip.

**Manifest contract**

```json
{
  "agency": "broomecounty",
  "package_schema_version": 1,
  "source_feed_sha256": "...",
  "source_service_start": "YYYY-MM-DD",
  "source_service_end": "YYYY-MM-DD",
  "compiler_git_commit": "...",
  "compiled_at": "ISO-8601Z",
  "counts": { "routes": 0, "stops": 0, "trips": 0, "patterns": 0 },
  "capabilities": {
    "scheduled_service": true,
    "historical_comparison": true,
    "topology": true,
    "transfer_analysis": true,
    "simulation": true,
    "observed_realtime": false
  },
  "members": [{ "path": "network.sqlite", "sha256": "...", "bytes": 0 }]
}
```

**Gate**

```bash
make check-transit-agency-package AGENCY=broomecounty
make test-transit
```

**Result (2026-12-03).** The Make gate passed with
`PACKAGE_DIR=output/broomecounty/package-fixture`. The directory contains a
synthetic Broome-style package. Nine validator tests passed. See
`output/broomecounty/verification/O08a_package_schema.log`.

**Artifacts**

```text
docs/broome-county/PACKAGE_SCHEMA.md
scripts/transit/agency_package.py            (schema, manifest, validation)
tests/transit/test_agency_package.py
```

**Traps**

- If the validator is written after the compiler, it validates whatever the
  compiler happens to emit. Write the validator against the spec, then make the
  compiler satisfy it.
- `compiled_at` must not participate in the reproducibility check; exclude it and
  `compiler_git_commit` from the content digest, or reproducibility is untestable.

---

#### O08b — Package compiler and Make targets

**Goal:** one command turns a static feed into a verified, portable, deployable
package.

**Depends on:** O08a and the O05–O07 outputs.

**Work**

- [ ] Implement the compiler as a single entry point that runs acquire → validate
      → compile topology → baselines → history → package.
- [ ] Generate `network.sqlite` as read-only, indexed for the runtime's actual
      query shapes (route by id, stops near a point, departures at a stop on a
      date, trip by id). Add indexes deliberately and measure them.
- [ ] Include only runtime-required artifacts. The runtime must never need the
      original zip, `stop_times.txt`, or the historical corpus.
- [ ] Gzip large geometry and topology members; record both compressed and
      uncompressed sizes in the manifest.
- [ ] Record provenance in the package: source URL, retrieval timestamp, sha256,
      compiler commit, schema version.
- [ ] Make compilation reproducible: same input + same compiler commit ⇒ identical
      member checksums. Verify by compiling twice and diffing.
- [ ] Add the Make surface:
      ```bash
      make transit-agency-acquire  AGENCY=broomecounty
      make transit-agency-validate AGENCY=broomecounty
      make transit-agency-compile  AGENCY=broomecounty
      make transit-agency-verify   AGENCY=broomecounty
      ```
- [ ] Measure and record: package size, member count, sqlite size, cold load time,
      warm query latency. This is the O17 baseline.
- [ ] Confirm atomicity: package can be replaced without rebuilding the app.

**Gate**

```bash
make transit-agency-compile AGENCY=broomecounty
make transit-agency-verify  AGENCY=broomecounty
make check-transit-agency-package AGENCY=broomecounty
```

Pass condition: all exit 0; compiling twice yields identical member checksums.

**Artifacts**

```text
output/broomecounty/package/manifest.json
output/broomecounty/package/network.sqlite
output/broomecounty/package/topology.json.gz
output/broomecounty/package/geometry/{routes,stops}.geojson.gz
output/broomecounty/package/baselines/{structural,scheduled,transfers}.json
output/broomecounty/package/historical/{versions,changes}.json
output/broomecounty/package/validation/summary.json
output/broomecounty/package/checksums.sha256
output/broomecounty/verification/O08b_sizes.log
```

**Traps**

- A package that still requires `stop_times.txt` at runtime has not solved the
  problem — it has moved it.
- SQLite is not "free": a badly chosen index turns a 2 ms point lookup into a
  200 ms scan on a droplet with a shared CPU. Measure with `EXPLAIN QUERY PLAN`.
- Do not include the raw historical zips "just in case". That is the one artifact
  the brief explicitly forbids shipping.

---
### M5 — Runtime adaptation

---

#### O09 — Explicit operating modes

**Goal:** every response and screen states which evidence class it is showing, and
no mode can impersonate another.

**Depends on:** O08b.

**Work**

- [ ] Define the mode enum in one place:
      `scheduled | live | historical | simulation | replay`.
- [ ] Resolve the active mode at startup from configuration plus capability, not
      from "is there telemetry right now". A feed that is temporarily empty must
      not silently downgrade live to scheduled without saying so.
- [ ] Include `mode` and `source_feed_sha256` (or package version) in every API
      response envelope, including error responses.
- [ ] Include the mode in every frontend view header, visibly, not in a tooltip.
- [ ] Enforce the isolation rules:
  - simulation writes must be physically unable to reach the live store;
  - replay must read from its own namespace and never overwrite current
    observations;
  - historical queries must be date-scoped and cannot be returned as "current".
- [ ] Implement capability detection from the package: a package without
      `observed_realtime` refuses to enter `live`.
- [ ] Implement `unavailable` and `stale` as first-class data states with
      thresholds (e.g. telemetry older than N seconds is `stale`).
- [ ] Ensure no code path maps absent telemetry to `healthy`, `on_time`, or
      `zero_delay`.
- [ ] Tests: mode resolution matrix; absence of telemetry produces `unavailable`;
      simulation cannot write to live.

**Gate:** `REVIEW` — every `/api` route responds with a `mode` field; a test
asserts simulation isolation.

**Artifacts**

```text
scripts/transit/operating_mode.py
tests/transit/test_operating_mode.py
output/broomecounty/verification/O09_mode_matrix.log
```

**Traps**

- `TRANSIT_NOTIFY_SCOPE=live` already exists in compose. Decide whether it means
  "only alert on live data" or "alerts are dispatched live" and make it explicit.
  Two meanings for one flag is how simulated incidents page someone.

---

#### O10 — Compiled-package loader

**Goal:** the runtime reconstructs nothing at boot; it opens a package and serves.

**Depends on:** O09.

**Work**

- [ ] Implement package loading with verification before activation: validate
      checksums and schema, then load.
- [ ] Load topology independently of any realtime input.
- [ ] Serve static entities from `network.sqlite` read-only.
- [ ] Cache static lookups keyed by package version; invalidate on version change
      only.
- [ ] Wire the compiled topology into the existing
      `TRANSIT_ADVISORY_TOPOLOGY_PATH` integration point. Do not build a second
      advisory engine.
- [ ] Report the loaded package in `/health`: agency, version, source sha256,
      compiled_at, schema version, validation status.
- [ ] Reject incompatible schema versions with a clear error, not a crash.
- [ ] Support atomic replacement: load new → verify → swap pointer → keep last
      valid on failure.
- [ ] Assert that no code path parses `stop_times.txt`, `shapes.txt`, or a zip at
      startup or during ingest. Add a test that deletes the source zip and proves
      the API still boots.
- [ ] Measure cold and warm startup.

**Gate**

```bash
make transit-api ARGS="--once --package output/broomecounty/package"   # or the real flag
curl -fsS http://127.0.0.1:8000/health | python3 -m json.tool | grep -E 'package|schema|agency'
```

Pass condition: API boots with the source zip moved aside, and `/health` reports
the package version.

**Artifacts**

```text
scripts/transit/agency_loader.py
tests/transit/test_agency_loader.py
output/broomecounty/verification/O10_startup.log
```

**Traps**

- The compose file mounts `./data:ro` on the API. If the package lives under
  `./data`, that works; if it lives elsewhere, add the mount or the deploy
  silently serves nothing.
- "Keep last valid package on failure" needs the old path still present. Never
  delete the old package before the new one verifies.

---

#### O11 — Broome County scoring configuration

**Goal:** the scoring engine asks different questions for a low-frequency rural
network than for a high-frequency metro, without forking the engine.

**Depends on:** O10.

**Work**

- [ ] Split the existing modules along the agency boundary:
      `domain.py` / `severity.py` / `advisory.py` / `prediction_evidence.py` keep
      the agency-independent mechanics; the *weights, thresholds, and vocabulary*
      move to `config/agencies/broomecounty/scoring.yaml`.
- [ ] Add the Broome-specific signals:
  - [ ] scheduled departure reliability (not vehicle bunching, which needs live data);
  - [ ] consequence-of-missed-trip, scaled by headway;
  - [ ] transfer-margin risk;
  - [ ] route redundancy / alternative availability;
  - [ ] downstream connectivity risk.
- [ ] Implement transfer margin explicitly:
      `M = t_connecting_departure − t_expected_arrival − t_min_transfer`.
      Negative or small `M` is vulnerable; the value must be derived from
      scheduled data and recomputable when a delay is injected.
- [ ] Attach an evidence-confidence value to each classification, and suppress
      operational classifications entirely when observational data is absent —
      emit `scheduled_risk` vocabulary instead of `delay`/`bunching`.
- [ ] Keep MBTA and LA Metro configuration byte-identical in behaviour: run
      `make check-transit-case-packs-lametro` after every scoring change.
- [ ] Never emit the word "predicted" for a schedule-derived risk.

**Gate**

```bash
make test-transit
make check-transit-case-packs-lametro
```

Pass condition: both green, and a scratch run shows identical delay producing
different consequence severity on a 15-minute vs 60-minute headway route.

**Artifacts**

```text
config/agencies/broomecounty/scoring.yaml
output/broomecounty/calibration/scoring_configuration.json
output/broomecounty/calibration/structural_validation.json
output/broomecounty/calibration/simulation_evaluation.json
tests/transit/test_transit_scoring_broomecounty.py
```

**Traps**

- The existing severity vocabulary is metro-tuned. Reusing a `bunching` label for
  a schedule-risk signal will read as a false operational claim to a transit
  professional.
- Do not claim calibration. There is no Broome telemetry; call it a configured
  prior and label it as such.

---

### M6 — Demonstration surface

---

#### O12 — Broome County demonstration case packs

**Goal:** ten deterministic scenarios over real Broome entities, each with a
computable expected outcome and a quiet control.

**Depends on:** O11.

**Work**

- [ ] Pick actual routes, stops, and trips from the compiled package for each
      scenario. No invented identifiers anywhere.
- [ ] Author the ten cases:

      | ID | Scenario | Expected demonstration |
      |---|---|---|
      | BC-001 | Single vehicle/trip delay (15 min) | downstream scheduled impacts |
      | BC-002 | Missed transfer | added passenger wait time |
      | BC-003 | Cancelled trip | coverage and frequency impact |
      | BC-004 | Route segment closure | alternative availability or its absence |
      | BC-005 | Bunching pressure | headway irregularity risk (simulated) |
      | BC-006 | Critical stop unavailable | connectivity impact |
      | BC-007 | Normal scheduled operation | quiet control, zero incidents |
      | BC-008 | Realtime telemetry unavailable | correct `unavailable` handling |
      | BC-009 | Static feed updated | schedule-change detection, no false incident |
      | BC-010 | Source temporarily unavailable | last-known-valid package recovery |

- [ ] For each: inputs, expected advisory (or explicit silence), expected severity,
      and the arithmetic that proves the expectation.
- [ ] Reuse the existing case-pack layout (`case_pack.json`, `labels/`, `archive/`,
      `checksums.sha256`) so `grade_calibration.py` works unmodified.
- [ ] Add `make check-transit-case-packs-broomecounty` mirroring the lametro target.
- [ ] Prove determinism: run the pack twice, byte-identical results.
- [ ] Prove isolation: running scenarios changes nothing in the live namespace.
- [ ] Confirm BC-007 produces zero incidents and BC-008/BC-010 produce no `healthy`
      claim.

**Gate**

```bash
make check-transit-case-packs-broomecounty
make check-transit-case-packs-lametro
```

**Artifacts**

```text
data/case-packs/broomecounty/<scenario>/case_pack.json
data/case-packs/broomecounty/<scenario>/labels/
data/case-packs/broomecounty/<scenario>/checksums.sha256
output/broomecounty/verification/O12_scenarios.log
```

**Traps**

- A quiet control that "passes" because nothing ran is worthless. Assert the
  pipeline actually processed observations and chose silence.
- Do not build a parallel grading harness; the existing one is the regression
  proof for MBTA/LA Metro and Broome alike.

---

#### O13 — Public frontend reconfigured

**Goal:** a stranger opening the site sees Broome County, understands what the
data means, and never sees MBTA or LA Metro.

**Depends on:** O12.

**Work**

- [ ] Confirm the actual frontend dependency set before planning the map. If
      MapLibre is not installed, decide: add it, or serve pre-rendered static
      geometry (GeoJSON in the package) as an SVG layer. Record the choice in §10.
- [ ] Replace the two-value hash router with a real view registry so new views are
      additive. Keep `#status` working — it is the existing contract.
- [ ] Views to deliver, in this order (each one shipped before the next starts):

      1. **Network overview** — route/stop/trip counts, service span, provenance.
      2. **Network map** — actual routes and stops, centred on Broome County,
         real route colours and names from the feed.
      3. **Routes & stops explorer** — search by route short name and stop name;
         route profile with pattern, headway, and service span.
      4. **Service analysis** — published frequencies and schedule by service day.
      5. **Historical data** — version selector, route/stop changes since a date.
      6. **Data sources** — feed URL, sha256, retrieval time, validation status,
         package version, freshness, mode.

- [ ] Remove all prior-agency branding, copy, coordinates, and default map centre.
- [ ] Show data mode and source version in the header on every view.
- [ ] Keep the protected operations console; it stays behind
      `OPS_CONSOLE_ENABLED` and an auth path.
- [ ] Add an explicit disclosure line: independent demonstration, not an official
      county service.
- [ ] Responsive at 390 px and 1440 px. No horizontal overflow.

**Gate:** `REVIEW` — browser pass on every view, plus
`grep -ri 'mbta\|la metro\|lametro\|los angeles\|boston' apps/frontend/src` returns
no user-visible strings.

**Artifacts**

```text
apps/frontend/src/pages/NetworkOverview/
apps/frontend/src/pages/NetworkMap/
apps/frontend/src/pages/RoutesStops/
apps/frontend/src/pages/ServiceAnalysis/
apps/frontend/src/pages/HistoricalData/
apps/frontend/src/pages/DataSources/
output/broomecounty/verification/O13_views/
```

**Traps**

- A map with no data looks like a broken map. Do not ship the map view before the
  geometry endpoint returns Broome features.
- Do not hardcode a map centre from the plan; derive it from the stop bounding box.

---

#### O14 — Operational intelligence demonstration

**Goal:** the flow that actually sells the product, working without realtime.

**Depends on:** O13.

**Work**

- [ ] Build the flow: select route → select scheduled trip → inject a hypothetical
      delay → recompute transfer margins → list affected connections → evaluate
      alternatives → show consequences and recommendations.
- [ ] Every number on screen carries its provenance: package version, service
      date, source schedule.
- [ ] Label every injected quantity as simulated, inline, every time it appears.
- [ ] Show the arithmetic, not just the verdict: the transfer margin before and
      after the injection, and the specific connecting departure.
- [ ] Handle the honest negative case: "no alternative service exists on this
      corridor at this hour" must be a first-class, non-embarrassing result.
- [ ] Add a reset that returns to the unmodified schedule, deterministically.
- [ ] Script it: a written 12-step demo path in `docs/broome-county/`, with the
      exact route and stop used, so the demo is repeatable next month.

**Gate:** `REVIEW` — run the written demo script end to end, on a build from a
clean checkout, without touching the database.

**Artifacts**

```text
apps/frontend/src/pages/ScenarioSimulator/
docs/broome-county/CUSTOMER_DEMONSTRATION.md
output/broomecounty/verification/O14_demo_run.md
```

**Traps**

- Recommending a transfer to a route that stopped running two hours ago is the
  fastest way to lose credibility in the room. Filter alternatives by service
  window, and say so.
- Do not present a simulated consequence using the same visual treatment as an
  observed incident.

---
### M7 — Production

Run these in the listed order. Each one assumes the previous gate passed.

---

#### O17 — Eliminate unnecessary runtime processing

**Goal:** the droplet serves; it does not compute. Prove it with measurements
against the O01 baseline.

**Depends on:** O08b (package exists), O10 (loader exists).

**Work**

- [ ] Profile at the three points the brief names, with real numbers:
      `TRANSIT_INGEST_PROFILE=1` (or `make transit-ingest ARGS="--once --profile"`),
      snapshot creation, and Valkey write volume.
- [ ] Measure startup memory of each container with the package loaded.
- [ ] Measure package cold-load latency and a warm query, and compare to the O01
      baseline table.
- [ ] Confirm static entities are not re-parsed on every ingest cycle. If they
      are, load them once behind a package-version key.
- [ ] Disable realtime scoring paths when no realtime source is configured — for
      Broome this is every path. Make that a config decision, not a guess.
- [ ] Reduce duplicate Valkey representations (same observation stored twice under
      different keys is the usual culprit).
- [ ] Keep raw historical processing off the droplet entirely. If `archive.py`
      would fetch nine historical zips there, stop it.
- [ ] Trim rolling history to what the demo actually uses (the brief's 120 samples
      is a starting point, not a law).
- [ ] Write the before/after table. No optimization ships without a measured delta.

**Gate:** `REVIEW` — `output/broomecounty/verification/O17_perf.json` shows each
change with before/after numbers and states which changes were rejected as
unmeasurable.

**Artifacts**

```text
output/broomecounty/verification/O17_perf.json
output/broomecounty/verification/O17_profiles/
```

**Traps**

- Optimizing a path Broome never takes (realtime ingest) is wasted effort. Confirm
  the call graph before touching it.
- An optimization that changes API output is a regression, not an optimization.

---

#### O18 — Production deployment configuration

**Goal:** one compose overlay that runs Broome County, deployed from artifacts.

**Depends on:** O17.

**Work**

- [ ] **Resolve the bind-mount issue from §3.1.** Either the release ships code in
      an image with no source mounts, or the release ships source to a mounted
      path. Pick one and make the overlay match. Document it in §10.
- [ ] Create `docker-compose.broomecounty.yml` as an overlay on
      `docker-compose.transit.yml`: image tags, `TRANSIT_SYSTEM_NAME: "BC Transit"`,
      agency key, package path, freshness thresholds, ingest interval.
- [ ] Set `TRANSIT_ADVISORY_TOPOLOGY_PATH` (or the new package path) to the
      mounted package directory.
- [ ] Mount the package directory **read-only**.
- [ ] Use a separate Valkey volume/namespace for Broome so no prior-agency state
      leaks in.
- [ ] Disable `notify` for the demonstration, or point it at a discard sink.
- [ ] Keep 6379 and 8000 bound to loopback only.
- [ ] Validate every `mem_limit` against measured usage from O17. Do not carry
      MBTA's limits forward unexamined.
- [ ] Preserve API authentication (`TRANSIT_API_REQUIRE_AUTH` / `TRANSIT_API_TOKENS`).
- [ ] Add the frontend build arg / runtime config for Broome branding.
- [ ] No PostgreSQL, no GPU, no extra droplet. If you think you need one, measure
      first and record why.

**Gate**

```bash
docker compose -f docker-compose.transit.yml -f docker-compose.broomecounty.yml config --quiet
```

**Artifacts**

```text
docker-compose.broomecounty.yml
docs/broome-county/DEPLOYMENT_RUNBOOK.md
```

**Traps**

- Two overlays mounting `./data` differently is how the API serves stale MBTA
  JSON while looking healthy.
- A read-write package mount lets the runtime mutate a signed artifact.

---

#### O19 — Local integration verification

**Goal:** the exact production compose runs locally and every flow works.

**Depends on:** O18.

**Work**

- [ ] Bring the stack up locally with the real overlay and the real package.
- [ ] Verify the API: `/health`, `/api/status/network`, route lookup, stop lookup,
      geometry, historical versions.
- [ ] Verify the frontend renders every O13 view with no console errors and no
      blank panels.
- [ ] Verify scheduled service calculations against a hand-checked trip.
- [ ] Verify historical comparison against an archive you validated in O05.
- [ ] Run all ten BC case packs against the running stack.
- [ ] Verify package replacement: swap to a rebuilt package, confirm the version
      in `/health` changes and the old one is retained.
- [ ] Simulate a source outage: block the county URL, confirm the app keeps
      serving the last valid package and reports the source as unavailable.
- [ ] Simulate malformed feed: truncated zip, missing `stops.txt`, garbage CSV.
      Confirm rejection, not corruption.
- [ ] Restart each container; restart the whole stack; confirm recovery.
- [ ] Confirm operation with the workstation's network disconnected from external
      sources.
- [ ] Run the existing regression targets unchanged.

**Gate**

```bash
make check-all
make check-transit-case-packs-lametro
make check-transit-case-packs-broomecounty
make transit-smoke ARGS="--base-url http://127.0.0.1:8000"
```

**Artifacts**

```text
output/broomecounty/verification/test_results.json
output/broomecounty/verification/api_parity.json
output/broomecounty/verification/scenario_results.json
output/broomecounty/verification/performance_report.json
output/broomecounty/verification/deployment_readiness.json
```

**Traps**

- `make check-all` includes a frontend production build. A build that passes in
  dev and fails in the overlay is the classic last-day failure.
- Local success on 32 GB of RAM says nothing about a 2 GB droplet. Cap the local
  containers to the droplet's limits before declaring readiness.

---

#### O20 — Build the production release locally

**Goal:** every artifact the droplet needs, checksummed, tied to one commit.

**Depends on:** O19 and the TB public-use decision.

**Work**

- [ ] Commit and push the tested source. Record the commit.
- [ ] Recompile the package from that commit. Verify it.
- [ ] Build backend and frontend images, tagged with the short commit.
- [ ] Confirm the droplet's CPU architecture matches the build (`uname -m`) before
      exporting images.
- [ ] Export or push the images per the O18 decision.
- [ ] Generate `release-manifest.json` and `checksums.sha256`.
- [ ] Confirm the release contains no secrets, no `.env`, no telemetry dumps, no
      raw GTFS corpus.
- [ ] Write `deployment-notes.md`: what changed, what to run, how to roll back.

**Gate**

```bash
sha256sum -c checksums.sha256
```

**Artifacts**

```text
release-broomecounty/release-manifest.json
release-broomecounty/agency-package.tar.gz
release-broomecounty/backend-image.tar.gz      (if exporting)
release-broomecounty/frontend-image.tar.gz     (if exporting)
release-broomecounty/checksums.sha256
release-broomecounty/deployment-notes.md
```

**Traps**

- Building on the droplet makes the droplet a build machine and a serving machine
  at once. On a small instance that is how you get an OOM mid-cutover.
- An image tag that is not the tested commit is not a release. Tag with the SHA.

---

#### O21 — Transfer artifacts and synchronize the droplet

**Goal:** the droplet has exactly the tested artifacts, and nothing else changed.

**Depends on:** O20.

**Work**

- [ ] `rsync` the release directory to a versioned path on the droplet.
- [ ] Verify checksums **on the droplet**, not locally.
- [ ] Load or pull the images; confirm the loaded tag equals the release commit.
- [ ] Install the package into a versioned directory and leave the previous one in
      place.
- [ ] Check out the tested commit with `git checkout --detach <sha>`.
- [ ] Do not overwrite uncommitted server configuration or local data. Inspect
      `git status --short` first and record what is dirty.
- [ ] Preserve the previous release directory for rollback.
- [ ] Record permissions on the package directory (read-only, owned by the service
      user).

**Gate:** `REVIEW` — droplet `git rev-parse HEAD` equals the release manifest
commit, and `sha256sum -c` passes on the droplet.

**Artifacts**

```text
output/broomecounty/verification/O21_transfer.log
```

**Traps**

- A `git pull` that fast-forwards over local server config edits is data loss.
  Detach at a SHA instead.
- rsync with `--delete` against the wrong path deletes the previous release. Do
  not use `--delete` for the release directory.

---

#### O22 — Production cutover

**Goal:** production serves Broome County, cleanly, with nothing stale running.

**Depends on:** O21.

**Work**

- [ ] Record the previous deployment state (containers, images, versions) so it is
      recoverable.
- [ ] Stop the previous agency's archive, ingest, api, and frontend.
- [ ] Confirm no legacy systemd units are running or enabled — check
      `ops/systemd/user/` units for mbta and lametro and disable them explicitly.
- [ ] Preserve the previous Valkey volume (do not delete).
- [ ] Activate the Broome package and the isolated Valkey namespace/volume.
- [ ] Bring the stack up with `--no-build`.
- [ ] Verify container health, then Caddy routing, then the public HTTPS endpoint.
- [ ] Confirm no MBTA/LA Metro data appears anywhere in the served responses.

**Gate**

```bash
curl -fsS http://127.0.0.1:8000/health
curl -fsS https://sepdynamics.co/api/status/network
docker ps
docker stats --no-stream
```

Pass condition: health reports `broomecounty`; the public endpoint returns Broome
routes; every expected container is up and no previous-agency container remains.

**Artifacts**

```text
output/broomecounty/verification/O22_cutover.log
docs/broome-county/DEPLOYMENT_RUNBOOK.md   (updated with what actually happened)
```

**Traps**

- A leftover systemd `mbta-ingest` unit writing into the same Valkey is the most
  likely source of "ghost" data. Check before declaring victory.
- Caddy caching an old upstream is a five-minute panic for a zero-minute problem.
  Reload it deliberately.

---

#### O23 — Verify production performance and recovery

**Goal:** production meets stated limits, and you know how it fails.

**Depends on:** O22.

**Work**

- [ ] Set the acceptance targets **from the O01 measurement**, not from the plan's
      placeholder table. Record the targets before measuring.
- [ ] Monitor memory and CPU across a full service day, including a peak.
- [ ] Test concurrent dashboard use (at least 5 simultaneous clients).
- [ ] Exercise each scenario against production.
- [ ] Confirm memory is bounded over 24 h — no slow leak.
- [ ] Confirm rolling history expires as configured.
- [ ] Test source outage in production: block the URL, confirm serving continues.
- [ ] Test container restart and full host reboot recovery.
- [ ] Test package rollback to the previous version.
- [ ] Test full rollback to the previous agency release (this is the ultimate
      escape hatch — rehearse it once).
- [ ] Write the recovery runbook from what you actually did, not from theory.

**Gate:** `REVIEW` — `PRODUCTION_VERIFICATION.md` shows measured values against
targets, with the rollback rehearsed at least once.

**Artifacts**

```text
docs/broome-county/PRODUCTION_VERIFICATION.md
docs/broome-county/PERFORMANCE_SUMMARY.md
docs/broome-county/RECOVERY_RUNBOOK.md
output/broomecounty/verification/O23_measurements.json
```

**Traps**

- The plan's targets (75 % memory, 50 % CPU, 200 ms p95) are guesses. If the
  droplet cannot hit them, say so with numbers rather than quietly widening them.
- A rollback you have never executed is not a rollback.

---

#### O15 — Current feed monitoring on the droplet

**Goal:** the droplet notices a new published schedule without doing expensive work.

**Depends on:** O22, O10.

**Work**

- [ ] Add conditional HTTP to the archive fetch: `If-None-Match` / `If-Modified-Since`
      when the source provides `ETag` / `Last-Modified`.
- [ ] Compare content checksum, not just headers — a 200 with identical bytes is
      unchanged.
- [ ] Do not rewrite `current/` when content is unchanged; do not invalidate caches
      or repackage.
- [ ] Track check history: timestamp, outcome, status code, checksum observed.
- [ ] Preserve last-known-valid on failure. A source outage must not clear
      anything.
- [ ] Compare the latest published feed sha256 against the active package's
      `source_feed_sha256` and expose the result.
- [ ] Implement the monitoring state machine exactly:
      `CURRENT | UPDATE_AVAILABLE | UPDATE_PENDING_COMPILATION |
       SOURCE_UNAVAILABLE | SOURCE_INVALID | PACKAGE_EXPIRED`.
- [ ] Never auto-activate a new feed version. It stays
      `UPDATE_PENDING_COMPILATION` until a human deploys a new package.
- [ ] Surface the state in `/health`, `/api/status/*`, and the Data Sources view.

**Gate:** `REVIEW` — a log showing each state transition, driven by a real or
simulated feed change, with the app serving throughout.

**Artifacts**

```text
scripts/transit/feed_monitor.py
output/broomecounty/verification/O15_states.log
```

**Traps**

- Treating "HTTP 200" as "new version" causes a recompile signal on every poll.
  Hash the body.
- A monitor that writes into `current/` during a partial download corrupts the
  last-known-valid feed. Download to a temp path, verify, then swap.

---

#### O24 — Automate the package update lifecycle

**Goal:** a new county schedule is one command path, no image rebuild.

**Depends on:** O15.

**Work**

- [ ] Implement the four commands:
      ```bash
      make broome-update     # pull latest published feed, diff against active package
      make broome-compile    # recompile package from the new source
      make broome-verify     # validate package, run regression + case packs
      make broome-deploy     # rsync, verify on droplet, atomic activation
      ```
- [ ] Make activation atomic on the droplet: verify → move into place → swap the
      symlink or pointer → reload. Keep the prior package.
- [ ] Separate code releases from data-package releases in the docs and in the
      tagging scheme.
- [ ] Document schema compatibility: which package schema versions a given app
      version accepts.
- [ ] Rehearse the whole path once with a synthetic feed change.
- [ ] Confirm a failed verification leaves the previous package active.

**Gate**

```bash
make broome-verify
make broome-deploy
curl -fsS http://127.0.0.1:8000/health | grep package
```

**Artifacts**

```text
Makefile (broome-update / broome-compile / broome-verify / broome-deploy)
docs/broome-county/DEPLOYMENT_RUNBOOK.md
output/broomecounty/verification/O24_lifecycle.log
```

**Traps**

- A `broome-deploy` that rsyncs over the active package before verifying gives you
  a window where production is broken. Verify in a staging path first.
- If updating data requires rebuilding the frontend, the separation has failed.

---
### M8 — Customer readiness

---

#### O25 — Establish the complete Broome County demonstration

**Goal:** the demo works, from a clean state, on production, without you narrating
around a broken screen.

**Depends on:** every prior objective except TA.

**Required capabilities**

| Capability | Required |
|---|:---:|
| Actual Broome County network visualisation | Yes |
| Current official schedule integration | Yes |
| Route and stop profiles | Yes |
| Historical schedule analysis | Yes |
| Transfer dependency analysis | Yes |
| Network connectivity analysis | Yes |
| Disruption simulation | Yes |
| Alternative service recommendations | Yes |
| Explainable evidence | Yes |
| Feed monitoring / version state | Yes |
| Live vehicle tracking | If TA succeeds |
| Observed operational prediction | Only after empirical validation — not in scope |

**Work**

- [ ] Reset to a clean state: fresh Valkey namespace, known package version.
- [ ] Walk the demo script in `CUSTOMER_DEMONSTRATION.md` on production, timed.
- [ ] Verify every screen states its mode and source version.
- [ ] Verify the honest negative path on stage: a corridor with no alternative.
- [ ] Verify the feed-update story: show `UPDATE_AVAILABLE` on the droplet and the
      `make broome-update` path that resolves it.
- [ ] Verify the realtime story: explain Connexionz existence, what a supported
      feed would add, and what is explicitly not available today.
- [ ] Write the one-page leave-behind for the county with what they can see,
      what data is used, and what would be required to go live.
- [ ] Rehearse the recovery: if a container dies mid-demo, what you do in 20 s.

**Gate:** `REVIEW` — two consecutive full dry runs, on production, from clean
state, with no manual database intervention.

**Artifacts**

```text
docs/broome-county/CUSTOMER_DEMONSTRATION.md
docs/broome-county/ARCHITECTURE.md
docs/broome-county/DATA_INVENTORY.md
docs/broome-county/DATA_QUALITY_REPORT.md
docs/broome-county/HISTORICAL_ANALYSIS.md
output/broomecounty/verification/O25_dry_runs.md
```

**Traps**

- A demo that depends on your laptop being on is not a demo of the deployed
  system. Run it from the public URL.
- Never demo an unlabeled simulated incident to someone who might tweet a
  screenshot.

---

## 6. Parallel tracks

These run from day one and never block engineering. They are on the ledger because
their answers change what is possible, not because they gate code.

### TA — Authorized realtime connectivity

Broome County publishes a Connexionz-based tracker at
`broomecounty.connexionz.net`. Its existence proves realtime data exists. It does
**not** prove a developer feed is available, licensed, or in a usable format.

- [ ] Identify whether Connexionz offers GTFS-RT, SIRI, or a proprietary API for
      this customer.
- [ ] Establish who to ask: county transit staff, not Connexionz support.
- [ ] Ask specifically for: format, endpoint, auth method, polling limits,
      retention/reuse permission, vehicle and trip identifier semantics.
- [ ] Determine timestamp units and timezone convention from a sample response.
- [ ] Record what a supported integration would add to the demonstration, in
      customer language.
- [ ] If authorized, capture representative observations and normalize them.
- [ ] If refused or unanswered, record it and confirm the scheduled + simulation
      demo stands alone.

**Gate:** `REVIEW` — `REALTIME_INTEGRATION.md` states one of: available with terms,
unavailable with evidence, or pending with the outstanding question named.

**Hard rule:** realtime absence must never block or delay O12–O14. If TA is still
open at M6, the demo ships without it and says so on screen.

### TB — County outreach and data permissions

- [~] Read the county's GTFS page terms in full and record them verbatim
      — Codex 2026-12-03. The governance note has the link and a summary.
- [~] Send the usage notification the page requests. Keep the sent copy
      — Codex 2026-12-03. The sender confirmed sending it. The workspace has the
      prepared text, and the exact sent copy remains to be filed.
- [ ] Ask (in the same message) about: published schedule update cadence,
      whether historical archives are intentionally available, and any restriction
      on displaying derived analysis publicly.
- [ ] Record whether derived artifacts may be redistributed — this decides whether
      the package can live on the droplet and whether screenshots are publishable.
- [ ] Record response or non-response with dates.

**Gate:** `REVIEW` — `docs/broome-county/DATA_GOVERNANCE_NOTE.md` with the terms,
the sent request, and the reply (or the absence of one, dated).

**Hard rule:** if redistribution is not permitted, stop before O20 and re-plan.
Serving derived county data publicly without permission is the one failure mode
that cannot be undone by a rollback.

---

## 7. Decision log

Newest first. One entry per real fork in the road: what was decided, why, and what
would reverse it.

| Date | Decision | Rationale | Reversal condition |
|---|---|---|---|
| 2026-12-03 | Keep nearby transfer links as explicitly inferred candidates and leave untimed edge durations unavailable. | A USGS area overlay flagged candidate links across water, and the published schedule leaves timing gaps. | Acquire pedestrian routing or measured travel times and verify the replacement assumptions. |
| 2026-12-03 | Normalize historical stop_times only as an explicit compiler option. | The current feed streams unchanged. One archive groups a trip across multiple blocks. Sorting the input preserves the existing compiler and its strict default. | Publisher republishes that historical feed with ordered rows. |
| 2026-12-03 | Use the GTFS service-day origin of local noon minus 12 elapsed hours for epoch conversions. Apply calendar exceptions to weekly service. | Local-midnight arithmetic drifts on daylight-saving transitions and weekly-only calendars miss added and removed service dates. | Follow a future GTFS specification change if it revises service-day semantics. |
| 2026-12-03 | Use Mobility Database ZIPs that match Transitland archive hashes. Store originals under service start date and SHA-256. | Nine county URLs returned HTTP 403 and the Transitland download API returned HTTP 401. Two or more distinct ZIPs can share a service start date or publisher version. | Recover additional verified ZIPs when an archive becomes accessible or the county provides copies. |
| 2026-12-03 | Restore the two MBTA regression packs referenced by current tests | the prior commit removed the fixture tree while tests and the Make target still require the two-pack contract; restoring only `daytime_red_line_delay_spike` and `overnight_advisory_controls` makes the gate reproducible | replace them with a deliberately versioned MBTA fixture package and update the tests together |
| 2026-12-03 | Plan revision 2: package schema (O08a) before baselines/topology output shapes | schema is the contract; late definition forces rewrites of O05/O06/O07 outputs | schema proves too rigid for topology output → widen member spec in v1 before any package ships |
| 2026-12-03 | Realtime (TA) and outreach (TB) are parallel, day-one tracks | both are gated on third parties; discovering them in Phase VII is a schedule risk | county answers immediately with a usable feed → fold realtime into M5 as a first-class capability |
| 2026-12-03 | Frontend views (O13/O14) treated as new construction, not re-skinning | current app is a two-value hash router with two pages | a view framework is adopted that makes the build trivial → collapse M6 into a smaller milestone |
| 2026-12-03 | Compose runs mounted backend source; production overlay selects LA Metro | direct compose inspection and live host probe; image-only backend release is not yet meaningful | remove backend source mounts and verify an image-only boot |
| _pending_ | Map layer: MapLibre vs static GeoJSON/SVG (O13) | depends on measured bundle and droplet budget | — |

---

## 8. Open questions

Things that need an answer before the objective that depends on them. Resolve or
record a default.

| # | Question | Blocks | Default if unanswered |
|---|---|---|---|
| Q1 | Does the droplet run image code or mounted source? | O18, O20, O21 | O01 confirmed mounted backend source. O18 must verify the new Broome overlay serves package and image code. |
| Q2 | Are any of the nine historical archives actually reachable today? | O03, O05 | All nine returned HTTP 403 on 2026-12-03. Proceed with the ten locally verified versions and disclose the earlier coverage gap. |
| Q3 | Does BCT publish `calendar_dates.txt`, `frequencies.txt`, `feed_info.txt`? | O04 | All ten local ZIPs include the tables. The frequency tables contain zero periods. |
| Q4 | Are `direction_id` values meaningful in the BCT feed? | O06 | fall back to headsign-derived direction, documented |
| Q5 | Is realtime data licensed? | TA, O09 live mode | ship scheduled + simulation only |
| Q6 | Is redistribution of derived data permitted? | O20, O25 | Notice sent. Keep analysis and demo local while the county's public-use decision is pending. |
| Q7 | What is the droplet's actual memory ceiling after the O01 measurement? | O18, O23 | cap the stack at measured minus 20 % |
| Q8 | Does the demo need the ops console at all? | O13 | keep it behind the flag, off by default |

---

## 9. Milestone checklist

The fast view. Objective IDs are the authority; this is for a glance.

- [x] **M0** Baseline documented, conflicts resolved, bind-mount question settled, branch created
- [x] **M1** `broomecounty` adapter works, static feed on disk, no realtime dependency
- [x] **M2** Corpus acquired and checksummed, GTFS reader handles the real feed, validator run
- [x] **M3** Topology compiled, historical versions compared, scheduled and structural baselines built
- [~] **M4** — Codex 2026-12-03. O08a verified with a fixture. O08b is next.
- [ ] **M5** Modes explicit everywhere, loader serves from package only, Broome scoring configured
- [ ] **M6** Ten case packs green, six frontend views live, demo flow scripted
- [ ] **M7** Optimized, overlay in place, verified locally, released, transferred, serving, monitored, updatable
- [ ] **M8** Two clean dry runs on production
- [ ] **TA** Realtime position recorded with evidence
- [~] **TB** — Codex 2026-12-03. Usage notice sent. File the exact sent copy and county reply

---

## 10. Definition of done

The migration is done when all of the following are true and demonstrable:

1. `sepdynamics.co` serves only Broome County data, with mode and package version
   visible on every view.
2. The running system needs no raw GTFS at runtime — moving the source zip aside
   changes nothing.
3. `make transit-agency-compile AGENCY=broomecounty` produces a package whose
   checksums a stranger can verify, and compiling twice produces identical bytes.
4. The ten case packs pass, including the quiet control and the unavailable-data
   cases, and none of them report healthy service when there is no data.
5. Missing realtime telemetry is shown as unavailable, never as on-time.
6. Production runs within the O01-measured envelope: no OOM, no unbounded memory,
   no restart loop, measured across a full service day.
7. A new published schedule is incorporated with `make broome-update` →
   `make broome-compile` → `make broome-verify` → `make broome-deploy`, with no
   application rebuild and with the previous package retained.
8. Rolling back to the previous release has been executed at least once.
9. `make check-all`, `make check-transit-case-packs-lametro`, and
   `make check-transit-case-packs-broomecounty` are green on the released commit.
10. The demo script has been run twice on production from a clean state.

**And the meta-condition:** adding a fourth agency is now a matter of acquiring its
feed, compiling its package, configuring its scoring, and validating its case
packs — not rewriting the application. If a new agency still requires forking the
runtime, the migration achieved the demonstration and missed the point.
