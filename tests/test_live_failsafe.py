"""Fail-safe on the live path (/predict/realtime-native, the scheduler, Telegram).

Scenarios: a source down, stale data, values out of range, the database down, the LLM timing out.
The rule under test: missing data never reads as SAFE (it gives UNKNOWN), and an alert still goes out
from the template text without the LLM.
"""

from __future__ import annotations

import asyncio
import json
import sys
import time
import types
from datetime import timedelta

import pytest

from realtime_native.inference import predict_realtime_native
from services import telegram_alerts
from services.plausibility_check import score_plausibility
from services.snapshot_refresh import _empty_snapshot, drop_bad_posts
from tests.test_live_decision_engine import FETCHED, NOW, _decide, _post, _snapshot

CALM = [_post(500), _post(400, name="P.A. Manggarai")]


def _gap_level(snapshot) -> str:
    return _decide(snapshot).risk_level


# --- the baseline the gap rule must not disturb -------------------------------------------------

def test_complete_fresh_calm_data_may_read_safe():
    assert _gap_level(_snapshot(CALM)) == "SAFE"


def test_data_30_minutes_old_may_still_read_safe():
    snap = _snapshot(CALM)
    snap["fetched_at_utc"] = (FETCHED - timedelta(minutes=25)).isoformat()  # NOW is 5 min after FETCHED
    assert _gap_level(snap) == "SAFE"


# --- 1. a source down -----------------------------------------------------------------------------

def test_every_source_down_gives_unknown_not_safe():
    """build_fresh_snapshot's failure value: shaped, stamped now, empty."""
    snap = {**_empty_snapshot(), "fetched_at_utc": FETCHED.isoformat()}
    decision = _decide(snap)
    assert decision.risk_level == "UNKNOWN"
    assert decision.system_status in {"DEGRADED", "FAIL"}


@pytest.mark.parametrize("posts", [[], None])
def test_river_post_feed_down_gives_unknown(posts):
    decision = _decide(_snapshot(posts))
    assert decision.risk_level == "UNKNOWN"
    assert decision.override_trace.get("authority") == "L0_PHYSICAL"


def test_weather_source_down_gives_unknown():
    snap = _snapshot(CALM)
    snap["openweather"] = {}
    assert _gap_level(snap) == "UNKNOWN"


def test_a_source_down_never_lowers_a_raised_level():
    snap = _snapshot([_post(3200)])  # above its own Siaga 1 (310 cm)
    snap["openweather"] = {}
    assert _gap_level(snap) == "DANGER"


def test_scheduler_keeps_the_last_snapshot_when_every_source_failed(monkeypatch):
    from api import main

    saved = []

    async def build():
        return _empty_snapshot()

    async def save(snapshot):
        saved.append(snapshot)
        return True

    import services.snapshot_refresh as real

    monkeypatch.setitem(sys.modules, "services.snapshot_refresh", types.SimpleNamespace(
        build_fresh_snapshot=build, summarize_sources=real.summarize_sources))
    monkeypatch.setattr("db.snapshot_repository.save_snapshot", save)
    monkeypatch.setattr("db.snapshot_repository.save_history", save)
    asyncio.run(main._scheduled_refresh())
    assert saved == []  # the empty snapshot with a fresh time never replaces the last real one


# --- 2. stale data ---------------------------------------------------------------------------------

@pytest.mark.parametrize("age", [timedelta(hours=2), timedelta(hours=26)])
def test_stale_snapshot_gives_unknown(age):
    snap = _snapshot(CALM)
    snap["fetched_at_utc"] = (FETCHED - age).isoformat()
    assert _gap_level(snap) == "UNKNOWN"


def test_snapshot_without_a_time_gives_unknown():
    snap = _snapshot(CALM)
    snap["fetched_at_utc"] = None
    assert _gap_level(snap) == "UNKNOWN"


def test_stalled_feed_sets_every_post_aside_and_gives_unknown():
    old = (FETCHED - timedelta(hours=5)).strftime("%Y-%m-%dT%H:%M:%S")
    snap = drop_bad_posts(_snapshot([{**p, "tanggal": old} for p in CALM]))
    assert snap["poskobanjir"] == []
    assert {p["set_aside"] for p in snap["poskobanjir_set_aside"]} == {"feed_stale"}
    assert _gap_level(snap) == "UNKNOWN"


