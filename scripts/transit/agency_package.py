"""Manifest generation and verification for compiled transit agency packages."""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import re
import sqlite3
import subprocess
import zlib
from contextlib import closing
from datetime import date, datetime
from pathlib import Path

from scripts.transit.advisory import TransitTopology

SCHEMA_VERSION = 1
REQUIRED_MEMBERS = frozenset({
    "network.sqlite", "topology.json.gz",
    "geometry/routes.geojson.gz", "geometry/stops.geojson.gz",
    "baselines/structural.json", "baselines/scheduled.json", "baselines/transfers.json",
    "validation/summary.json",
})
HISTORICAL_MEMBERS = frozenset({"historical/versions.json", "historical/changes.json"})
METADATA_FILES = {"manifest.json", "checksums.sha256"}
SHA256 = re.compile(r"[a-f0-9]{64}")
AGENCY_KEY = re.compile(r"[a-z0-9][a-z0-9_-]*")
COMMIT_ID = re.compile(r"[a-f0-9]{40}(?:[a-f0-9]{24})?")
UTC_TIMESTAMP = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d+)?Z")


class PackageError(ValueError):
    """A package disagrees with its declared schema or contents."""


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise PackageError(message)


def _matches(pattern: re.Pattern, value: object) -> bool:
    return isinstance(value, str) and pattern.fullmatch(value) is not None


def _read_object(path: Path, raw: bytes | None = None) -> dict:
    value = json.loads(raw if raw is not None else path.read_text(encoding="utf-8"))
    _require(isinstance(value, dict), f"{path}: expected a JSON object")
    return value


def _payload_paths(root: Path) -> set[str]:
    _require(root.is_dir(), f"package directory does not exist: {root}")
    paths = set()
    for path in root.rglob("*"):
        name = path.relative_to(root).as_posix()
        _require(not path.is_symlink(), f"symlink in package: {name}")
        if path.is_dir():
            continue
        _require(path.is_file(), f"unsupported file in package: {name}")
        paths.add(name)
    paths -= METADATA_FILES
    missing = REQUIRED_MEMBERS - paths
    _require(not missing, f"missing required members: {', '.join(sorted(missing))}")
    unexpected = paths - REQUIRED_MEMBERS - HISTORICAL_MEMBERS
    _require(not unexpected, f"unexpected package files: {', '.join(sorted(unexpected))}")
    _require(not paths & HISTORICAL_MEMBERS or HISTORICAL_MEMBERS <= paths, "incomplete historical members")
    return paths


