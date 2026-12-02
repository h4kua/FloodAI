"""Holes in Giovanni's IMERG series are read from the GES DISC files, once per day that has holes, and a half-hour
the files do not serve either is not asked for again until HOLE_RETRY has passed."""

import pandas as pd

from realtime_native import daily_model as dm


def _series(start, end, skip=()):
    idx = pd.date_range(start, end, freq="30min", tz="UTC", inclusive="left")
    return pd.Series([0.0 if ts not in skip else float("nan") for ts in idx], index=idx)


def test_holes_are_filled_per_day_and_misses_are_remembered(monkeypatch):
    dm._file_cache.clear()
    dm._hole_misses.clear()
    start = pd.Timestamp("2026-11-20 17:00", tz="UTC")
    end = pd.Timestamp("2026-11-30 06:00", tz="UTC")
    served = pd.Timestamp("2026-11-25 03:00", tz="UTC")
    missing = pd.Timestamp("2026-11-26 10:30", tz="UTC")
    rates = {"c": _series(start, end - pd.Timedelta(days=1), skip={served, missing})}
    calls = []

    def fake_fetch(cells, s, e, *, cache=None, only=None, **_):
        calls.append(sorted(only) if only is not None else None)
        if only and served in only:
            cache[served] = {"c": 4.0}
        return {c: pd.Series({ts: v[c] for ts, v in cache.items() if s <= ts < e}, dtype=float) for c in cells}

    monkeypatch.setattr(dm, "fetch_recent", fake_fetch)
    out = dm._with_recent_files(dict(rates), ["c"], start, end)
    assert out["c"].loc[served] == 4.0                       # read from the files
    assert pd.isna(out["c"].get(missing, float("nan")))       # not served anywhere
    assert [len(c) for c in calls if c is not None] == [1, 1]  # one call per day with a hole
    assert missing in dm._hole_misses and served not in dm._hole_misses

    calls.clear()
    dm._with_recent_files(dict(rates), ["c"], start, end)
    assert all(missing not in c for c in calls if c is not None)  # the miss is not asked for again


def test_failed_request_does_not_block_holes(monkeypatch):
    """A request that fails (network error) says nothing about the files: those holes are tried again next refresh."""
    dm._file_cache.clear()
    dm._hole_misses.clear()
    start = pd.Timestamp("2026-11-20 17:00", tz="UTC")
    end = pd.Timestamp("2026-11-30 06:00", tz="UTC")
    holes = {pd.Timestamp("2026-11-25 03:00", tz="UTC"), pd.Timestamp("2026-11-26 10:30", tz="UTC")}
    rates = {"c": _series(start, end - pd.Timedelta(days=1), skip=holes)}

    def failing_fetch(*_a, **_k):
        raise dm.ImergUnavailable("GES DISC request failed: ConnectionError")

    monkeypatch.setattr(dm, "fetch_recent", failing_fetch)
    dm._with_recent_files(dict(rates), ["c"], start, end)
    assert not (holes & set(dm._hole_misses))
