"""Build structural and scheduled baselines without generating observations."""

from __future__ import annotations

import argparse
import hashlib
from bisect import bisect_left, bisect_right
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

from scripts.transit.advisory import TransitTopology, load_transit_topology
from scripts.transit.feeds import load_gtfs_catalog
from scripts.transit.network_analysis import network_opportunities, write_json
from scripts.transit.network_history import _day_range, _service_period
from scripts.transit.transit_types import GTFSStaticCatalog, parse_gtfs_date

DAY_TYPES = ("weekday", "saturday", "sunday", "holiday")
MAX_TRANSFER_MARGIN_SECONDS = 3600


def _day_types(catalog: GTFSStaticCatalog, start: date, end: date) -> dict:
    profiles = defaultdict(Counter)
    for day in _day_range(start, end):
        if day in catalog.calendar_exceptions:
            kind = "holiday"
        else:
            kind = {5: "saturday", 6: "sunday"}.get(day.weekday(), "weekday")
        profiles[kind][catalog.active_service_ids(day)] += 1
    return profiles


def _distribution(values: Counter) -> dict:
    count = values.total()
    return {
        "sample_size": count,
        "seconds": dict(sorted(values.items())),
        "minimum": min(values, default=None),
        "maximum": max(values, default=None),
    }


def _segment(rows) -> dict:
    return {(a.stop_id, a.stop_sequence, b.stop_id, b.stop_sequence): b.arrival_seconds() - a.departure_seconds()
            for a, b in zip(rows, rows[1:])
            if a.departure_seconds() is not None and b.arrival_seconds() is not None
            and b.arrival_seconds() >= a.departure_seconds()}


def _trip_events(catalog: GTFSStaticCatalog) -> dict:
    result = defaultdict(list)
    for trip_id, trip in sorted(catalog.trips.items()):
        window = catalog.trip_schedule_window_seconds(trip_id)
        if window is None:
            continue
        rows = catalog.stop_times_by_trip[trip_id]
        stop_events = [(row.stop_id, row.arrival_seconds(), row.departure_seconds()) for row in rows]
        dwell = [depart - arrival for _, arrival, depart in stop_events
                 if arrival is not None and depart is not None and depart > arrival]
        frequencies = catalog.frequencies_by_trip.get(trip_id, ())
        starts = [(start, frequency.exact_times) for frequency in frequencies for start in frequency.departures()]
        if not frequencies:
            starts = [(window[0], True)]
        segments = _segment(rows)
        for start, exact in starts:
            result[trip.service_id].append({
                "route": trip.route_id, "direction": trip.direction_id, "start": start,
                "offset": start - window[0], "exact": exact, "duration": window[1] - window[0],
                "events": stop_events, "dwell": dwell, "segments": segments,
            })
    return result


def _transfer_margins(events: list[dict], shared: dict[str, int], dates: int, transfers: defaultdict) -> None:
    arrivals, departures = defaultdict(list), defaultdict(list)
    for trip in events:
        if not trip["exact"]:
            continue
        for stop, arrival, departure in trip["events"]:
            if stop in shared:
                if arrival is not None:
                    arrivals[stop].append((arrival + trip["offset"], trip["route"]))
                if departure is not None:
                    departures[stop].append((departure + trip["offset"], trip["route"]))
    for stop, samples in arrivals.items():
        departures[stop].sort()
        times = [value for value, _ in departures[stop]]
        minimum = shared[stop]
        for arrival, route in samples:
            first = bisect_left(times, arrival + minimum)
            last = bisect_right(times, arrival + minimum + MAX_TRANSFER_MARGIN_SECONDS)
            for departure, other in departures[stop][first:last]:
                if route != other:
                    transfers[(stop, route, other, _service_period(arrival))][departure - arrival - minimum] += dates


