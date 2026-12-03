from scripts.transit.agencies import get_transit_agency_adapter
from scripts.transit.archive import TransitAgencyArchiveConfig, TransitAgencyArchiveService
from scripts.transit.domain import TransitRuntimeConfig, TransitSnapshotService


class _Response:
    content = b"PK\x03\x04fake-gtfs"
    headers = {"Content-Type": "application/zip"}

    def raise_for_status(self):
        return None


class _Session:
    def __init__(self):
        self.calls = []

    def get(self, url, timeout=30):
        self.calls.append((url, timeout))
        return _Response()


def test_broomecounty_adapter_declares_static_only_capabilities():
    adapter = get_transit_agency_adapter("broomecounty")
    assert adapter.system_name == "BC Transit"
    assert adapter.timezone_name == "America/New_York"
    assert adapter.static_feed_filename == "BCT_GTFS.zip"
    assert adapter.configured_feed_urls() == {
        "static_gtfs": "https://www.gobroomecounty.com/sites/default/files/dept/transit/BCT_GTFS.zip"
    }
    assert adapter.capability_flags() == {
        "supports_vehicle_positions": False,
        "supports_trip_updates": False,
        "supports_alerts": False,
        "supports_realtime": False,
    }
    paths = adapter.default_runtime_feed_paths()
    assert paths["vehicle_positions"] is None
    assert paths["trip_updates"] is None
    assert paths["alerts"] is None


def test_broome_archive_skips_unsupported_realtime_urls(tmp_path):
    session = _Session()
    adapter = get_transit_agency_adapter("broomecounty")
    manifest = TransitAgencyArchiveService(
        TransitAgencyArchiveConfig(
            agency_key=adapter.key,
            system_name=adapter.system_name,
            root_dir=tmp_path,
            static_filename=adapter.static_feed_filename,
            static_url=adapter.static_url,
            vehicle_positions_filename=adapter.vehicle_positions_filename,
            trip_updates_filename=adapter.trip_updates_filename,
            alerts_filename=adapter.alerts_filename,
        ),
        session=session,
    ).run_once()
    assert session.calls == [(adapter.static_url, 30.0)]
    assert [row["name"] for row in manifest["feeds"]] == ["static_gtfs"]


def test_broome_without_realtime_reports_unavailable():
    payload = TransitSnapshotService(
        TransitRuntimeConfig(system_name="BC Transit", agency_key="broomecounty")
    ).snapshot()
    assert payload["feed_status"]["status"] == "unavailable"
    assert payload["feed_status"]["vehicle_count"] == 0
    assert payload["feed_status"]["trip_update_count"] == 0
    assert payload["feed_status"]["alert_count"] == 0
