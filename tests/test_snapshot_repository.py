"""Unit tests for db/snapshot_repository.py history rows (no real Supabase connection)."""

from __future__ import annotations

from unittest.mock import MagicMock, patch

from db import snapshot_repository as sr

_SNAPSHOT = {
    "fetched_at_utc": "2026-11-05T01:30:53+00:00",
    "summary": {"rain_1h_mm": 0.0, "total_poskobanjir_records": 1},
    "bmkg_alerts": [],
    "bmkg_feed": {"items": ["large feed"]},
    "bmkg_forecast_per_wilayah": {"Jakarta Barat": ["large forecast"]},
    "location": {"lat": -6.2},
    "openweather": {"dt": 1, "main": {"humidity": 61}, "coord": {"lat": -6.2}, "rain": {"1h": 2.0}},
    "poskobanjir": [
        {
            "kode_stasiun": "25",
            "nama_pintu_air": "P.A. Cengkareng",
            "tanggal": "2026-11-05T08:20:00",
            "tinggi_air": "238.1",
            "siaga1": "310",
            "status_siaga": "Status : Siaga 3",
            "cctv_url": "https://example.test/cctv",
            "latitude": "-6.16",
        }
    ],
}


def test_compact_for_history_keeps_observations_and_drops_static_parts():
    compact = sr.compact_for_history(_SNAPSHOT)
    assert compact["fetched_at_utc"] == _SNAPSHOT["fetched_at_utc"]
    assert compact["summary"] == _SNAPSHOT["summary"]
    assert compact["openweather"] == {"dt": 1, "main": {"humidity": 61}, "rain": {"1h": 2.0}}
    post = compact["poskobanjir"][0]
    assert post["tinggi_air"] == "238.1" and post["status_siaga"] == "Status : Siaga 3"
    assert "cctv_url" not in post and "latitude" not in post
    for dropped in ("bmkg_feed", "bmkg_forecast_per_wilayah", "location"):
        assert dropped not in compact


def test_save_history_sync_upserts_row_keyed_by_fetched_at():
    mock_client = MagicMock()
    with patch("db.snapshot_repository.get_supabase_client", return_value=mock_client):
        assert sr._save_history_sync(_SNAPSHOT) is True
    mock_client.table.assert_called_once_with("realtime_snapshot_store")
    row = mock_client.table.return_value.upsert.call_args.args[0]
    assert row["id"] == "history:2026-11-05T01:30:53+00:00"
    assert row["fetched_at"] == _SNAPSHOT["fetched_at_utc"]
    assert row["snapshot"] == sr.compact_for_history(_SNAPSHOT)


def test_save_history_sync_rejects_snapshot_without_timestamp():
    with patch("db.snapshot_repository.get_supabase_client") as get_client:
        assert sr._save_history_sync({"summary": {}}) is False
        assert sr._save_history_sync("not a dict") is False
    get_client.assert_not_called()


def test_save_history_sync_never_raises_on_client_failure():
    with patch("db.snapshot_repository.get_supabase_client", side_effect=RuntimeError("boom")):
        assert sr._save_history_sync(_SNAPSHOT) is False


def test_bad_posts_leave_the_snapshot():
    from services.snapshot_refresh import drop_bad_posts

    snap = {"fetched_at_utc": "2026-11-21T02:10:00+00:00", "poskobanjir": [  # 09:10 WIB
        {"nama_pintu_air": "P.A. Manggarai 1", "tanggal": "2026-11-21T09:00:00+07:00", "tinggi_air": "700", "siaga1": "950"},
        {"nama_pintu_air": "P.A. Depok 1", "tanggal": "2026-11-21T07:30:00", "tinggi_air": "120"},  # naive = WIB
        {"nama_pintu_air": "Rumah Jaga Kali Asin", "tanggal": "2026-11-15T17:35:27", "status_siaga": "Status : Siaga 2"},
        {"nama_pintu_air": "P.A. Karet 1", "tanggal": "0001-01-01T00:00:00", "tinggi_air": "0"},
        {"nama_pintu_air": "Bendung. Katulampa 2", "tanggal": "2026-11-21T09:00:00", "tinggi_air": "540", "siaga1": "200"},
        {"nama_pintu_air": "Jumper", "tanggal": "2026-11-21T09:00:00", "tinggi_air": "400", "tinggi_air_sebelumnya": "50"},
        {"nama_pintu_air": "No time", "tinggi_air": "10"},
    ]}
    out = drop_bad_posts(snap)
    assert [p["nama_pintu_air"] for p in out["poskobanjir"]] == ["P.A. Manggarai 1", "P.A. Depok 1", "No time"]
    assert [(p["nama_pintu_air"], p["set_aside"]) for p in out["poskobanjir_set_aside"]] == [
        ("Rumah Jaga Kali Asin", "stale"), ("P.A. Karet 1", "stale"), ("Bendung. Katulampa 2", "implausible"),
        ("Jumper", "implausible")]
    # The whole feed 4 h behind the snapshot: every timed post is set aside, as in a DSDA outage.
    late = drop_bad_posts({**snap, "fetched_at_utc": "2026-11-21T06:10:00+00:00"})
    assert [p["nama_pintu_air"] for p in late["poskobanjir"]] == ["No time"]
    assert {p["set_aside"] for p in late["poskobanjir_set_aside"]} == {"feed_stale"}
    assert drop_bad_posts({"poskobanjir": []}) == {"poskobanjir": []}


