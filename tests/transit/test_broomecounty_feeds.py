from datetime import date, datetime, timezone
from pathlib import Path
from zipfile import ZipFile

import pytest

from scripts.transit.feeds import load_gtfs_catalog
from scripts.transit.transit_types import parse_gtfs_time_to_seconds
from scripts.transit.validate_broomecounty import validate_broome_feed


@pytest.fixture
def feed() -> dict[str, str]:
    return {
        "agency.txt": "\ufeffagency_id,agency_name,agency_url,agency_timezone,agency_lang\r\n"
        "bc,BC Transit,https://broomecountyny.gov/transit,America/New_York,en\r\n",
        "feed_info.txt": "feed_publisher_name,feed_publisher_url,feed_lang,feed_start_date,feed_end_date,feed_version\n"
        "BC Transit,https://broomecountyny.gov/transit,en,20260301,20261231,20260301\n",
        "routes.txt": "route_id,route_short_name,route_type\nr,3, 3 \nf,4,3\n",
        "trips.txt": "trip_id,route_id,service_id,shape_id\nweekday,r,weekday\n"
        "holiday,r,holiday\nexact,f,holiday\nheadway,f,holiday\n",
        "stop_times.txt": "trip_id,stop_id,stop_sequence,arrival_time,departure_time\n"
        "weekday,b, 2 ,03:30:00\nweekday,a,1,03:00:00,03:00:00\n"
        "holiday,a,1,03:00:00,03:00:00\nholiday,b,2,04:00:00\n"
        "headway,a,1,00:00:00,00:00:00\nheadway,b,2,00:20:00\n"
        "exact,a,1,00:00:00,00:00:00\nexact,b,2,00:20:00\n",
        "stops.txt": 'stop_id,stop_name,stop_lat,stop_lon\na,"Main\nStreet", 42.1 , -75.9 \nb,Town,42.2,-75.8\n',
        "calendar.txt": "service_id,monday,tuesday,wednesday,thursday,friday,saturday,sunday,start_date,end_date\n"
        "weekday,1,1,1,1,1,1,1,20260301,20261231\n",
        "calendar_dates.txt": "service_id,date,exception_type\nweekday,20260308, 2 \n"
        "holiday,20260308, 1 \nholiday,20261101,1\n",
        "frequencies.txt": "trip_id,start_time,end_time,headway_secs,exact_times\n"
        "headway,12:00:00,13:00:00, 600 \nexact,08:00:00,08:31:00,900,1\n",
    }


@pytest.mark.parametrize("as_zip", [True, False])
def test_normalizes_metadata_exceptions_and_frequencies(feed, tmp_path, as_zip):
    source = tmp_path
    if as_zip:
        source = tmp_path / "feed.zip"
        write_zip(source, feed)
    else:
        for name, content in feed.items():
            (tmp_path / name).write_text(content, encoding="utf-8")

    catalog = load_gtfs_catalog(source)
    assert catalog.agencies[0].agency_id == "bc"
    assert catalog.agencies[0].timezone_name == "America/New_York"
    assert catalog.feed_info[0].version == "20260301"
    assert catalog.feed_info[0].end_date == "20261231"
    assert catalog.stops["a"].stop_name == "Main\nStreet"
    assert catalog.routes["r"].route_type == 3
    assert catalog.active_service_ids(date(2026, 3, 7)) == {"weekday"}
    assert catalog.active_service_ids(date(2026, 3, 8)) == {"holiday"}
    assert catalog.route_service_window("r", direction_id=None, service_date=date(2026, 3, 8)) == (10800, 14400)
    assert catalog.route_service_window("f", direction_id=None, service_date=date(2026, 3, 8)) == (28800, 48000)
    assert catalog.scheduled_departures("f") == [28800, 29700, 30600]
    assert catalog.frequencies_by_trip["headway"][0].headway_seconds == 600
    assert catalog.scheduled_epoch_seconds("headway", service_date="20260308", stop_sequence=1) is None
    assert catalog.stop_times_by_trip["weekday"][1].departure_time is None
    assert load_gtfs_catalog(source, include_calendar=False).calendar_exceptions == {}


