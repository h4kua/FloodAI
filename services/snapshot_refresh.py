"""
Fresh realtime-snapshot builder.

Reuses the canonical poskobanjir ingestion pipeline (poskobanjir/main.py) to build
a snapshot with the EXACT same shape as the bundled realtime_snapshot.json, then
hands it to the Supabase snapshot repository.

Why a subprocess instead of an in-process import: poskobanjir/ is a self-contained
sub-project whose modules use bare imports (``from config import …``,
``from services.fetcher import …``) that assume poskobanjir/ is the sys.path root.
Those top-level names collide with the FastAPI app's own ``config``/``services``
packages, so it cannot be imported here. Running it as a subprocess (cwd=poskobanjir/)
respects its import root and reuses the builder verbatim — guaranteeing format parity
with zero duplicated fetch/parse logic.

build_fresh_snapshot() never raises: on any failure it returns an empty-but-shaped
snapshot stamped with the current UTC time.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import sys
from datetime import datetime, timedelta, timezone

from utils.paths import DEFAULT_REALTIME_SNAPSHOT, PROJECT_ROOT

logger = logging.getLogger("flood.snapshot_refresh")

_POSKOBANJIR_DIR = PROJECT_ROOT / "poskobanjir"
_POSKOBANJIR_ENTRY = "main.py"

# Internal build budget. The /internal/refresh-snapshot endpoint applies its own
# (larger) overall timeout; this caps just the subprocess so a hung upstream fetch
# cannot block indefinitely.
# 120s allows for sequential BMKG alert-detail fetches from Railway (US→Indonesia
# latency means 14 alerts × ~4s each ≈ 56s, well within the old 40s budget).
_BUILD_TIMEOUT_S = 120.0

_SNAPSHOT_KEYS = (
    "fetched_at_utc",
    "location",
    "openweather",
    "poskobanjir",
    "bmkg_alerts",
    "bmkg_feed",
    "summary",
    "source_attribution",
)


def _empty_snapshot() -> dict:
    """An empty-but-correctly-shaped snapshot stamped with the current UTC time."""
    return {
        "fetched_at_utc": datetime.now(timezone.utc).isoformat(),
        "location": "",
        "openweather": {},
        "poskobanjir": [],
        "bmkg_alerts": [],
        "bmkg_feed": [],
        "summary": {},
        "source_attribution": {},
    }


# DSDA keeps serving a post's last reading after the post stops reporting. Rumah Jaga Kali Asin (Muara Angke)
# kept its 15 Nov 17:35 reading (294.6 cm, Siaga 2) in the feed until 22 Nov; P.A. Karet 1 and Kaliduri send
# "0001-01-01" with 0 cm. 5 Nov-3 Dec 2026: 3.8 % of readings were > 3 h behind the newest one, 238 of them at
# Siaga 3+. Such posts leave the snapshot (kept under "poskobanjir_stale"), so no rule, layer, map or
# Riwayat reads them; the layer counts a missing post as normal, as in training.
_STALE_AFTER = timedelta(hours=3)


def _reading_time(record: dict) -> datetime | None:
    text = str(record.get("tanggal") or "").strip()
    if not text:
        return None
    try:
        ts = datetime.fromisoformat(text)
    except ValueError:
        return None
    if ts.year < 2000:
        return datetime.min.replace(tzinfo=timezone.utc)  # the feed's "no reading" placeholder
    return ts if ts.tzinfo else ts.replace(tzinfo=timezone(timedelta(hours=7)))  # naive = WIB


def drop_stale_posts(snapshot: dict) -> dict:
    """Move posts whose reading is > 3 h older than the snapshot's newest reading to poskobanjir_stale.
    A post without a readable time stays (nothing to judge it by)."""
    posts = snapshot.get("poskobanjir")
    if not isinstance(posts, list) or not posts:
        return snapshot
    times = [_reading_time(p) if isinstance(p, dict) else None for p in posts]
    real = [t for t in times if t is not None and t.year >= 2000]
    if not real:
        return snapshot
    newest = max(real)
    fresh, stale = [], []
    for post, t in zip(posts, times):
        (stale if t is not None and newest - t > _STALE_AFTER else fresh).append(post)
    return {**snapshot, "poskobanjir": fresh, "poskobanjir_stale": stale}


def summarize_sources(snapshot: dict) -> dict:
    """
    Derive per-source success from snapshot content. Returns
    ``{"ok": [...], "failed": [...]}`` over {"openweather","poskobanjir","bmkg"}.
    Logs each failed source at WARNING.
    """
    ow = snapshot.get("openweather")
    pos = snapshot.get("poskobanjir")
    feed = snapshot.get("bmkg_feed")
    alerts = snapshot.get("bmkg_alerts")

    status = {
        "openweather": isinstance(ow, dict) and bool(ow),
        "poskobanjir": isinstance(pos, list) and bool(pos),
        "bmkg": bool(feed) or bool(alerts),
    }
    ok = [name for name, good in status.items() if good]
    failed = [name for name, good in status.items() if not good]
    for name in failed:
        logger.warning("snapshot_source_failed source=%s", name)
    return {"ok": ok, "failed": failed}


def _mtime(path) -> float:
    try:
        return os.path.getmtime(path)
    except OSError:
        return 0.0


async def build_fresh_snapshot() -> dict:
    """
    Build a fresh snapshot by running the poskobanjir pipeline as a subprocess and
    reading the file it writes. Never raises.

    Returns the freshly built snapshot dict, or an empty-but-shaped snapshot (with a
    current ``fetched_at_utc``) when the build fails or does not produce a new file
    (e.g. the upstream poskobanjir source returned nothing, which makes the canonical
    pipeline abort before writing).
    """
    mtime_before = _mtime(DEFAULT_REALTIME_SNAPSHOT)

    try:
        proc = await asyncio.create_subprocess_exec(
            sys.executable,
            _POSKOBANJIR_ENTRY,
            cwd=str(_POSKOBANJIR_DIR),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=os.environ.copy(),
        )
        try:
            stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=_BUILD_TIMEOUT_S)
        except asyncio.TimeoutError:
            proc.kill()
            await proc.wait()
            logger.warning("snapshot_build_timeout timeout_s=%s", _BUILD_TIMEOUT_S)
            return _empty_snapshot()

        if proc.returncode != 0:
            tail = (stderr or b"").decode("utf-8", "replace")[-500:]
            logger.warning(
                "snapshot_build_nonzero_exit code=%s stderr_tail=%s", proc.returncode, tail
            )
            # fall through: the file may still be stale; mtime check below decides.
    except Exception as exc:  # noqa: BLE001 — builder must never raise.
        logger.warning("snapshot_build_subprocess_failed error_type=%s error=%s", type(exc).__name__, exc)
        return _empty_snapshot()

    # The canonical pipeline aborts (without writing) when all data sources fail.
    # If the file's mtime did not advance, fall back to the last Supabase snapshot
    # rather than returning an empty snapshot — this keeps the API responsive during
    # transient outages (TMA offline, OpenWeather rate-limit, etc.).
    if _mtime(DEFAULT_REALTIME_SNAPSHOT) <= mtime_before:
        logger.warning("snapshot_build_no_fresh_file path=%s — trying Supabase fallback", str(DEFAULT_REALTIME_SNAPSHOT))
        try:
            from db.snapshot_repository import _load_latest_snapshot_sync
            cached = _load_latest_snapshot_sync()
            if cached and isinstance(cached, dict) and cached.get("fetched_at_utc"):
                logger.info("snapshot_build_using_supabase_fallback fetched_at=%s", cached.get("fetched_at_utc"))
                return cached
        except Exception as _fb_exc:
            logger.warning("snapshot_build_supabase_fallback_failed error=%s", _fb_exc)
        return _empty_snapshot()

    try:
        with open(DEFAULT_REALTIME_SNAPSHOT, encoding="utf-8") as fh:
            snapshot = json.load(fh)
    except (OSError, ValueError) as exc:
        logger.warning("snapshot_build_read_failed error_type=%s error=%s", type(exc).__name__, exc)
        return _empty_snapshot()

    if not isinstance(snapshot, dict) or not snapshot.get("fetched_at_utc"):
        logger.warning("snapshot_build_invalid_shape")
        return _empty_snapshot()

    # Guarantee every expected key is present (shape parity), without overwriting
    # values the canonical builder produced.
    empty = _empty_snapshot()
    for key in _SNAPSHOT_KEYS:
        snapshot.setdefault(key, empty[key])
    snapshot = drop_stale_posts(snapshot)
    if snapshot.get("poskobanjir_stale"):  # logged here only: history readers call drop_stale_posts per row
        logger.info("snapshot_stale_posts n=%s names=%s", len(snapshot["poskobanjir_stale"]),
                    [str(p.get("nama_pintu_air")) for p in snapshot["poskobanjir_stale"]][:10])
    return snapshot
