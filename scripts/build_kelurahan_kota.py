"""Kelurahan name -> kota for every kelurahan BPBD recorded a flood in, 2013-2025.

kelurahan_flood_history.json holds 244 kelurahan (2020-2025 sources); the BPBD events of 2013-2025
(data/processed/events_clean.csv) name 282, with spelling variants (Balimester / Bali Mester, Pengadegan /
Pangadegan). Each name gets the kota its recorded kecamatan most often belongs to, from the official
kecamatan table (services/bnpb_context.kota_of_kecamatan), never the rows' own kota column (BPBD files whole
South Jakarta kecamatan under Jakarta Barat). services/bnpb_context maps BNPB/InaRISK place names with it.

    python scripts/build_kelurahan_kota.py
Output: data/bundled/kelurahan_kota.json
"""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from services.bnpb_context import kota_of_kecamatan  # noqa: E402

SRC = ROOT / "data" / "processed" / "events_clean.csv"
DST = ROOT / "data" / "bundled" / "kelurahan_kota.json"


def build() -> dict:
    events = pd.read_csv(SRC, usecols=["kelurahan", "kecamatan"]).dropna()
    events["name"] = events["kelurahan"].astype(str).str.lower().str.replace(r"\s+", " ", regex=True).str.strip()
    events = events[events["name"].str.contains(r"[a-z]", regex=True)]  # drops "0" and other placeholders
    out, skipped = {}, []
    for name, rows in events.groupby("name"):
        kotas = rows["kecamatan"].map(kota_of_kecamatan).dropna()  # misspelt kecamatan ("Pesanggarahan") drop out
        kota = kotas.mode().iloc[0] if len(kotas) else None
        (out.__setitem__(name, kota) if kota else skipped.append(name))
    return {"_meta": {"source": SRC.name, "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                      "note": "kota its recorded kecamatan most often belongs to", "skipped": skipped},
            "kelurahan": dict(sorted(out.items()))}


if __name__ == "__main__":
    table = build()
    DST.write_text(json.dumps(table, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(table['kelurahan'])} names -> {DST.relative_to(ROOT)}; skipped {table['_meta']['skipped']}")
    assert all(re.fullmatch(r"Jakarta (Barat|Pusat|Selatan|Timur|Utara)|Kepulauan Seribu", k)
               for k in table["kelurahan"].values())
