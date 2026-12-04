#!/usr/bin/env python
"""
Flood days reported in the news, for the Riwayat "Rekam jejak" (track record): the site's live status set against
reports from outside it.

Reads data/processed/news_flood_reports_2026.csv (scripts/fetch_news_flood_days.py: detik.com reports quoting BPBD,
mapped to the 42 model kecamatan, with each report's publication time in WIB). Keeps only reports whose title names
Jakarta or a Jakarta place (the search also returns other cities: Kendari, Padang). The page shows the titles, not
the kecamatan: an article names places that did not flood (posts, officials' offices). Writes
frontend/src/data/floodReports.json:
  {generated, source, through, days: {"YYYY-MM-DD": {first: "HH:MM", articles: [{title, url, time}]}}}
`through` is the last day the news was checked: the day before the CSV was written. The page must not read a later
day as "no flood reported".

The site shows a new month only after this file is rebuilt and the frontend redeployed.
Usage (repo root):
  python scripts/fetch_news_flood_days.py --start 2026-01 --end <month> --out data/processed/news_flood_reports_2026.csv
  python scripts/build_flood_reports.py
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

_ROOT = Path(__file__).resolve().parents[1]
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from scripts.fetch_news_flood_days import JAKARTA, WIB, place_index  # noqa: E402

NEWS = _ROOT / "data" / "processed" / "news_flood_reports_2026.csv"
OUT = _ROOT / "frontend" / "src" / "data" / "floodReports.json"
MAX_ARTICLES = 3
ORDINARY_WORDS = {"tengah", "gunung", "karet"}


def jakarta_title(title: str, places: re.Pattern) -> bool:
    """The title itself names Jakarta or a Jakarta kecamatan/kelurahan (the article text alone is not enough)."""
    return bool(JAKARTA.search(title) or places.search(title))


# Celebrity and lifestyle sections tell stories about floods, not reports of one (hot.detik.com, 20 Nov 2026: a singer's
# house "floods every year").
NOT_NEWS = re.compile(r"^https://(hot|wolipop|food|travel|health|oto|sport|inet)\.detik\.com/")


def build(news: pd.DataFrame, places: re.Pattern) -> dict:
    news = news[news["title"].map(lambda t: jakarta_title(str(t), places)) & ~news["url"].str.match(NOT_NEWS)]
    days = {}
    for date, g in news.sort_values(["date", "time"]).groupby("date"):
        arts = g.drop_duplicates("url")
        days[str(date)] = {
            "first": arts["time"].iloc[0],
            "articles": [{"title": r.title, "url": r.url, "time": r.time} for r in arts.head(MAX_ARTICLES).itertuples()],
        }
    return days


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
    parser.add_argument("--news", default=str(NEWS))
    parser.add_argument("--out", default=str(OUT))
    args = parser.parse_args()

    path = Path(args.news)
    news = pd.read_csv(path, dtype=str)
    if "time" not in news:
        raise SystemExit(f"{path} has no time column: rerun scripts/fetch_news_flood_days.py")
    # Kelurahan named like ordinary words ("Anomali Banjir di Tengah Kemarau", 19 Jul 2026, was about Sumatra).
    names = sorted(set(place_index()) - ORDINARY_WORDS, key=len, reverse=True)
    places = re.compile(r"\b(" + "|".join(map(re.escape, names)) + r")\b", re.I)
    written = datetime.fromtimestamp(path.stat().st_mtime, WIB)
    out = {
        "generated": written.strftime("%Y-%m-%dT%H:%M+07:00"),
        "source": "detik.com (mengutip BPBD DKI)",
        "through": (written.date() - timedelta(days=1)).isoformat(),
        "days": build(news, places),
    }
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(out['days'])} flood days, checked through {out['through']} -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