def _checksum(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def _topology_ids(rows: object, key: str) -> set[str]:
    _require(isinstance(rows, list), f"missing topology array for {key}")
    identities = set()
    for row in rows:
        identity = row.get(key) if isinstance(row, dict) else None
        _require(isinstance(identity, str) and bool(identity), f"invalid topology {key}")
        _require(identity not in identities, f"duplicate topology {key}: {identity}")
        identities.add(identity)
    return identities


def _database_ids(path: Path) -> dict[str, set[str]]:
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro&immutable=1", uri=True)) as db:
        _require(db.execute("PRAGMA quick_check").fetchall() == [("ok",)], "network.sqlite failed quick_check")
        result = {}
        for table, column in (("routes", "route_id"), ("stops", "stop_id"), ("trips", "trip_id")):
            values = [value for (value,) in db.execute(f"SELECT {column} FROM {table}")]
            _require(all(isinstance(value, str) and value for value in values), f"invalid SQLite {column}")
            result[table] = set(values)
            _require(len(result[table]) == len(values), f"duplicate SQLite {column}")
    return result


def _inspect(root: Path, paths: set[str], declared: dict[str, dict] | None = None) -> dict:
    members = []
    payload = {}
    for name in sorted(paths):
        path = root / name
        member = {"path": name, "sha256": _checksum(path), "bytes": path.stat().st_size}
        if declared is not None:
            for key, actual in member.items():
                value = declared[name].get(key)
                _require(type(value) is type(actual) and value == actual, f"{name}: {key} mismatch")
        try:
            if name.endswith(".gz"):
                data = gzip.decompress(path.read_bytes())
                member["uncompressed_bytes"] = len(data)
                if declared is not None:
                    size = declared[name].get("uncompressed_bytes")
                    _require(type(size) is int and size == len(data), f"{name}: uncompressed_bytes mismatch")
                payload[name] = _read_object(path, data)
            elif name.endswith(".json"):
                payload[name] = _read_object(path)
        except (EOFError, OSError, ValueError, zlib.error) as exc:
            raise PackageError(f"{name}: {exc}") from exc
        members.append(member)

    topology = payload["topology.json.gz"]
    database_ids = _database_ids(root / "network.sqlite")
    for table, column in (("routes", "route_id"), ("stops", "stop_id"), ("trips", "trip_id")):
        identities = _topology_ids(topology.get(table), column)
        valid = identities <= database_ids[table] if table == "trips" else identities == database_ids[table]
        _require(valid, f"topology and database {table} disagree")
    patterns = _topology_ids(topology.get("patterns"), "pattern_id")
    network = TransitTopology.from_dict(topology)
    _require(all(path.route_id in database_ids["routes"] for path in network.trip_paths.values()),
             "topology trip references an unknown route")
    for name in sorted(paths):
        if name.endswith(".geojson.gz"):
            geometry = payload[name]
            _require(geometry.get("type") == "FeatureCollection" and isinstance(geometry.get("features"), list),
                     f"{name}: expected a GeoJSON FeatureCollection")
    scheduled = payload["baselines/scheduled.json"].get("routes")
    connections = payload["baselines/transfers.json"].get("connections")
    _require(isinstance(scheduled, dict) and scheduled.keys() <= database_ids["routes"],
             "scheduled baseline must contain a routes object keyed by known route IDs")
    _require(isinstance(connections, list), "transfer baseline must contain a connections array")
    versions = payload.get("historical/versions.json", {"versions": []}).get("versions")
    _require(isinstance(versions, list), "historical versions must contain a versions array")
    version_ids = _topology_ids(versions, "source_feed_sha256")
    _require(all(_matches(SHA256, value) for value in version_ids), "invalid historical source checksum")
    return {
        "counts": {**{name: len(ids) for name, ids in database_ids.items()}, "patterns": len(patterns)},
        "capabilities": {
            "scheduled_service": bool(scheduled),
            "historical_comparison": len(version_ids) >= 2,
            "topology": bool(patterns),
            "transfer_analysis": bool(network.transfer_edges and connections),
            "simulation": bool(scheduled and patterns),
            "observed_realtime": False,
        },
        "members": members,
    }


def _checksum_index(members: list[dict]) -> str:
    return "".join(f"{member['sha256']}  {member['path']}\n" for member in members)


def _verify_provenance(manifest: dict, repo: Path) -> None:
    version = manifest.get("package_schema_version")
    _require(type(version) is int and version == SCHEMA_VERSION, f"unsupported package schema version: {version!r}")
    _require(_matches(AGENCY_KEY, manifest.get("agency")), "invalid agency key")
    _require(_matches(SHA256, manifest.get("source_feed_sha256")), "invalid source_feed_sha256")
    dates = []
    for key in ("source_service_start", "source_service_end"):
        value = manifest.get(key)
        _require(_matches(re.compile(r"\d{4}-\d{2}-\d{2}"), value), f"invalid {key}")
        dates.append(date.fromisoformat(value))
    _require(dates[0] <= dates[1], "source service dates are reversed")
    for key in ("compiled_at", "source_retrieved_at"):
        if key == "compiled_at" or key in manifest:
            value = manifest.get(key)
            _require(_matches(UTC_TIMESTAMP, value), f"invalid {key}")
            datetime.fromisoformat(value)
    if "source_url" in manifest:
        _require(isinstance(manifest["source_url"], str) and bool(manifest["source_url"]), "invalid source_url")
    commit = manifest.get("compiler_git_commit")
    _require(_matches(COMMIT_ID, commit), "invalid compiler_git_commit")
    result = subprocess.run(
        ["git", "-C", str(repo), "cat-file", "-t", commit], capture_output=True, text=True, check=False,
    )
    _require(result.returncode == 0 and result.stdout.strip() == "commit",
             f"compiler_git_commit is not a commit in {repo}: {commit}")


def write_package_manifest(root: Path, provenance: dict, *, repo: Path = Path(".")) -> dict:
    """Inspect compiled members and generate the manifest and checksum index in a staging directory."""
    manifest = {**provenance, "package_schema_version": SCHEMA_VERSION}
    _verify_provenance(manifest, repo)
    manifest.update(_inspect(root, _payload_paths(root)))
    (root / "checksums.sha256").write_text(_checksum_index(manifest["members"]), encoding="utf-8")
    (root / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return manifest


def validate_package(root: Path, *, agency: str | None = None, repo: Path = Path(".")) -> dict:
    """Verify a directory before handing its members to a runtime."""
    try:
        paths = _payload_paths(root)
        manifest = _read_object(root / "manifest.json")
        _verify_provenance(manifest, repo)
        _require(agency is None or manifest["agency"] == agency, f"package agency does not match {agency}")
        rows = manifest.get("members")
        _require(isinstance(rows, list), "manifest members must be an array")
        identities = _topology_ids(rows, "path")
        _require(identities == paths, "manifest member paths disagree with package files")
        actual = _inspect(root, paths, {row["path"]: row for row in rows})
        for section in ("counts", "capabilities"):
            values = manifest.get(section)
            _require(isinstance(values, dict), f"invalid manifest {section}")
            for key, expected in actual[section].items():
                value = values.get(key)
                _require(type(value) is type(expected) and value == expected, f"{section}.{key} mismatch")
        _require((root / "checksums.sha256").read_bytes() == _checksum_index(actual["members"]).encode(),
                 "checksums.sha256 disagrees with package members")
        return manifest
    except PackageError:
        raise
    except (OSError, EOFError, sqlite3.Error, ValueError, TypeError, KeyError) as exc:
        raise PackageError(str(exc)) from exc


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("package_dir", type=Path)
    parser.add_argument("--agency", required=True)
    parser.add_argument("--repo", type=Path, default=Path("."))
    args = parser.parse_args()
    try:
        manifest = validate_package(args.package_dir, agency=args.agency, repo=args.repo)
    except PackageError as exc:
        parser.exit(1, f"Invalid agency package: {exc}\n")
    print(f"Validated {manifest['agency']} schema v{manifest['package_schema_version']} "
          f"with {len(manifest['members'])} members at {args.package_dir}")


if __name__ == "__main__":
    main()