def test_a_post_back_from_a_gap_has_no_rise():
    from services import snapshot_refresh as sr

    sr._last_set_aside = set()
    gone = {"poskobanjir": [], "poskobanjir_set_aside": [{"nama_pintu_air": "P.A. Karet 1", "set_aside": "stale"}]}
    sr._forget_gap_rises(gone)
    back = {"poskobanjir": [{"nama_pintu_air": "P.A. Karet 1", "tinggi_air": "400", "tinggi_air_sebelumnya": "300"},
                            {"nama_pintu_air": "P.A. Manggarai 1", "tinggi_air": "700", "tinggi_air_sebelumnya": "690"}],
            "poskobanjir_set_aside": []}
    sr._forget_gap_rises(back)
    assert "tinggi_air_sebelumnya" not in back["poskobanjir"][0] and back["poskobanjir"][1]["tinggi_air_sebelumnya"] == "690"
    assert sr._last_set_aside == set()


def test_set_aside_posts_reach_the_map_with_their_last_time():
    from realtime_native.inference import _set_aside_posts

    aside = [
        {"nama_pintu_air": "Rumah Jaga Kali Asin", "tinggi_air": "294.6", "siaga1": "400", "tanggal": "2026-11-15 17:35:00",
         "latitude": "-6.11", "longitude": "106.77", "set_aside": "stale"},
        {"nama_pintu_air": "Karet 1", "tinggi_air": "0", "siaga1": "500", "tanggal": "0001-01-01T00:00:00",
         "set_aside": "stale"},
        {"nama_pintu_air": "Pompa Pasar Ikan", "tinggi_air": "10", "siaga1": "200", "set_aside": "stale"},  # pumps never shown
    ]
    out = _set_aside_posts(aside)
    assert [p["nama"] for p in out] == ["Rumah Jaga Kali Asin", "Karet 1"]
    assert out[0]["tanggal"] == "2026-11-15T17:35:00+07:00" and out[0]["lat"] == -6.11 and out[0]["reason"] == "stale"
    assert out[1]["tanggal"] is None and out[1]["lat"] is None
    assert _set_aside_posts(None) == []


def test_the_filtered_snapshot_replaces_the_raw_file(tmp_path):
    import json

    from services.snapshot_refresh import _write_back, drop_bad_posts

    path = tmp_path / "realtime_snapshot.json"
    raw = {"fetched_at_utc": "2026-12-03T06:00:00+00:00", "poskobanjir": [
        {"nama_pintu_air": "A", "tanggal": "2026-12-03 12:55:00", "tinggi_air": "100", "siaga1": "500"},
        {"nama_pintu_air": "B", "tanggal": "2026-12-02 12:55:00", "tinggi_air": "300", "siaga1": "500"}]}
    path.write_text(json.dumps(raw), encoding="utf-8")
    _write_back(drop_bad_posts(raw), path)
    saved = json.loads(path.read_text(encoding="utf-8"))  # what /predict/realtime-native reads
    assert [p["nama_pintu_air"] for p in saved["poskobanjir"]] == ["A"]
    assert [p["nama_pintu_air"] for p in saved["poskobanjir_set_aside"]] == ["B"]
    assert not list(tmp_path.glob("*.tmp"))
