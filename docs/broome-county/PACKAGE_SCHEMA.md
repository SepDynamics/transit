# Transit Sentinel agency package schema v1

An agency package is a directory of regular files. Paths below are relative to
its root. Symlinks, unrecognized files, duplicate manifest paths, and raw source
archives are invalid. Empty directories carry no meaning.

| Path | Required | Content |
| --- | --- | --- |
| `manifest.json` | Yes | JSON object with the fields below |
| `checksums.sha256` | Yes | One line per payload member, sorted by path, in sha256sum format |
| `network.sqlite` | Yes | SQLite database. Tables `routes(route_id)`, `stops(stop_id)`, and `trips(trip_id)` hold one row per source entity. Identifiers are unique nonempty text. Additional columns and tables may support indexed runtime queries. |
| `topology.json.gz` | Yes | JSON from the advisory topology serializer with routes, stops, patterns, trips, ride edges, and transfer edges |
| `geometry/routes.geojson.gz` | Yes | GeoJSON FeatureCollection of route geometry |
| `geometry/stops.geojson.gz` | Yes | GeoJSON FeatureCollection of stop geometry |
| `baselines/structural.json` | Yes | JSON object with structural network metrics |
| `baselines/scheduled.json` | Yes | JSON object with a `routes` object keyed by route ID |
| `baselines/transfers.json` | Yes | JSON object with a `connections` array of scheduled transfer margins or summaries |
| `historical/versions.json` | Paired | JSON object with a `versions` array. Each row is identified by its `source_feed_sha256`. |
| `historical/changes.json` | Paired | JSON object with precomputed historical comparisons |
| `validation/summary.json` | Yes | JSON object with source validation findings and dispositions |

The manifest contains these fields.

- `agency` is a lowercase agency key made of letters, digits, underscores, and
  hyphens, beginning with a letter or digit.
- `package_schema_version` is the integer `1`.
- `source_feed_sha256` is the lowercase 64-digit hex SHA-256 of the source ZIP.
  `source_service_start` and `source_service_end` are inclusive ISO calendar
  dates with start at or before end.
- `compiler_git_commit` is the complete lowercase Git object ID of a commit
  reachable through the verifier's local repository object database. Pass
  `--repo` to use a separate source checkout when verifying outside it.
- `compiled_at` is an ISO 8601 UTC timestamp ending in `Z`. When available,
  `source_url` is the original source URL and `source_retrieved_at` is its
  retrieval timestamp in the same format.
- `counts` has nonnegative integer `routes`, `stops`, `trips`, and `patterns`.
  The first three count actual database rows. Route and stop IDs must match
  topology, whose trips may be a subset of the database trips. Patterns count
  actual topology pattern rows.
- `capabilities` contains the six booleans below, calculated from the payload.
- `members` lists all payload files with `path`, lowercase hex `sha256`, and
  nonnegative integer `bytes`. Gzip entries also carry `uncompressed_bytes`.
  The manifest and checksum index are metadata and do not list themselves.

| Capability | True when |
| --- | --- |
| `scheduled_service` | Scheduled baseline has at least one route entry |
| `topology` | Compiled topology contains a trip pattern |
| `transfer_analysis` | Topology contains transfer edges and the scheduled transfer baseline contains connections |
| `historical_comparison` | Both historical files exist and the timeline has at least two distinct verified source identities |
| `simulation` | Scheduled baseline data and compiled topology are available for scenario inputs |
| `observed_realtime` | Always false in this static-data schema. Live observations require a separate authorized integration. |

Capabilities describe the package's data. Serving modes and runtime availability
are runtime decisions. Historical comparisons describe schedule revisions.
Scheduled and simulated values carry no observed reliability inference.

Reproducibility is defined over the sorted payload entries (path, SHA-256, size).
The manifest's build timestamp and compiler commit are provenance fields outside
that digest. Producers must use deterministic SQLite insertion order and gzip
headers with a zero modification time and empty source filename.

Compatible readers accept v1 and ignore additive fields in JSON objects. Adding
or removing a required member, changing a field's type or meaning, or changing
the database contract requires a new integer schema version. A reader must
reject unsupported versions before consuming their payloads. An older v1 package
remains usable by readers that continue to support v1.

Run `make check-transit-agency-package AGENCY=broomecounty` to verify the default
package directory, or set `PACKAGE_DIR` to verify a separate build or fixture.
