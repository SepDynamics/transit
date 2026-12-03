"""Validate the local Broome County static GTFS corpus and record review findings."""

from __future__ import annotations

import argparse
import csv
from datetime import date
import hashlib
from io import BytesIO, TextIOWrapper
import json
import math
from pathlib import Path
from zipfile import ZipFile

from scripts.transit.feeds import load_gtfs_catalog
from scripts.transit.transit_types import GTFSStaticCatalog, parse_gtfs_date


ROOT = Path("output/broomecounty")
CURRENT = Path("data/feeds/broomecounty/current/BCT_GTFS.zip")
TRANSITLAND_SHA1 = "cecfa281006cc49beb1bc3f41bec4e3f2e344d00"
TRANSITLAND_VERSION = f"https://www.transit.land/data/feeds/f-broome~county~ny~us/versions/{TRANSITLAND_SHA1}"
# Regional sanity envelope includes neighboring communities across the county and state lines.
REGIONAL_BOUNDS = {"south": 41.9, "north": 42.5, "west": -76.4, "east": -75.2}

CANONICAL_DISPOSITIONS = {
    "missing_recommended_field": "Keep publisher values. Missing headsigns use the route label.",
    "service_window_outside_feed_period": (
        "Keep the declared feed window for version provenance and use actual calendar tables for service queries."
    ),
    "transfer_walking_speed_too_fast": (
        "Retain the raw rule. Review this transfer in topology before treating its minimum as a walking estimate."
    ),
    "trip_headsign_matches_intermediate_stop": (
        "Keep the published headsign. It can describe an intermediate destination on a loop or through route."
    ),
}


def _services_with_active_dates(catalog: GTFSStaticCatalog) -> set[str]:
    candidates = set(catalog.calendar_exceptions)
    for service in catalog.calendar.values():
        start, end = parse_gtfs_date(service.start_date), parse_gtfs_date(service.end_date)
        if start and end:
            candidates.update(date.fromordinal(day) for day in range(start.toordinal(), end.toordinal() + 1))
    return {service for day in candidates for service in catalog.active_service_ids(day)}


def validate_broome_feed(path: Path) -> dict:
    payload = path.read_bytes()
    catalog = load_gtfs_catalog(payload, feed_label="broomecounty")
    findings = []

    def finding(code: str, entity: dict, *, severity="error", disposition="Review before using this version."):
        findings.append({"code": code, "severity": severity, "disposition": disposition, **entity})

    active_services = _services_with_active_dates(catalog)
    for trip in catalog.trips.values():
        if trip.route_id not in catalog.routes:
            finding("trip_route_missing", {"trip_id": trip.trip_id, "route_id": trip.route_id})
        if trip.service_id not in active_services:
            finding("trip_without_active_service", {"trip_id": trip.trip_id, "service_id": trip.service_id})
        if trip.shape_id and trip.shape_id not in catalog.shapes:
            finding("trip_shape_missing", {"trip_id": trip.trip_id, "shape_id": trip.shape_id})
        elif not trip.shape_id:
            finding(
                "trip_shapeless",
                {"trip_id": trip.trip_id},
                severity="info",
                disposition="Use stop coordinates when displaying this trip.",
            )

    previous_by_trip = {}
    with (
        ZipFile(BytesIO(payload)) as archive,
        archive.open("stop_times.txt") as member,
        TextIOWrapper(member, encoding="utf-8-sig", newline="") as handle,
    ):
        for line, row in enumerate(csv.DictReader(handle), start=2):
            trip_id = (row.get("trip_id") or "").strip()
            stop_id = (row.get("stop_id") or "").strip()
            entity = {"line": line, "trip_id": trip_id, "stop_id": stop_id}
            if trip_id not in catalog.trips:
                finding("stop_time_trip_missing", entity)
            if stop_id not in catalog.stops:
                finding("stop_time_stop_missing", entity)
            try:
                sequence = int(row.get("stop_sequence") or "")
            except ValueError:
                finding("stop_sequence_invalid", entity)
                continue
            previous = previous_by_trip.get(trip_id)
            if previous is not None and sequence < previous:
                finding(
                    "stop_time_input_order",
                    {**entity, "stop_sequence": sequence},
                    severity="info",
                    disposition="The reader sorts rows by sequence within each trip.",
                )
            previous_by_trip[trip_id] = sequence

    for trip_id, stop_times in catalog.stop_times_by_trip.items():
        for earlier, later in zip(stop_times, stop_times[1:]):
            if earlier.stop_sequence >= later.stop_sequence:
                finding(
                    "stop_sequence_not_strictly_increasing",
                    {"trip_id": trip_id, "stop_id": later.stop_id, "stop_sequence": later.stop_sequence},
                )
    for stop in catalog.stops.values():
        lat, lon = stop.stop_lat, stop.stop_lon
        lat = lat if lat is not None and math.isfinite(lat) else None
        lon = lon if lon is not None and math.isfinite(lon) else None
        coordinates = {"stop_id": stop.stop_id, "latitude": lat, "longitude": lon}
        if lat is None or lon is None or not (-90 <= lat <= 90 and -180 <= lon <= 180):
            finding("stop_coordinates_invalid", coordinates)
        elif not (
            REGIONAL_BOUNDS["south"] <= lat <= REGIONAL_BOUNDS["north"]
            and REGIONAL_BOUNDS["west"] <= lon <= REGIONAL_BOUNDS["east"]
        ):
            finding("stop_outside_region", coordinates)
    with ZipFile(BytesIO(payload)) as archive:
        if "transfers.txt" in archive.namelist():
            with archive.open("transfers.txt") as member, TextIOWrapper(member, encoding="utf-8-sig") as handle:
                for line, row in enumerate(csv.DictReader(handle), start=2):
                    for key in ("from_stop_id", "to_stop_id"):
                        stop_id = (row.get(key) or "").strip()
                        if stop_id not in catalog.stops:
                            finding("transfer_stop_missing", {"line": line, "column": key, "stop_id": stop_id})

    return {
        "path": str(path),
        "sha256": hashlib.sha256(payload).hexdigest(),
        "sha1": hashlib.sha1(payload).hexdigest(),
        "counts": {
            "agencies": len(catalog.agencies),
            "routes": len(catalog.routes),
            "stops": len(catalog.stops),
            "trips": len(catalog.trips),
            "stop_times": sum(map(len, catalog.stop_times_by_trip.values())),
            "transfers": len(catalog.transfers),
            "shapes": len(catalog.shapes),
            "calendar_services": len(catalog.calendar),
            "calendar_exceptions": sum(map(len, catalog.calendar_exceptions.values())),
            "frequency_periods": sum(map(len, catalog.frequencies_by_trip.values())),
        },
        "findings": findings,
    }


