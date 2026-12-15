#!/usr/bin/env python
"""
Demo replay: one stored live snapshot, run through the served code as it was at that moment, saved as the
/predict/realtime-native response the website reads. The website plays it with ?replay=<name>, without the API.

Reads the `history:<fetched_at>` row from Supabase (read only), recomputes that day's daily model as of the
snapshot time (IMERG through then; nothing is written back: the daily state upsert is switched off here), and
calls predict_realtime_native(as_of=...) like scripts/live_validation.py does.

Usage (repo root, needs .env with Supabase and EARTHDATA_TOKEN):
  python scripts/build_demo_replay.py --at 2026-12-13T08:58 --name 2026-12-13
Writes frontend/public/replay/<name>.json.
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

OUT_DIR = _ROOT / "frontend" / "public" / "replay"


def history_row(at: datetime) -> dict:
    from db.supabase_client import get_supabase_client

    rows = (get_supabase_client().table("realtime_snapshot_store").select("fetched_at,snapshot")
            .like("id", "history:%").gte("fetched_at", at.isoformat())
            .lt("fetched_at", (at + timedelta(minutes=15)).isoformat()).order("fetched_at").limit(1).execute().data)
    if not rows:
        raise SystemExit(f"no history row in the 15 minutes from {at.isoformat()}")
    return rows[0]["snapshot"]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("--at", required=True, help="UTC time of the snapshot, e.g. 2026-12-13T08:58")
    parser.add_argument("--name", required=True, help="file name under frontend/public/replay/")
    args = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    from dotenv import load_dotenv

    load_dotenv(_ROOT / ".env")
    from realtime_native import daily_model, inference

    snapshot = history_row(datetime.fromisoformat(args.at).replace(tzinfo=timezone.utc))
    as_of = datetime.fromisoformat(snapshot["fetched_at_utc"])
    daily_model._save_state = lambda state: None  # replay only: never overwrite the live daily state row
    daily_model.refresh(now=as_of)

    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "clean" / "realtime_snapshot.json"
        path.parent.mkdir()
        path.write_text(json.dumps(snapshot, ensure_ascii=False), encoding="utf-8")
        result = inference.predict_realtime_native(path, persist_history=False, as_of=as_of)

    result["replay"] = {"name": args.name, "snapshot_fetched_at": snapshot["fetched_at_utc"],
                        "built_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out = OUT_DIR / f"{args.name}.json"
    out.write_text(json.dumps(result, ensure_ascii=False, default=str), encoding="utf-8")
    d = result.get("decision") or {}
    print(f"{out}: {result.get('risk_level')} via {d.get('layer')}, daily chance "
          f"{(result.get('daily_model') or {}).get('city_probability')}, {len(result.get('stations') or [])} posts")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
