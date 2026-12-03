"""Generate offline network analysis from compiled topology and static GTFS."""

from __future__ import annotations

import argparse
import gzip
import io
import json
from collections import Counter, defaultdict
from dataclasses import asdict
from pathlib import Path

from scripts.transit.advisory import TransitTopology, load_transit_topology
from scripts.transit.feeds import load_gtfs_catalog
from scripts.transit.transit_types import GTFSStaticCatalog, GTFSStop


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.suffix == ".gz":
        with path.open("wb") as raw:
            with gzip.GzipFile(filename="", fileobj=raw, mode="wb", mtime=0) as zipped:
                with io.TextIOWrapper(zipped, encoding="utf-8") as handle:
                    json.dump(value, handle, sort_keys=True, separators=(",", ":"), allow_nan=False)
                    handle.write("\n")
    else:
        path.write_text(json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")


def _coordinates(stop: GTFSStop) -> list[float] | None:
    if stop.stop_lon is not None and stop.stop_lat is not None:
        return [stop.stop_lon, stop.stop_lat]
    return None


def _feature(geometry_type: str, coordinates: list, properties: dict) -> dict:
    return {
        "type": "Feature",
        "geometry": {"type": geometry_type, "coordinates": coordinates},
        "properties": properties,
    }


def network_geometry(catalog: GTFSStaticCatalog, topology: TransitTopology) -> tuple[dict, dict]:
    shapes_by_route = defaultdict(set)
    routes_without_shapes = set()
    for trip in catalog.trips.values():
        if trip.shape_id in catalog.shapes:
            shapes_by_route[trip.route_id].add(trip.shape_id)
        else:
            routes_without_shapes.add(trip.route_id)
    route_features = []
    for route_id, shape_ids in sorted(shapes_by_route.items()):
        for shape_id in sorted(shape_ids):
            line = [[p.shape_pt_lon, p.shape_pt_lat] for p in catalog.shapes[shape_id]]
            if len(line) >= 2:
                route_features.append(_feature("LineString", line, {
                    "route_id": route_id, "shape_id": shape_id, "source": "gtfs_shape",
                }))
    for pattern in topology.to_dict()["patterns"]:
        route_id = pattern["route_id"]
        if route_id in routes_without_shapes:
            points = [_coordinates(topology.stops[stop["stop_id"]]) for stop in pattern["stops"]]
            if len(points) >= 2 and all(point is not None for point in points):
                route_features.append(_feature("LineString", points, {
                    "route_id": route_id, "pattern_id": pattern["pattern_id"], "source": "stop_sequence",
                }))
    stop_features = [
        _feature("Point", coordinates, {"stop_id": stop_id, "name": stop.stop_name})
        for stop_id, stop in sorted(topology.stops.items())
        if (coordinates := _coordinates(stop)) is not None
    ]
    return (
        {"type": "FeatureCollection", "features": route_features},
        {"type": "FeatureCollection", "features": stop_features},
    )


def route_stops(topology: TransitTopology) -> dict[str, set[str]]:
    result = {route_id: set() for route_id in topology.route_labels}
    for path in topology.trip_paths.values():
        result[path.route_id].update(stop.stop_id for stop in path.stops)
    return result


def network_opportunities(topology: TransitTopology) -> tuple[list[dict], dict]:
    stops_by_route = route_stops(topology)
    routes_by_stop = defaultdict(set)
    for route, stops in stops_by_route.items():
        for stop in stops:
            routes_by_stop[stop].add(route)
    neighbors = defaultdict(set)
    for edge in topology.ride_edges:
        if edge.from_stop_id != edge.to_stop_id:
            neighbors[edge.from_stop_id].add(edge.to_stop_id)
            neighbors[edge.to_stop_id].add(edge.from_stop_id)
    critical_nodes = [
        {"stop_id": stop, "routes": sorted(routes), "ride_neighbor_count": len(neighbors[stop])}
        for stop, routes in routes_by_stop.items()
        if len(routes) > 1
    ]
    critical_nodes.sort(key=lambda node: (-len(node["routes"]), -node["ride_neighbor_count"], node["stop_id"]))
    alternatives = {}
    for route, stops in sorted(stops_by_route.items()):
        coverage = Counter()
        sources = defaultdict(set)
        for stop in stops:
            candidates = {other: {"shared_stop"} for other in routes_by_stop[stop] if other != route}
            for edge in topology.transfers_from_stop.get(stop, ()):
                for other in routes_by_stop[edge.to_stop_id] - {route}:
                    candidates.setdefault(other, set()).add(edge.source)
            coverage.update(candidates.keys())
            for other, evidence in candidates.items():
                sources[other].update(evidence)
        alternatives[route] = {
            "served_stop_count": len(stops),
            "alternatives": [
                {"route_id": other, "connection_stop_count": count, "sources": sorted(sources[other])}
                for other, count in sorted(coverage.items(), key=lambda item: (-item[1], item[0]))
            ],
        }
    return critical_nodes, alternatives


def write_topology_companions(catalog: GTFSStaticCatalog, topology: TransitTopology, output: Path) -> None:
    payload = topology.to_dict()
    route_geometry, stop_geometry = network_geometry(catalog, topology)
    nodes, alternatives = network_opportunities(topology)
    artifacts = {
        "route_patterns.json": {"patterns": payload["patterns"], "trips": payload["trips"]},
        "transfer_graph.json.gz": {
            "nearby_edges": "straight_line_candidates",
            "edges": [asdict(edge) for edge in topology.transfer_edges],
        },
        "network_geometry.geojson.gz": {
            "type": "FeatureCollection", "features": route_geometry["features"] + stop_geometry["features"],
        },
        "critical_nodes.json": {"ranking": "routes_then_ride_neighbors", "nodes": nodes},
        "route_alternatives.json": {"kind": "structural_connection_candidates", "routes": alternatives},
    }
    for name, artifact in artifacts.items():
        write_json(output / name, artifact)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("topology", type=Path)
    args = parser.parse_args()
    catalog = load_gtfs_catalog(args.source, include_stop_times=False)
    topology = load_transit_topology(args.topology)
    write_topology_companions(catalog, topology, args.topology.parent)


if __name__ == "__main__":
    main()