def _write_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, default=ROOT / "archive_manifest.json")
    parser.add_argument("--current", type=Path, default=CURRENT)
    parser.add_argument("--output", type=Path, default=ROOT / "validation")
    args = parser.parse_args()
    manifest = json.loads(args.manifest.read_text(encoding="utf-8"))
    canonical_path = args.output / "current_validation.json"
    canonical = json.loads(canonical_path.read_text(encoding="utf-8"))
    system_errors = json.loads((args.output / "current_system_errors.json").read_text(encoding="utf-8"))

    current = validate_broome_feed(args.current)
    archived = [validate_broome_feed(Path(version["archive_path"])) for version in manifest["versions"]]
    manifest_matches = all(
        report["sha256"] == version["sha256"] for report, version in zip(archived, manifest["versions"])
    )
    historical = [report for report in archived if report["sha256"] != current["sha256"]]
    expected_counts = {"routes": 23, "stops": 797}
    matched_version = next((report for report in archived if report["sha1"] == TRANSITLAND_SHA1), None)
    counts_match = matched_version is not None and all(
        matched_version["counts"][entity] == count for entity, count in expected_counts.items()
    )
    canonical_findings = []
    for notice in canonical["notices"]:
        code = notice["code"]
        canonical_findings.append(
            {
                "source": "mobilitydata",
                "sha256": current["sha256"],
                "code": code,
                "severity": notice["severity"].lower(),
                "count": notice["totalNotices"],
                "samples": notice.get("sampleNotices", []),
                "disposition": CANONICAL_DISPOSITIONS.get(code, "Review the raw validator notice."),
            }
        )
    for notice in system_errors["notices"]:
        canonical_findings.append(
            {
                "source": "mobilitydata_system",
                "code": notice["code"],
                "severity": "error",
                "disposition": "Resolve the validator failure and rerun.",
            }
        )
    findings = canonical_findings + [
        {"source": "local", "sha256": report["sha256"], **finding}
        for report in [current, *historical]
        for finding in report["findings"]
    ]
    acceptance = {
        "corpus_matches_manifest": manifest_matches,
        "current_feed_in_manifest": len(historical) < len(archived),
        "transitland_version_entity_counts_match": counts_match,
        "canonical_validation_ran": bool(canonical["summary"].get("validatorVersion")),
        "canonical_notices_classified": all(
            notice["code"] in CANONICAL_DISPOSITIONS for notice in canonical["notices"]
        ),
        "no_validation_errors": all(finding["severity"] != "error" for finding in findings),
    }
    _write_json(args.output / "historical_validation.json", {"versions": historical})
    _write_json(
        args.output / "entity_counts.json",
        {
            "versions": [{key: report[key] for key in ("path", "sha256", "sha1", "counts")} for report in archived],
            "transitland_cross_check": {
                "url": TRANSITLAND_VERSION,
                "sha1": TRANSITLAND_SHA1,
                "expected": expected_counts,
                "match": counts_match,
            },
        },
    )
    _write_json(
        args.output / "data_quality_report.json",
        {
            "acceptance": acceptance,
            "current_feed_sha256": current["sha256"],
            "regional_bounds": REGIONAL_BOUNDS,
            "current_local_checks": current,
            "canonical_report": str(canonical_path),
            "canonical_validator_version": canonical["summary"]["validatorVersion"],
            "findings": findings,
        },
    )
    return 0 if all(acceptance.values()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
