"""A restart must not serve an old snapshot file: startup restores Supabase's latest (services.snapshot_refresh)."""
import asyncio
import json

import db.snapshot_repository as repo
from services.snapshot_refresh import restore_latest


def _run(monkeypatch, saved, tmp_path, local=None):
    async def fake_load():
        if isinstance(saved, Exception):
            raise saved
        return saved

    monkeypatch.setattr(repo, "load_latest_snapshot", fake_load)
    path = tmp_path / "clean" / "realtime_snapshot.json"
    if local is not None:
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps(local), encoding="utf-8")
    return asyncio.run(restore_latest(path)), path


def test_newer_saved_snapshot_replaces_old_file(monkeypatch, tmp_path):
    wrote, path = _run(monkeypatch, {"fetched_at_utc": "2026-12-16T02:48:00+00:00", "poskobanjir": [1]}, tmp_path,
                       local={"fetched_at_utc": "2026-10-29T07:10:01+00:00"})
    assert wrote
    assert json.loads(path.read_text(encoding="utf-8"))["fetched_at_utc"].startswith("2026-12-16")


def test_missing_file_is_written(monkeypatch, tmp_path):
    wrote, path = _run(monkeypatch, {"fetched_at_utc": "2026-12-16T02:48:00Z"}, tmp_path)
    assert wrote and path.exists()


def test_newer_local_file_is_kept(monkeypatch, tmp_path):
    wrote, path = _run(monkeypatch, {"fetched_at_utc": "2026-12-16T02:00:00+00:00"}, tmp_path,
                       local={"fetched_at_utc": "2026-12-16T02:48:00+00:00"})
    assert not wrote
    assert json.loads(path.read_text(encoding="utf-8"))["fetched_at_utc"].endswith("02:48:00+00:00")


def test_supabase_failure_never_raises(monkeypatch, tmp_path):
    wrote, path = _run(monkeypatch, RuntimeError("down"), tmp_path)
    assert not wrote and not path.exists()
    wrote, _ = _run(monkeypatch, None, tmp_path)
    assert not wrote
