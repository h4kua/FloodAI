"""History endpoints for the Riwayat page, the decision log and the Telegram alert rule."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from realtime_native import daily_model
from services import history_service, telegram_alerts


@pytest.fixture(autouse=True)
def _clean():
    history_service._reset_cache_for_tests()
    daily_model._reset_for_tests()
    yield
    history_service._reset_cache_for_tests()
    daily_model._reset_for_tests()


def test_compact_decision_keeps_the_chance_only_when_the_layer_decided():
    result = {"risk_level": "PRE_ALERT", "decision": {"layer": "L3_LEARNED"},
              "decision_layer": {"score": 0.4392, "decided": True},
              "daily_model": {"city_probability": 0.07, "lag_days": 1, "top_kecamatan": "Jatinegara"}}
    row = history_service.compact_decision(result, "2026-11-17T13:30:00+00:00")
    assert row == {"t": "2026-11-17T13:30:00+00:00", "level": "PRE_ALERT", "layer": "L3_LEARNED", "chance": 0.4392,
                   "daily_p": 0.07, "lag": 1, "top": "Jatinegara", "source": "live"}
    ruled = history_service.compact_decision({**result, "decision_layer": {"score": 0.9, "decided": False}}, "t")
    assert ruled["chance"] is None


def _d(t, level, chance=None):
    return {"t": t, "level": level, "chance": chance}


def test_warning_periods_join_consecutive_snapshots_and_split_on_gaps():
    ds = [_d("2026-11-10T00:00:00+00:00", "SAFE"), _d("2026-11-10T00:15:00+00:00", "PRE_ALERT", 0.25),
          _d("2026-11-10T00:30:00+00:00", "WARNING", 0.7), _d("2026-11-10T00:45:00+00:00", "PRE_ALERT", 0.3),
          _d("2026-11-10T01:00:00+00:00", "SAFE"), _d("2026-11-10T05:00:00+00:00", "PRE_ALERT", 0.22)]
    periods = history_service.warning_periods(ds)
    assert len(periods) == 2  # newest first
    assert periods[1]["start"] == "2026-11-10T00:15:00+00:00" and periods[1]["end"] == "2026-11-10T00:45:00+00:00"
    assert periods[1]["peak_level"] == "WARNING" and periods[1]["peak_chance"] == 0.7 and periods[1]["snapshots"] == 3
    gap = [_d("2026-11-10T00:00:00+00:00", "PRE_ALERT"), _d("2026-11-10T03:00:00+00:00", "PRE_ALERT")]
    assert len(history_service.warning_periods(gap)) == 2  # a 3-hour hole ends a period


ROWS = [
    {"fetched_at": "2026-11-16T23:00:00+00:00", "poskobanjir": [
        {"nama_pintu_air": "P.A. Manggarai 1", "tinggi_air": "780", "siaga3": "750", "siaga2": "850", "siaga1": "950",
         "status_siaga": "Status : Siaga 3"},
        {"nama_pintu_air": "Pompa Cideng 1", "tinggi_air": "10", "status_siaga": "Normal"},
        {"nama_pintu_air": "Pompa RW 01 Semanan", "tinggi_air": "250", "siaga3": "150", "siaga2": "180", "siaga1": "200",
         "status_siaga": "Status : Siaga 1"}]},
    {"fetched_at": "2026-11-17T03:00:00+00:00", "poskobanjir": [
        {"nama_pintu_air": "P.A. Manggarai 1", "tinggi_air": "700", "siaga3": "750", "siaga2": "850", "siaga1": "950",
         "status_siaga": "Status : Normal"}]},
]


def test_post_series_and_daily_bands(monkeypatch):
    monkeypatch.setattr(history_service, "_post_rows", lambda days, **kw: iter(ROWS))
    series = history_service.post_series("P.A. Manggarai 1", 2)
    assert [p["cm"] for p in series["points"]] == [780.0, 700.0]
    assert [p["status"] for p in series["points"]] == [1, 0]
    assert series["limits"] == {"siaga3": 750.0, "siaga2": 850.0, "siaga1": 950.0}
    bands = history_service._bands_of(ROWS)
    assert bands == {"P.A. Manggarai 1": {"2026-11-17": 1}}  # both readings are 17 Nov in WIB; pumps never count, with or without limits



def test_post_chart_skips_frozen_and_implausible_readings(monkeypatch):
    post = {"nama_pintu_air": "P.A. Manggarai 1", "siaga3": "750", "siaga2": "850", "siaga1": "950",
            "status_siaga": "Status : Normal"}
    other = {"nama_pintu_air": "P.A. Karet 1", "tinggi_air": "300", "siaga1": "600", "status_siaga": "Status : Normal"}
    rows = [
        {"fetched_at": "2026-11-17T03:00:00+00:00", "poskobanjir": [
            {**post, "tinggi_air": "700", "tanggal": "2026-11-17 09:55:00"}, {**other, "tanggal": "2026-11-17 09:55:00"}]},
        # Manggarai still sends its 09:55 reading five hours later: a gap, not a flat line.
        {"fetched_at": "2026-11-17T08:00:00+00:00", "poskobanjir": [
            {**post, "tinggi_air": "700", "tanggal": "2026-11-17 09:55:00"}, {**other, "tanggal": "2026-11-17 14:55:00"}]},
        {"fetched_at": "2026-11-17T09:00:00+00:00", "poskobanjir": [  # 2,400 cm: more than twice its Siaga 1
            {**post, "tinggi_air": "2400", "tanggal": "2026-11-17 15:55:00"}, {**other, "tanggal": "2026-11-17 15:55:00"}]},
    ]
    monkeypatch.setattr(history_service, "_post_rows", lambda days, **kw: iter(rows))
    series = history_service.post_series("P.A. Manggarai 1", 2)
    assert [(p["t"], p["cm"]) for p in series["points"]] == [("2026-11-17T03:00:00+00:00", 700.0)]

def test_posts_daily_reads_each_finished_day_once(monkeypatch):
    calls = []

    def rows(days, since=None, until=None):
        calls.append(since)
        return iter([{"fetched_at": since.isoformat(), "poskobanjir": ROWS[0]["poskobanjir"]}])

    monkeypatch.setattr(history_service, "_post_rows", rows)
    first = history_service._posts_daily(3)
    assert len(calls) == 4 and all(v == {k: 1 for k in v} for v in first.values())  # 3 past days + today
    assert len(first["P.A. Manggarai 1"]) == 4
    history_service._posts_daily(3)
    assert len(calls) == 5  # the past days came from memory, only today was read again


def test_rain_summary_from_the_daily_model_cache():
    bundle = daily_model.load_bundle()
    cells = sorted({k["cell"] for k in bundle["kecamatan"].values()} | set(bundle["upstream_cells"].values()))
    idx = pd.date_range("2026-11-14", "2026-11-16", freq="D")
    daily = {c: pd.Series([1.0, np.nan, 3.0], index=idx) for c in cells}
    daily[cells[0]] = pd.Series([5.0, np.nan, 9.0], index=idx)
    daily_model._rain_cache.update(fetched=None, start=None, daily=daily, strict={},
                                   today={c: {"00:00": 0.5, "00:30": 0.5} for c in cells})
    out = daily_model.rain_summary(14)
    assert [d["date"] for d in out["days"]] == ["2026-11-14", "2026-11-16"]  # the empty day is left out
    assert out["days"][1]["jakarta_max"] == 9.0 and out["today"]["jakarta_mean"] == 1.0 and out["today"]["through"] == "00:30"
    daily_model._reset_for_tests()
    assert daily_model.rain_summary(14) is None


def test_endpoints(monkeypatch):
    from api.main import app

    monkeypatch.setattr(history_service, "summary", lambda days: {"days": days, "decisions": []})
    monkeypatch.setattr(history_service, "post_series", lambda name, days: {"name": name, "days": days, "points": []})
    client = TestClient(app)
    assert client.get("/history/summary?days=7").json() == {"days": 7, "decisions": []}
    assert client.get("/history/post?name=P.A.%20Manggarai%201&days=2").json()["name"] == "P.A. Manggarai 1"
    assert client.get("/history/summary?days=90").status_code == 422


def test_telegram_message_rules():
    msg = telegram_alerts.decide_message
    assert "naik ke TINGGI" in msg("WARNING", "PRE_ALERT", "x", "WARNING")
    assert "naik ke SANGAT TINGGI" in msg("DANGER", "WARNING", "x", "WARNING")
    assert msg("PRE_ALERT", "SAFE", "x", "WARNING") is None  # below the announced level
    assert msg("WARNING", "WARNING", "x", "WARNING") is None  # no change
    assert "turun ke Sedang" in msg("PRE_ALERT", "DANGER", "x", "WARNING")
    assert msg("UNKNOWN", "SAFE", "x", "WARNING") is None


def test_telegram_sends_once_and_remembers(monkeypatch):
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "t")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "@c")
    state, sent = {"level": "SAFE"}, []
    monkeypatch.setattr(telegram_alerts, "_load_last", lambda: state["level"])
    monkeypatch.setattr(telegram_alerts, "_save_last", lambda level: state.update(level=level))
    monkeypatch.setattr(telegram_alerts, "send", lambda text: sent.append(text) or True)
    result = {"risk_level": "WARNING", "risk_interpretation": "Siaga. ..."}
    assert telegram_alerts.maybe_notify(result) and len(sent) == 1
    assert telegram_alerts.maybe_notify(result) is None and len(sent) == 1  # same level: quiet
    monkeypatch.setattr(telegram_alerts, "send", lambda text: False)
    state["level"] = "SAFE"
    assert telegram_alerts.maybe_notify(result) is None and state["level"] == "SAFE"  # failed send: retried later


def test_telegram_off_without_config(monkeypatch):
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    assert telegram_alerts.maybe_notify({"risk_level": "DANGER"}) is None


def test_after_a_restart_the_daily_model_loads_before_the_first_status(monkeypatch):
    import asyncio

    from api import main

    order = []

    async def daily():
        order.append("daily_model")

    async def refresh():
        order.append("refresh")  # builds the snapshot and logs the first decision

    from realtime_native import daily_model

    monkeypatch.setattr(daily_model, "restore", lambda: order.append("saved_state"))
    monkeypatch.setattr(main, "_scheduled_daily_model", daily)
    monkeypatch.setattr(main, "_scheduled_refresh", refresh)
    asyncio.run(main._startup_jobs())
    assert order == ["saved_state", "daily_model", "refresh"]


def test_decision_row_names_the_posts_at_siaga_1():
    st = lambda n, band, chronic=False: {"nama": n, "status_siaga": f"Status : {band}", "chronic": chronic}  # noqa: E731
    result = {"risk_level": "DANGER", "decision": {"layer": "L1_SIAGA"},
              "stations": [st("Rumah Pompa Atma Jaya", "Siaga 1"), st("P.A. Cengkareng Drain", "Siaga 1", True),
                           st("Jembatan Kali Krukut", "Siaga 2")]}
    assert history_service.compact_decision(result, "t")["siaga1"] == ["Rumah Pompa Atma Jaya"]
    calm = {**result, "stations": [st("Jembatan Kali Krukut", "Siaga 2")]}
    assert "siaga1" not in history_service.compact_decision(calm, "t")


def test_replay_applies_the_live_post_rules_to_every_post():
    """1 Dec 2026: Jembatan Kali Krukut (not one of the 14 archive posts) jumped 50 -> 85 cm at Siaga 2; the
    site showed Sangat tinggi, the replay read only the archive posts and said Sedang."""
    from realtime_native.inference import safety_floor
    from scripts.live_validation import with_previous

    def post(level, t):
        return {"nama_pintu_air": "Jembatan Kali Krukut", "lokasi": "Krukut", "tanggal": t, "tinggi_air": str(level),
                "siaga1": "100", "siaga2": "80", "siaga3": "60", "siaga4": "0", "status_siaga": "Status : Normal",
                "record_status": "1"}

    rows = [{"fetched_at_utc": f"2026-12-01T09:{m}:00+00:00", "poskobanjir": [post(lvl, t)]}
            for m, lvl, t in (("00", 50, "2026-12-01T16:00:00"), ("15", 85, "2026-12-01T16:13:00"),
                              ("30", 85, "2026-12-01T16:13:00"))]
    out = with_previous(rows)
    assert [r["poskobanjir"][0].get("tinggi_air_sebelumnya") for r in out] == [None, "50", "50"]
    assert [safety_floor(r["poskobanjir"]) for r in out] == [None, "DANGER", "DANGER"]
    assert safety_floor([post(101, "2026-12-01T16:00:00")]) == "DANGER"  # L1: Siaga 1
    assert safety_floor([post(50, "2026-12-01T16:00:00")]) is None
    # Rows from 3 Dec 2026 keep DSDA's own previous reading: it wins over the estimate.
    from db.snapshot_repository import compact_for_history

    own = compact_for_history({"poskobanjir": [{**post(85, "2026-12-01T16:13:00"), "tinggi_air_sebelumnya": "80"}]})
    assert with_previous([rows[0], {**own, "fetched_at_utc": "x"}])[1]["poskobanjir"][0]["tinggi_air_sebelumnya"] == "80"


def test_first_snapshot_after_midnight_refreshes_the_daily_model_before_deciding(monkeypatch):
    """4 and 5 Dec 2026: at 00:07 WIB the daily state still held yesterday, so the status
    came from the monthly fallback (Tinggi). The refresh now runs first."""
    import asyncio
    import sys
    import types

    from api import main

    daily_model._state = {"date": "2026-12-04"}
    assert daily_model.day_changed("2026-12-04T16:59:00Z") is False  # 23:59 WIB, same day
    assert daily_model.day_changed("2026-12-04T17:07:00Z") is True   # 00:07 WIB, 5 Dec

    order = []

    def refresh():
        order.append("daily_model")
        daily_model._state = {"date": "2026-12-05"}

    snap = {"fetched_at_utc": "2026-12-04T17:07:00Z"}

    async def build():
        return snap

    async def save(_):
        return True

    monkeypatch.setattr(daily_model, "refresh", refresh)
    monkeypatch.setitem(sys.modules, "services.snapshot_refresh", types.SimpleNamespace(build_fresh_snapshot=build,
                                                                                 summarize_sources=lambda s: {"ok": ["poskobanjir"]}))
    monkeypatch.setattr("db.snapshot_repository.save_snapshot", save)
    monkeypatch.setattr("db.snapshot_repository.save_history", save)
    monkeypatch.setattr(history_service, "log_decision", lambda t: order.append("decision"))
    asyncio.run(main._scheduled_refresh())
    asyncio.run(main._scheduled_refresh())  # same day now: no second refresh
    assert order == ["daily_model", "decision", "decision"]
