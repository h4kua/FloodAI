"""Back up Supabase ``realtime_snapshot_store`` (the live history: ``history:*``, ``decision:*``, ``latest``,
``daily_state``) to ``data/raw/backup/snapshot_store_YYYY-MM.jsonl.gz``, one file per month of ``fetched_at``.

The free Supabase tier keeps no backups, and these rows are the thesis validation data. Read only. A finished month
whose file exists is skipped; the current month (and any month without a file) is downloaded again in full.

    python scripts/backup_snapshot_store.py
"""
from __future__ import annotations

import gzip
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

_PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(_PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT))

BACKUP_DIR = _PROJECT_ROOT / "data" / "raw" / "backup"
TABLE = "realtime_snapshot_store"
PAGE = 500


def months(first: str, now: datetime) -> list[str]:
    """'YYYY-MM' from the month of ``first`` (an ISO time) through ``now``'s month."""
    y, m = int(first[:4]), int(first[5:7])
    out = []
    while (y, m) <= (now.year, now.month):
        out.append(f"{y:04d}-{m:02d}")
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def month_bounds(month: str) -> tuple[str, str]:
    y, m = int(month[:4]), int(month[5:7])
    nxt = f"{y + 1:04d}-01" if m == 12 else f"{y:04d}-{m + 1:02d}"
    return f"{month}-01T00:00:00+00:00", f"{nxt}-01T00:00:00+00:00"


def fetch_month(client, month: str) -> list[dict]:
    lo, hi = month_bounds(month)
    rows, offset = [], 0
    while True:
        batch = (client.table(TABLE).select("*").gte("fetched_at", lo).lt("fetched_at", hi)
                 .order("id").range(offset, offset + PAGE - 1).execute().data or [])
        rows += batch
        if len(batch) < PAGE:
            return rows
        offset += PAGE


def main() -> int:
    from dotenv import load_dotenv

    load_dotenv(_PROJECT_ROOT / ".env", override=False)
    from db.supabase_client import get_supabase_client

    client = get_supabase_client()
    first = client.table(TABLE).select("fetched_at").order("fetched_at").limit(1).execute().data
    if not first:
        print("table empty")
        return 1
    now = datetime.now(timezone.utc)
    current = f"{now.year:04d}-{now.month:02d}"
    BACKUP_DIR.mkdir(parents=True, exist_ok=True)
    total = 0
    for month in months(first[0]["fetched_at"], now):
        path = BACKUP_DIR / f"snapshot_store_{month}.jsonl.gz"
        if month != current and path.exists():
            print(f"{month}: kept {path.name}")
            continue
        rows = fetch_month(client, month)
        tmp = path.with_suffix(".tmp")
        with gzip.open(tmp, "wt", encoding="utf-8") as fh:
            for row in rows:
                fh.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
        tmp.replace(path)
        total += len(rows)
        print(f"{month}: {len(rows)} rows -> {path.name} ({path.stat().st_size / 1e6:.1f} MB)")
    print(f"downloaded {total} rows into {BACKUP_DIR}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