def test_exception_only_feed_and_dst_schedule_queries(feed, tmp_path):
    path = tmp_path / "exceptions.zip"
    del feed["calendar.txt"]
    feed["stop_times.txt"] = feed["stop_times.txt"].replace(
        "holiday,a,1,03:00:00,03:00:00", "holiday,a,1,01:00:00,01:00:00"
    )
    write_zip(path, feed)
    catalog = load_gtfs_catalog(path)
    assert catalog.active_service_ids(date(2026, 3, 8)) == {"holiday"}
    spring = datetime(2026, 3, 8, 5, tzinfo=timezone.utc)
    autumn = datetime(2026, 11, 1, 6, tzinfo=timezone.utc)
    for moment in (spring, autumn):
        service_date = moment.strftime("%Y%m%d")
        assert (
            catalog.scheduled_epoch_seconds("holiday", service_date=service_date, stop_sequence=1) == moment.timestamp()
        )
        assert catalog.route_is_scheduled_active(
            "r",
            direction_id=None,
            timestamp_ms=int(moment.timestamp() * 1000),
            padding_seconds=0,
        )
    assert catalog.active_service_ids(date(2026, 3, 9)) == set()


def test_gtfs_time_preserves_service_day_rollover():
    assert parse_gtfs_time_to_seconds(" 47:59:59 ") == 172799
    assert parse_gtfs_time_to_seconds("25:10:00") == 90600
    assert parse_gtfs_time_to_seconds("1:00:00") == 3600
    for invalid in ("48:00:00", "-1:00:00", "01:60:00", "00:00:60", "1:2:3"):
        assert parse_gtfs_time_to_seconds(invalid) is None


def test_validation_reports_broken_references_and_duplicate_sequences(feed, tmp_path):
    feed["trips.txt"] += "bad,missing_route,missing_service,missing_shape\n"
    feed["stop_times.txt"] += "missing_trip,missing_stop,1,03:00:00,03:00:00\nweekday,a,2,04:00:00\n"
    feed["stops.txt"] += "invalid,Invalid,nan,180\noutside,Outside,40,-75\n"
    feed["transfers.txt"] = "from_stop_id,to_stop_id,transfer_type\nmissing_stop,b,3\n"
    path = tmp_path / "invalid.zip"
    write_zip(path, feed)
    findings = validate_broome_feed(path)["findings"]
    assert {finding["code"] for finding in findings if finding["severity"] == "error"} == {
        "trip_route_missing",
        "trip_without_active_service",
        "trip_shape_missing",
        "stop_time_trip_missing",
        "stop_time_stop_missing",
        "stop_sequence_not_strictly_increasing",
        "stop_coordinates_invalid",
        "stop_outside_region",
        "transfer_stop_missing",
    }
    assert any(finding["code"] == "stop_time_input_order" for finding in findings)


def write_zip(path: Path, entries: dict[str, str]) -> None:
    with ZipFile(path, "w") as archive:
        for name, content in entries.items():
            archive.writestr(name, content)


def test_scheduled_baselines_separate_weekend_and_holiday_profiles(feed, tmp_path):
    import json

    from scripts.transit.build_scheduled_baselines import build_scheduled_baselines
    from scripts.transit.compile_topology import compile_gtfs_topology

    feed["calendar.txt"] = feed["calendar.txt"].replace("weekday,1,1,1,1,1,1,1", "weekday,1,1,1,1,1,0,0")
    feed["calendar.txt"] += "saturday,0,0,0,0,0,1,0,20260301,20261231\n"
    feed["calendar.txt"] += "sunday,0,0,0,0,0,0,1,20260301,20261231\n"
    feed["trips.txt"] += "saturday,r,saturday,\nsunday,r,sunday,\n"
    feed["stop_times.txt"] += (
        "saturday,a,1,08:00:00,08:00:00\nsaturday,b,2,08:20:00,08:20:00\n"
        "sunday,a,1,09:00:00,09:00:00\nsunday,b,2,09:30:00,09:30:00\n"
    )
    source = tmp_path / "feed.zip"
    write_zip(source, feed)
    catalog = load_gtfs_catalog(source)
    topology = compile_gtfs_topology(source, normalize_stop_times=True).topology
    result = build_scheduled_baselines(catalog, topology, "a" * 64, tmp_path)
    assert set(result["routes"]) == set(catalog.routes)
    patterns = {
        tuple((row["period"], row["first_departure_seconds"], row["trip_duration_seconds"]["maximum"])
              for row in result["routes"]["r"][kind])
        for kind in ("weekday", "saturday", "sunday", "holiday")
    }
    assert len(patterns) == 4
    observed = json.loads((tmp_path / "observed_baseline.json").read_text(encoding="utf-8"))
    assert observed == {"availability": "unavailable", "sample_size": 0}
