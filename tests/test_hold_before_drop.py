"""The live status rises at once but drops only after two lower snapshots in a row (realtime_native.inference)."""

from realtime_native import inference as inf


def _run(levels, start_minute=0, step=15):
    inf._level_memory.clear()
    shown = []
    for i, level in enumerate(levels):
        minute = start_minute + i * step
        ts = f"2026-12-01T{minute // 60:02d}:{minute % 60:02d}:00+00:00"
        shown.append(inf._hold_before_drop(ts, level)[0])
    return shown


def test_a_rise_shows_at_once_and_a_drop_waits_one_snapshot():
    assert _run(["SAFE", "PRE_ALERT", "SAFE", "PRE_ALERT"]) == ["SAFE", "PRE_ALERT", "PRE_ALERT", "PRE_ALERT"]
    assert _run(["PRE_ALERT", "SAFE", "SAFE", "SAFE"]) == ["PRE_ALERT", "PRE_ALERT", "SAFE", "SAFE"]
    assert _run(["SAFE", "DANGER", "WARNING"]) == ["SAFE", "DANGER", "DANGER"]


def test_never_lower_than_the_engine_and_unknown_passes_through():
    raw = ["SAFE", "WARNING", "PRE_ALERT", "DANGER", "SAFE", "SAFE", "UNKNOWN", "SAFE"]
    shown = _run(raw)
    rank = inf._RANK
    assert all(rank.get(s, -1) >= rank.get(r, -1) for r, s in zip(raw, shown) if r in rank)
    assert shown[6] == "UNKNOWN"


def test_no_hold_across_a_long_gap_or_for_the_same_snapshot_twice():
    assert _run(["PRE_ALERT", "SAFE"], step=60) == ["PRE_ALERT", "SAFE"]
    inf._level_memory.clear()
    first = inf._hold_before_drop("2026-12-01T00:00:00+00:00", "PRE_ALERT")
    again = inf._hold_before_drop("2026-12-01T00:00:00+00:00", "PRE_ALERT")
    assert first == again == ("PRE_ALERT", None)
