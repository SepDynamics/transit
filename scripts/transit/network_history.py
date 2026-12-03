"""Compile and compare a checksummed corpus of archived GTFS versions."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from datetime import date, timedelta
from difflib import SequenceMatcher
from functools import cache
from itertools import combinations
from pathlib import Path

from scripts.transit.advisory import TransitTopology, save_transit_topology
from scripts.transit.compile_topology import TopologyCompileError, compile_gtfs_topology, _stop_distance_meters
from scripts.transit.feeds import load_gtfs_catalog
from scripts.transit.network_analysis import write_json
from scripts.transit.transit_types import GTFSStaticCatalog, GTFSStop

SHAPE_DELTA_METERS = 50
STOP_MATCH_METERS = 30
STOP_RELOCATION_METERS = 5
PERIODS = ((6, "early"), (10, "morning"), (15, "midday"), (19, "evening_peak"), (48, "late"))


@dataclass
class Version:
    metadata: dict
    catalog: GTFSStaticCatalog
    topology: TransitTopology


def _day_range(start: date, end: date):
    for offset in range((end - start).days + 1):
        yield start + timedelta(days=offset)


def _normalize(name: str) -> str:
    return " ".join(re.findall(r"\w+", name.casefold()))


def _service_period(seconds: int) -> str:
    return next(label for limit, label in PERIODS if seconds < limit * 3600)


def _departure_tables(catalog: GTFSStaticCatalog) -> dict:
    result = defaultdict(lambda: defaultdict(Counter))
    for trip_id, trip in catalog.trips.items():
        window = catalog.trip_schedule_window_seconds(trip_id)
        if window is None:
            continue
        periods = catalog.frequencies_by_trip.get(trip_id, ())
        seconds = (second for period in periods for second in period.departures()) if periods else [window[0]]
        for second in seconds:
            result[trip.route_id][trip.service_id][(trip.direction_id, second)] += 1
    return result


def scheduled_statistics(version: Version) -> tuple[dict, dict]:
    metadata, catalog = version.metadata, version.catalog
    start, end = (date.fromisoformat(metadata[key]) for key in ("service_start", "service_end"))
    departure_tables = _departure_tables(catalog)
    trip_service_counts = Counter(trip.service_id for trip in catalog.trips.values())
    day_counts = {}
    day_signatures = {}
    route_schedules = defaultdict(dict)

    @cache
    def profiles(active: frozenset[str]):
        result = {}
        signatures = {}
        for route_id in sorted(catalog.routes):
            departures = Counter()
            for service_id in active:
                departures.update(departure_tables.get(route_id, {}).get(service_id, {}))
            ordered = sorted(departures.items(), key=lambda item: (str(item[0][0]), item[0][1]))
            signatures[route_id] = tuple((direction, second, count) for (direction, second), count in ordered)
            periods = Counter()
            for (_, second), count in ordered:
                periods[_service_period(second)] += count
            times = [second for _, second in departures]
            result[route_id] = {
                "departures_by_period": dict(periods),
                "first_departure_seconds": min(times, default=None),
                "last_departure_seconds": max(times, default=None),
            }
        return result, signatures

    for day in _day_range(start, end):
        key = day.isoformat()
        services = catalog.active_service_ids(day)
        profile, signature = profiles(services)
        day_counts[key] = sum(trip_service_counts[service_id] for service_id in services)
        day_signatures[key] = signature
        for route, row in profile.items():
            route_schedules[route][key] = row

    points = [(s.stop_lon, s.stop_lat) for s in catalog.stops.values()
              if s.stop_lon is not None and s.stop_lat is not None]
    if points:
        lon, lat = zip(*points)
        bbox = [min(lon), min(lat), max(lon), max(lat)]
    else:
        bbox = None
    stop_grid = Counter(f"{x:.2f},{y:.2f}" for x, y in points)
    return {
        "scheduled_trip_templates_by_service_date": day_counts,
        "routes": dict(route_schedules),
        "bbox": bbox,
        "stops_by_rounded_lon_lat": dict(stop_grid),
        "service_period_end_hours": dict((label, hour) for hour, label in PERIODS),
    }, day_signatures


def _match(left: dict, right: dict, strategies: list) -> list[tuple[str, str, str]]:
    unmatched_left, unmatched_right = set(left), set(right)
    matches = []
    for method, score in strategies:
        scores = {
            (a, b): value
            for a in sorted(unmatched_left)
            for b in sorted(unmatched_right)
            if (value := score(a, b)) > 0
        }
        left_choices = defaultdict(list)
        right_choices = defaultdict(list)
        for (a, b), value in scores.items():
            left_choices[a].append((value, b))
            right_choices[b].append((value, a))
        for a in sorted(left_choices):
            left_ranked = sorted(left_choices[a], reverse=True)
            value, b = left_ranked[0]
            if len(left_ranked) > 1 and left_ranked[1][0] == value:
                continue
            right_ranked = sorted(right_choices[b], reverse=True)
            if right_ranked[0] == (value, a) and (len(right_ranked) == 1 or right_ranked[1][0] < value):
                matches.append((a, b, method))
                unmatched_left.remove(a)
                unmatched_right.remove(b)
    return matches


def match_stops(left: Version, right: Version) -> list[tuple[str, str, str]]:
    a, b = left.catalog.stops, right.catalog.stops

    def proximity(first: str, second: str) -> float:
        one, two = a[first], b[second]
        distance = _stop_distance_meters(one, two)
        if distance is None or distance > STOP_MATCH_METERS or not one.stop_name or not two.stop_name:
            return 0
        names = SequenceMatcher(None, _normalize(one.stop_name), _normalize(two.stop_name)).ratio()
        return names * (1 - distance / 100) if names >= 0.70 else 0

    def station(first: str, second: str) -> float:
        parent = a[first].parent_station
        if not parent or parent != b[second].parent_station:
            return 0
        return 1 + proximity(first, second)

    return _match(a, b, [("stop_id", lambda x, y: x == y), ("parent_station", station),
                         ("coordinate_and_name", proximity)])


def _route_patterns(topology: TransitTopology, remap: dict) -> dict[str, set[tuple]]:
    patterns = defaultdict(set)
    for trip in topology.trip_paths.values():
        stops = tuple(remap.get(stop.stop_id, stop.stop_id) for stop in trip.stops)
        patterns[trip.route_id].add((trip.direction_id, stops))
    return patterns


def match_routes(left: Version, right: Version, stop_mapping: dict) -> list[tuple[str, str, str]]:
    a, b = left.catalog.routes, right.catalog.routes
    first_patterns = _route_patterns(left.topology, stop_mapping)
    second_patterns = _route_patterns(right.topology, {})

    def named(first: str, second: str) -> int:
        one, two = a[first], b[second]
        short = _normalize(one.route_short_name)
        long = _normalize(one.route_long_name)
        return int(bool(short) and short == _normalize(two.route_short_name)) + int(
            bool(long) and long == _normalize(two.route_long_name))

    def sequence(first: str, second: str) -> float:
        candidates = [
            SequenceMatcher(None, x, y, autojunk=False).ratio()
            for _, x in first_patterns[first] for _, y in second_patterns[second]
            if len(x) >= 2 and len(y) >= 2
        ]
        similarity = max(candidates, default=0)
        return similarity if similarity >= 0.8 else 0

    return _match(a, b, [("route_id", lambda x, y: x == y), ("route_name", named),
                         ("stop_sequence_similarity", sequence)])


def _geometry(version: Version) -> dict:
    def shape_points(shape_id: str) -> tuple:
        return tuple((p.shape_pt_lat, p.shape_pt_lon) for p in version.catalog.shapes[shape_id])

    points_by_route = defaultdict(set)
    for trip in version.catalog.trips.values():
        if trip.shape_id in version.catalog.shapes:
            points_by_route[trip.route_id].add(shape_points(trip.shape_id))
    return {route: sorted(points) for route, points in points_by_route.items()}


def _length(shapes: list) -> float:
    return sum(_stop_distance_meters(GTFSStop("", "", *a), GTFSStop("", "", *b))
               for points in shapes for a, b in zip(points, points[1:]))


def _change_geometry(first: list, second: list) -> dict:
    removed = set(first) - set(second)
    added = set(second) - set(first)
    first_points = Counter(point for shape in removed for point in shape)
    second_points = Counter(point for shape in added for point in shape)
    delta = round(_length(list(added)) - _length(list(removed)), 2)
    return {
        "changed_shapes_removed": len(removed),
        "changed_shapes_added": len(added),
        "shape_points_removed": (first_points - second_points).total(),
        "shape_points_added": (second_points - first_points).total(),
        "shape_length_delta_meters": delta,
        "exceeds_length_threshold": abs(delta) >= SHAPE_DELTA_METERS,
    }


def _connectivity(topology: TransitTopology) -> dict:
    stops = sorted(topology.stops)
    index = {stop: offset for offset, stop in enumerate(stops)}
    links = [0] * len(stops)
    for edge in (*topology.ride_edges, *topology.transfer_edges):
        links[index[edge.from_stop_id]] |= 1 << index[edge.to_stop_id]
    # Bitset transitive closure over directed ride edges and candidate transfers.
    for middle, reachable in enumerate(links):
        mask = 1 << middle
        for start, current in enumerate(links):
            if current & mask:
                links[start] = current | reachable
    return {
        "directed_reachable_distinct_stop_pairs": sum(
            (bits & ~(1 << start)).bit_count() for start, bits in enumerate(links)
        ),
        "transfer_opportunities": len(topology.transfer_edges),
        "transfer_provenance": dict(Counter(edge.source for edge in topology.transfer_edges)),
    }


def _compare(left: Version, right: Version, signatures: dict, geometry: dict) -> tuple[dict, dict, dict]:
    first, second = (item.metadata["source_feed_sha256"] for item in (left, right))
    stops = match_stops(left, right)
    stop_mapping = {a: b for a, b, _ in stops}
    routes = match_routes(left, right, stop_mapping)
    route_mapping = {a: b for a, b, _ in routes}
    dates = sorted(signatures[first].keys() & signatures[second].keys())
    first_patterns = _route_patterns(left.topology, stop_mapping)
    second_patterns = _route_patterns(right.topology, {})
    route_deltas, stop_deltas, service_deltas = [], [], []
    for a, b, method in routes:
        before, after = left.catalog.routes[a], right.catalog.routes[b]
        shapes = _change_geometry(geometry[first].get(a, []), geometry[second].get(b, []))
        changed_dates = [day for day in dates if signatures[first][day][a] != signatures[second][day][b]]
        categories = []
        if first_patterns[a] != second_patterns[b] or shapes["changed_shapes_removed"] or shapes["changed_shapes_added"]:
            categories.append("structural")
        if changed_dates:
            categories.append("service")
            service_deltas.append({"before": a, "after": b, "changed_service_dates": changed_dates,
                                   "classification": "service"})
        renamed = (before.route_short_name, before.route_long_name) != (after.route_short_name, after.route_long_name)
        if asdict(before) != asdict(after):
            categories.append("metadata-only")
        if categories:
            route_deltas.append({
                "before": a, "after": b, "match": method, "renamed": renamed, "geometry": shapes,
                "classification": categories[0], "change_types": categories,
            })
    for a, b, method in stops:
        one, two = left.catalog.stops[a], right.catalog.stops[b]
        distance = _stop_distance_meters(one, two)
        relocated = distance is not None and distance >= STOP_RELOCATION_METERS
        structural = relocated or one.parent_station != two.parent_station or one.location_type != two.location_type
        if asdict(one) != asdict(two):
            stop_deltas.append({
                "before": a, "after": b, "match": method, "renamed": one.stop_name != two.stop_name,
                "relocated": relocated, "distance_meters": round(distance, 2) if distance is not None else None,
                "classification": "structural" if structural else "metadata-only",
            })
    for before, after, mapping, output in (
        (left.catalog.routes, right.catalog.routes, route_mapping, route_deltas),
        (left.catalog.stops, right.catalog.stops, stop_mapping, stop_deltas),
    ):
        for key in sorted(before.keys() - mapping.keys()):
            output.append({"before": key, "after": None, "classification": "structural"})
        for key in sorted(after.keys() - set(mapping.values())):
            output.append({"before": None, "after": key, "classification": "structural"})
    pair = {"before": first, "after": second}
    return (
        {**pair, "matches": routes, "changes": route_deltas},
        {**pair, "matches": stops, "changes": stop_deltas},
        {**pair, "service_dates_compared": len(dates), "changes": service_deltas},
    )


def build_history(manifest_path: Path, topology_dir: Path, output: Path) -> dict:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    records = sorted(manifest["versions"], key=lambda row: (row["service_window"]["start_date"], row["sha256"]))
    versions = []
    checksums = set()
    for record in records:
        checksum = record["sha256"]
        if checksum in checksums:
            continue
        checksums.add(checksum)
        source = Path(record["archive_path"])
        with source.open("rb") as handle:
            if hashlib.file_digest(handle, "sha256").hexdigest() != checksum:
                raise ValueError(f"source checksum mismatch: {source}")
        agency = manifest["agency_key"]
        try:
            compiled = compile_gtfs_topology(source, feed_label=agency)
        except TopologyCompileError as exc:
            if "multiple groups" not in str(exc) and "non-increasing stop_sequence" not in str(exc):
                raise
            print(f"Normalizing {source}: {exc}")
            compiled = compile_gtfs_topology(source, feed_label=agency, normalize_stop_times=True)
        catalog = load_gtfs_catalog(source)
        start, end = (record["service_window"][key] for key in ("start_date", "end_date"))
        relative = Path(start) / checksum / "topology.json.gz"
        save_transit_topology(compiled.topology, topology_dir / relative, metadata=compiled.metadata)
        metadata = {
            "version_id": checksum, "source_feed_sha256": checksum, "service_start": start, "service_end": end,
            "publisher_feed_versions": record["publisher_feed_versions"], "topology_path": relative.as_posix(),
            "route_count": len(catalog.routes), "stop_count": len(catalog.stops), "trip_count": len(catalog.trips),
        }
        versions.append(Version(metadata, catalog, compiled.topology))

    stats, signatures, geometry, connectivity = {}, {}, {}, {}
    for version in versions:
        key = version.metadata["version_id"]
        stats[key], signatures[key] = scheduled_statistics(version)
        geometry[key] = _geometry(version)
        connectivity[key] = _connectivity(version.topology)
    route_changes, stop_changes, service_changes, connectivity_changes = [], [], [], []
    for left, right in combinations(versions, 2):
        routes, stops, services = _compare(left, right, signatures, geometry)
        route_changes.append(routes)
        stop_changes.append(stops)
        service_changes.append(services)
        first, second = routes["before"], routes["after"]
        a, b = connectivity[first], connectivity[second]
        connectivity_changes.append({
            "before": first, "after": second, "classification": "structural",
            "reachable_pairs_delta": b["directed_reachable_distinct_stop_pairs"] -
            a["directed_reachable_distinct_stop_pairs"],
            "transfer_opportunities_delta": b["transfer_opportunities"] - a["transfer_opportunities"],
        })
    timeline = {
        "mode": "historical",
        "coverage_start": versions[0].metadata["service_start"] if versions else None,
        "coverage_note": "Coverage begins with the earliest verified archive; overlapping versions are distinct by SHA-256.",
        "versions": [version.metadata for version in versions],
    }
    artifacts = {
        "version_timeline.json": timeline,
        "route_changes.json": {"shape_length_threshold_meters": SHAPE_DELTA_METERS, "comparisons": route_changes},
        "stop_changes.json": {"relocation_threshold_meters": STOP_RELOCATION_METERS, "comparisons": stop_changes},
        "service_changes.json": {"mode": "historical", "comparisons": service_changes},
        "connectivity_changes.json": {
            "method": "directed topology reachability including unverified nearby transfer candidates",
            "versions": connectivity, "comparisons": connectivity_changes,
        },
        "historical_statistics.json": {"mode": "historical", "versions": stats},
    }
    for name, data in artifacts.items():
        write_json(output / name, data)
    return timeline


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("topology_dir", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    timeline = build_history(args.manifest, args.topology_dir, args.output)
    print(f"Compared {len(timeline['versions'])} historical schedules beginning {timeline['coverage_start']}")


if __name__ == "__main__":
    main()