def test_the_response_carries_the_data_time_for_the_page(tmp_path, monkeypatch):
    import realtime_native.inference as inference

    monkeypatch.setattr(inference, "REPORTS_DIR", tmp_path / "reports")
    path = tmp_path / "clean" / "realtime_snapshot.json"
    path.parent.mkdir()
    snap = _snapshot(CALM)
    snap["fetched_at_utc"] = (FETCHED - timedelta(hours=3)).isoformat()
    path.write_text(json.dumps(snap), encoding="utf-8")
    result = predict_realtime_native(path, persist_history=False, as_of=NOW)
    assert result["snapshot_fetched_at"] == snap["fetched_at_utc"]  # the page shows its age from this
    # Old data never reads as SAFE (the stale-data failure mode may even raise it one level).
    assert result["risk_level"] != "SAFE"


# --- 3. values out of range ----------------------------------------------------------------------

def test_unreadable_level_is_set_aside_not_a_crash():
    bad = {**_post(500), "tinggi_air": "abc"}
    assert score_plausibility(_snapshot([bad]))  # used to raise ValueError
    snap = drop_bad_posts(_snapshot([bad]))
    assert snap["poskobanjir"] == [] and snap["poskobanjir_set_aside"][0]["set_aside"] == "implausible"
    assert _gap_level(snap) == "UNKNOWN"


def test_reading_above_twice_its_siaga_1_is_set_aside_and_never_reads_safe():
    snap = drop_bad_posts(_snapshot([_post(99999)]))  # 9,999 cm against a 310 cm Siaga 1
    assert snap["poskobanjir"] == []
    assert _gap_level(snap) == "UNKNOWN"


def test_impossible_rainfall_gives_unknown():
    snap = _snapshot(CALM, rain_1h=9999.0)
    decision = _decide(snap)
    assert decision.risk_level == "UNKNOWN" and decision.system_status == "FAIL"


def test_negative_level_at_a_coastal_post_is_a_real_reading():
    # DSDA archive 2016-2021: coastal posts read down to -226 cm; that is not out of range.
    snap = drop_bad_posts(_snapshot([_post(-500), _post(400, name="P.A. Manggarai")]))
    assert len(snap["poskobanjir"]) == 2
    assert _gap_level(snap) == "SAFE"


# --- 4. the database down ------------------------------------------------------------------------

def test_scheduler_still_decides_and_alerts_when_the_database_is_down(monkeypatch):
    from api import main
    from services import history_service

    decided = []
    snap = {**_snapshot(CALM), "fetched_at_utc": "2026-12-06T05:00:00+00:00"}

    async def build():
        return snap

    async def save_fails(_):
        return False

    import services.snapshot_refresh as real

    monkeypatch.setitem(sys.modules, "services.snapshot_refresh", types.SimpleNamespace(
        build_fresh_snapshot=build, summarize_sources=real.summarize_sources))
    monkeypatch.setattr("db.snapshot_repository.save_snapshot", save_fails)
    monkeypatch.setattr("db.snapshot_repository.save_history", save_fails)
    monkeypatch.setattr("realtime_native.daily_model.day_changed", lambda t: False)
    monkeypatch.setattr(history_service, "log_decision", lambda t: decided.append(t))
    asyncio.run(main._scheduled_refresh())
    assert decided == [snap["fetched_at_utc"]]


def test_telegram_alert_goes_out_when_the_database_is_down(monkeypatch):
    def db_down(*_):
        raise ConnectionError("supabase unreachable")

    sent = []
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "test-token")
    monkeypatch.setenv("TELEGRAM_CHAT_ID", "@test")
    monkeypatch.setattr(telegram_alerts, "_load_last", db_down)
    monkeypatch.setattr(telegram_alerts, "_save_last", db_down)
    monkeypatch.setattr(telegram_alerts, "send", lambda text: sent.append(text) or True)
    monkeypatch.setattr(telegram_alerts, "_memory_last", None)
    result = {"risk_level": "DANGER", "risk_interpretation": "Pos Manggarai di Siaga 1."}
    assert telegram_alerts.maybe_notify(result)
    assert telegram_alerts.maybe_notify(result) is None  # remembered in memory: not sent twice
    assert len(sent) == 1