def build_scheduled_baselines(
    catalog: GTFSStaticCatalog, topology: TransitTopology, source_sha256: str, output: Path,
) -> dict:
    start = min(parse_gtfs_date(info.start_date) for info in catalog.feed_info if parse_gtfs_date(info.start_date))
    end = max(parse_gtfs_date(info.end_date) for info in catalog.feed_info if parse_gtfs_date(info.end_date))
    profiles = _day_types(catalog, start, end)
    trips_by_service = _trip_events(catalog)
    nodes, alternatives = network_opportunities(topology)
    shared = {node["stop_id"]: 0 for node in nodes}
    for edge in topology.transfer_edges:
        if edge.from_stop_id == edge.to_stop_id and edge.from_stop_id in shared:
            shared[edge.from_stop_id] = edge.minimum_transfer_seconds
    shared = {edge.from_stop_id: shared[edge.from_stop_id] for edge in topology.transfer_edges
              if edge.from_stop_id == edge.to_stop_id and edge.from_stop_id in shared}
    routes = {route_id: {kind: [] for kind in DAY_TYPES} for route_id in sorted(catalog.routes)}
    connections = []
    sample_sizes = Counter()
    day_counts = {}
    for kind in DAY_TYPES:
        day_counts[kind] = profiles[kind].total()
        samples = defaultdict(lambda: defaultdict(Counter))
        transfers = defaultdict(Counter)
        for active, dates in profiles[kind].items():
            events = [trip for service in sorted(active) for trip in trips_by_service[service]]
            groups = defaultdict(list)
            for trip in events:
                groups[(trip["route"], trip["direction"], _service_period(trip["start"]))].append(trip)
            for group, group_trips in groups.items():
                sample = samples[group]
                times = sorted(trip["start"] for trip in group_trips)
                sample["departures"].update({key: val * dates for key, val in Counter(times).items()})
                headways = Counter(b - a for a, b in zip(times, times[1:]) if b > a)
                sample["headways"].update({seconds: count * dates for seconds, count in headways.items()})
                for trip in group_trips:
                    sample["durations"][trip["duration"]] += dates
                    for duration in trip["dwell"]:
                        sample["dwell"][duration] += dates
                    for segment, duration in trip["segments"].items():
                        sample[("segment", *segment)][duration] += dates
            _transfer_margins(events, shared, dates, transfers)
        active_routes = defaultdict(set)
        for route, _, period in samples:
            active_routes[period].add(route)
        for (route, direction, period), values in sorted(samples.items(), key=lambda item: str(item[0])):
            other_routes = {row["route_id"] for row in alternatives[route]["alternatives"]}
            segments = [
                {"from_stop_id": a, "from_sequence": first, "to_stop_id": b, "to_sequence": last,
                 **_distribution(distribution)}
                for key, distribution in values.items()
                if isinstance(key, tuple)
                for _, a, first, b, last in [key]
            ]
            departures = values["departures"]
            headways = _distribution(values["headways"])
            trip_count = departures.total()
            routes[route][kind].append({
                "direction_id": direction, "period": period,
                "scheduled_departures": trip_count,
                "departures_per_service_date": round(trip_count / day_counts[kind], 4),
                "first_departure_seconds": min(departures), "last_departure_seconds": max(departures),
                "headway_seconds": headways,
                "trip_duration_seconds": _distribution(values["durations"]),
                "positive_dwell_seconds": _distribution(values["dwell"]),
                "segments": segments,
                "low_redundancy_candidate": not bool(other_routes & active_routes[period]),
            })
            sample_sizes.update({
                "departures": trip_count, "headway": headways["sample_size"],
                "trip_duration": values["durations"].total(), "dwell": values["dwell"].total(),
                "segment_travel_time": sum(segment["sample_size"] for segment in segments),
            })
        for (stop, route, other, period), margins in sorted(transfers.items()):
            connections.append({"day_type": kind, "period": period, "stop_id": stop, "from_route": route,
                                "to_route": other, "minimum_transfer_seconds": shared[stop], **_distribution(margins)})
            sample_sizes["transfer_margin"] += margins.total()

    provenance = {"source_feed_sha256": source_sha256, "feed_versions": sorted(
        {info.version for info in catalog.feed_info if info.version}
    )}
    sample_sizes.update({
        "ride_edges": len(topology.ride_edges), "transfer_edges": len(topology.transfer_edges),
        "low_redundancy": sum(len(entries) for row in routes.values() for entries in row.values()),
    })
    confidence = {
        "metrics": {
            metric: {**provenance, "sample_size": count,
                     "confidence": ("gtfs_structural_candidates" if metric in {"transfer_edges", "low_redundancy"}
                                    else "gtfs_schedule" if count else "unavailable")}
            for metric, count in sorted(sample_sizes.items())
        },
        "observed": {"availability": "unavailable", "sample_size": 0},
    }
    scheduled = {
        "mode": "scheduled", **provenance,
        "dates_by_day_type": day_counts,
        "holiday_definition": "published calendar exception dates within source coverage",
        "frequency_definition": "scheduled trips divided by all dates of the selected day type",
        "low_redundancy_definition": "no structural connecting route scheduled in the same period and day type",
        "routes": routes,
    }
    artifacts = {
        "structural_baseline.json": {
            **provenance, "routes": len(topology.route_labels), "stops": len(topology.stops),
            "ride_edges": len(topology.ride_edges),
            "transfer_edges_by_source": dict(Counter(edge.source for edge in topology.transfer_edges)),
            "critical_nodes": nodes,
        },
        "scheduled_baseline.json": scheduled,
        "transfer_baseline.json": {
            "mode": "scheduled", "scope": "explicitly timed events at shared stops on the same service date",
            "maximum_margin_seconds": MAX_TRANSFER_MARGIN_SECONDS, "connections": connections,
        },
        "route_profiles.json": {"mode": "scheduled", "routes": routes, "structural_alternatives": alternatives},
        "baseline_confidence.json": confidence,
        "observed_baseline.json": confidence["observed"],
    }
    for name, value in artifacts.items():
        write_json(output / name, value)
    return scheduled


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("topology", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    catalog = load_gtfs_catalog(args.source)
    topology = load_transit_topology(args.topology)
    with args.source.open("rb") as handle:
        checksum = hashlib.file_digest(handle, "sha256").hexdigest()
    scheduled = build_scheduled_baselines(catalog, topology, checksum, args.output)
    print(f"Built scheduled baselines for {len(scheduled['routes'])} routes across {scheduled['dates_by_day_type']}")


if __name__ == "__main__":
    main()
