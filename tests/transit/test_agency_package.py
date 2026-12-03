import gzip
import hashlib
import json
import sqlite3
import subprocess
from contextlib import closing
from pathlib import Path

import pytest

from scripts.transit.agency_package import PackageError, validate_package, write_package_manifest
from scripts.transit.compile_topology import compile_and_save_gtfs_topology


def build_fixture(package: Path, work: Path) -> Path:
    feed = work / "static"
    feed.mkdir(parents=True)
    tables = {
        "routes.txt": "route_id,route_short_name,route_type\n5,5,3\n8,8,3\n",
        "stops.txt": "stop_id,stop_name,stop_lat,stop_lon\nA,Downtown,42.10,-75.91\nB,West,42.11,-75.92\n",
        "trips.txt": "route_id,service_id,trip_id,direction_id\n5,WK,t5,0\n8,WK,t8,1\n",
        "stop_times.txt": (
            "trip_id,stop_id,stop_sequence,arrival_time,departure_time\n"
            "t5,A,1,08:00:00,08:00:00\nt5,B,2,08:10:00,08:10:00\n"
            "t8,B,1,08:15:00,08:15:00\nt8,A,2,08:25:00,08:25:00\n"
        ),
    }
    for name, data in tables.items():
        (feed / name).write_text(data, encoding="utf-8")
    compile_and_save_gtfs_topology(feed, package / "topology.json.gz", feed_label="broomecounty")
    with closing(sqlite3.connect(package / "network.sqlite")) as db, db:
        db.executescript(
            "CREATE TABLE routes(route_id TEXT PRIMARY KEY); INSERT INTO routes VALUES ('5'), ('8');"
            "CREATE TABLE stops(stop_id TEXT PRIMARY KEY); INSERT INTO stops VALUES ('A'), ('B');"
            "CREATE TABLE trips(trip_id TEXT PRIMARY KEY); INSERT INTO trips VALUES ('t5'), ('t8');"
        )
    for name, data in {
        "geometry/routes.geojson.gz": {"type": "FeatureCollection", "features": []},
        "geometry/stops.geojson.gz": {"type": "FeatureCollection", "features": []},
        "baselines/structural.json": {"mode": "scheduled"},
        "baselines/scheduled.json": {"routes": {"5": {"weekday_trips": 1}, "8": {"weekday_trips": 1}}},
        "baselines/transfers.json": {"connections": [{"stop_id": "B", "margin_seconds": 300}]},
        "historical/versions.json": {"versions": [{"source_feed_sha256": sha * 64} for sha in ("1", "2")]},
        "historical/changes.json": {"comparisons": []},
        "validation/summary.json": {"findings": []},
    }.items():
        path = package / name
        path.parent.mkdir(parents=True, exist_ok=True)
        blob = json.dumps(data).encode()
        path.write_bytes(gzip.compress(blob, mtime=0) if path.suffix == ".gz" else blob)

    write_package_manifest(package, {
        "agency": "broomecounty",
        "source_feed_sha256": "2" * 64,
        "source_service_start": "2026-08-21",
        "source_service_end": "2026-12-31",
        "compiled_at": "2026-12-03T00:00:00Z",
        "compiler_git_commit": subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip(),
    })
    return package


@pytest.fixture
def fixture_package(tmp_path: Path) -> Path:
    return build_fixture(tmp_path / "package", tmp_path)


def _change_manifest(package: Path, change) -> None:
    path = package / "manifest.json"
    manifest = json.loads(path.read_text(encoding="utf-8"))
    change(manifest)
    path.write_text(json.dumps(manifest), encoding="utf-8")


def test_valid_package(fixture_package: Path) -> None:
    manifest = validate_package(fixture_package, agency="broomecounty")
    assert manifest["counts"] == {"routes": 2, "stops": 2, "trips": 2, "patterns": 2}
    assert manifest["capabilities"] == {
        "scheduled_service": True, "historical_comparison": True, "topology": True,
        "transfer_analysis": True, "simulation": True, "observed_realtime": False,
    }


def test_package_rejects_tampered_member(fixture_package: Path) -> None:
    (fixture_package / "baselines/scheduled.json").write_text("{}")
    with pytest.raises(PackageError, match="sha256 mismatch"):
        validate_package(fixture_package)


def test_package_rejects_missing_member(fixture_package: Path) -> None:
    (fixture_package / "network.sqlite").unlink()
    with pytest.raises(PackageError, match="missing required members: network.sqlite"):
        validate_package(fixture_package)


@pytest.mark.parametrize(("change", "error"), [
    (lambda m: m["counts"].update(routes=5), r"counts\.routes mismatch"),
    (lambda m: m.update(package_schema_version=99), "unsupported package schema version"),
    (lambda m: m.update(compiler_git_commit="0" * 40), "compiler_git_commit is not a commit"),
    (lambda m: m["capabilities"].update(observed_realtime=True), r"capabilities\.observed_realtime mismatch"),
    (lambda m: m["members"][0].update(path="../elsewhere"), "manifest member paths disagree"),
])
def test_package_rejects_wrong_manifest(fixture_package: Path, change, error: str) -> None:
    _change_manifest(fixture_package, change)
    with pytest.raises(PackageError, match=error):
        validate_package(fixture_package)


def test_package_rejects_truncated_gzip_even_with_matching_digest(fixture_package: Path) -> None:
    path = fixture_package / "topology.json.gz"
    data = path.read_bytes()[:-6]
    path.write_bytes(data)

    def update_member(manifest: dict) -> None:
        member = next(row for row in manifest["members"] if row["path"] == path.name)
        member.update(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())

    _change_manifest(fixture_package, update_member)
    with pytest.raises(PackageError, match=r"topology\.json\.gz: Compressed file ended"):
        validate_package(fixture_package)