def test_decision_log_write_failing_does_not_stop_the_alert(monkeypatch):
    from services import history_service

    notified = []
    monkeypatch.setattr("realtime_native.inference.predict_realtime_native",
                        lambda **_: {"risk_level": "WARNING", "risk_interpretation": "x"})
    monkeypatch.setattr(history_service, "_client", lambda: (_ for _ in ()).throw(ConnectionError("db down")))
    monkeypatch.setattr(telegram_alerts, "maybe_notify", lambda r: notified.append(r["risk_level"]))
    monkeypatch.setattr(history_service, "posts_daily", lambda days: None)
    assert history_service.log_decision("2026-12-06T05:00:00+00:00")["risk_level"] == "WARNING"
    assert notified == ["WARNING"]


# --- 5. the LLM timing out -----------------------------------------------------------------------

def test_telegram_text_is_the_template_and_needs_no_llm(tmp_path, monkeypatch):
    """The alert carries the deterministic interpretation; no LLM is called on the way."""
    import realtime_native.inference as inference

    def no_llm(*_, **__):
        raise AssertionError("the alert path must not call an LLM")

    monkeypatch.setattr("agents.llm_orchestrator._call_llm_sync", no_llm)
    monkeypatch.setattr(inference, "REPORTS_DIR", tmp_path / "reports")
    path = tmp_path / "clean" / "realtime_snapshot.json"
    path.parent.mkdir()
    path.write_text(json.dumps(_snapshot([_post(3200)])), encoding="utf-8")
    result = predict_realtime_native(path, persist_history=False, as_of=NOW)
    assert result["risk_level"] == "DANGER"
    text = telegram_alerts.decide_message("DANGER", "SAFE", result["risk_interpretation"], "WARNING")
    assert "SANGAT TINGGI" in text and result["risk_interpretation"] in text


def test_explanation_falls_back_to_the_template_on_llm_timeout(monkeypatch):
    from agents.llm_orchestrator import explain_flood_prediction

    def timeout(*_, **__):
        raise TimeoutError("LLM did not answer in time")

    monkeypatch.setattr("agents.llm_orchestrator._call_llm_sync", timeout)
    out = asyncio.run(explain_flood_prediction({"risk_level": "DANGER", "probability": 0.9,
                                                "confidence_score": 0.8}))
    assert out["status_banjir"] and out["penjelasan"] and out["tindakan"]


def test_three_agent_analysis_falls_back_when_the_crew_times_out(monkeypatch):
    from api.routes import crew_analysis

    def slow_crew(*_):
        time.sleep(1.0)
        return {"never": "used"}

    prediction = {"risk_level": "WARNING", "probability": 0.6, "confidence_score": 0.7, "features": {"x": 1}}
    request = types.SimpleNamespace(app=types.SimpleNamespace(state=types.SimpleNamespace(
        pipeline=types.SimpleNamespace(run=lambda *a, **k: prediction))))
    monkeypatch.setattr(crew_analysis, "run_flood_crew", slow_crew)
    monkeypatch.setattr(crew_analysis, "_CREW_TIMEOUT_S", 0.1)
    out = asyncio.run(crew_analysis._run_crew_on_snapshot(request, {"fetched_at_utc": "x"}))
    assert out["analisis_crew"]["_crew_fallback"] is True
    assert out["analisis_crew"]["penjelasan"]


def test_failed_bmkg_fetch_is_missing_data_not_a_calm_day():
    """poskobanjir/main.py used to keep bmkg_alerts = [] when the BMKG fetch failed: the same as no alerts."""
    import subprocess
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    code = ("import json; from services.parser import build_realtime_snapshot as b; "
            "print(json.dumps([b([], {}, [], None)['bmkg_alerts'], b([], {}, [], [])['bmkg_alerts']]))")
    out = subprocess.run([sys.executable, "-c", code], cwd=root / "poskobanjir", capture_output=True, text=True,
                         check=True).stdout.strip().splitlines()[-1]
    assert json.loads(out) == [None, []]
    assert "bmkg_alerts = None" in (root / "poskobanjir" / "main.py").read_text(encoding="utf-8")
    snap = _snapshot(CALM)
    snap["bmkg_alerts"] = None
    assert _gap_level(snap) == "UNKNOWN"
    snap["bmkg_alerts"] = []  # fetched, no alerts: a calm day may still read SAFE
    assert _gap_level(snap) == "SAFE"
