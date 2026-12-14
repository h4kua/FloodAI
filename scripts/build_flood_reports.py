#!/usr/bin/env python
"""
Flood days reported in the news, for the Riwayat "Rekam jejak" (track record): the site's live status set against
reports from outside it.

Reads data/processed/news_flood_reports_2026.csv (scripts/fetch_news_flood_days.py: detik.com reports quoting BPBD,
mapped to the 42 model kecamatan, with each report's publication time in WIB). Keeps only reports whose title names
Jakarta or a Jakarta place (the search also returns other cities: Kendari, Padang). The page shows the titles, not
the kecamatan: an article names places that did not flood (posts, officials' offices). Writes
frontend/src/data/floodReports.json:
  {generated, source, through, days: {"YYYY-MM-DD": {first: "HH:MM", articles: [{title, url, time}], onset?: {time, id, en, url},
                                                     areas?: {names: [...], from: "bpbd" | "titles"}}}}
Areas: the kelurahan BPBD listed for that day where an article quotes them (AREAS, read by hand), else the places the
titles themselves name (never the article text, which names posts and offices that did not flood).
`through` is the last day the news was checked: the day before the CSV was written (two days before when written
before 12:00 WIB, as an evening flood is often reported only the next morning). The page must not read a later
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

from scripts.fetch_news_flood_days import INFRA, JAKARTA, WIB, place_index  # noqa: E402

NEWS = _ROOT / "data" / "processed" / "news_flood_reports_2026.csv"
OUT = _ROOT / "frontend" / "src" / "data" / "floodReports.json"
MAX_ARTICLES = 3
ORDINARY_WORDS = {"tengah", "gunung", "karet"}


def jakarta_title(title: str, places: re.Pattern) -> bool:
    """The title itself names Jakarta or a Jakarta kecamatan/kelurahan (the article text alone is not enough)."""
    return bool(JAKARTA.search(title) or places.search(title))


# When the flooding began, where an article quotes an official time (read by hand from the cached articles: most give
# only the state at a time, "hingga pukul 20.00 tergenang", or the report time). The Rekam jejak measures the site's
# lead against this when it exists, else against the first report.
ONSET = {
    "2026-12-01": {
        "time": "20:00",
        "what_id": "Kali Krukut meluap menurut BPBD",
        "what_en": "Kali Krukut overflowed according to BPBD",
        "id": "Kali Krukut meluap pukul 20.00 WIB menurut BPBD. Warga Pondok Labu menyebut genangan sudah ada sejak sore.",
        "en": "Kali Krukut overflowed at 20:00 WIB according to BPBD. Pondok Labu residents say the water was already there in the afternoon.",
        "url": "https://news.detik.com/berita/d-8779397/sudah-surut-banjir-di-tb-simatupang-dipicu-luapan-kali-krukut",
    },
    "2026-12-13": {
        "time": "13:50",
        "what_id": "air mulai naik di Pondok Labu menurut BPBD",
        "what_en": "the water started rising in Pondok Labu according to BPBD",
        "id": "Genangan di Pondok Labu mulai pukul 13.50 WIB menurut BPBD, lalu meluas ke 32 RT di Jakarta Selatan.",
        "en": "Flooding in Pondok Labu began at 13:50 WIB according to BPBD, then spread to 32 RT in South Jakarta.",
        "url": "https://news.detik.com/berita/d-8796334/sejumlah-wilayah-di-jaksel-banjir-tinggi-air-di-pondok-labu-capai-80-cm",
    },
}


# The kelurahan BPBD listed as flooded, where an article quotes the list (read by hand from the cached articles).
AREAS = {
    "2026-11-24": ["Cibubur", "Pekayon"],
    "2026-12-01": ["Pondok Labu", "Jagakarsa"],
    "2026-12-02": ["Pondok Labu"],
    "2026-12-13": ["Petogogan", "Cipete Utara", "Cipete Selatan", "Cilandak Timur", "Pondok Labu"],
}
WILAYAH = re.compile(r"(?i)\b(jakarta (?:selatan|barat|timur|utara|pusat)|jaksel|jakbar|jaktim|jakut|jakpus)\b")
# Neighbourhoods named in news that are not kelurahan; matched first so "Muara Angke" (in Pluit) is not read as the
# kelurahan Angke (Tambora, 27 Nov 2026).
NEIGHBOURHOODS = re.compile(r"(?i)\b(muara angke|muara baru|kampung pulo)\b")
WILAYAH_NAME = {"jaksel": "Jakarta Selatan", "jakbar": "Jakarta Barat", "jaktim": "Jakarta Timur",
                "jakut": "Jakarta Utara", "jakpus": "Jakarta Pusat"}


def title_areas(titles, places: re.Pattern) -> list[str]:
    """Places the titles name, kelurahan/kecamatan first, then the wilayah ("Jaksel" -> "Jakarta Selatan"). River and
    post names are cut first: "Kali Krukut Meluap" names a river, not the kelurahan Krukut."""
    found, wil = [], []
    for title in titles:
        clean = INFRA.sub(" ", str(title))
        for m in NEIGHBOURHOODS.finditer(clean):
            name = " ".join(w.capitalize() for w in m.group(0).split())
            if name not in found:
                found.append(name)
        clean = NEIGHBOURHOODS.sub(" ", clean)
        for m in places.finditer(clean):
            name = " ".join(w.capitalize() for w in m.group(0).split())
            if name.lower() not in (f.lower() for f in found):
                found.append(name)
        for m in WILAYAH.finditer(clean):
            name = WILAYAH_NAME.get(m.group(0).lower(), " ".join(w.capitalize() for w in m.group(0).split()))
            if name not in wil:
                wil.append(name)
    return found + [w for w in wil if w not in found]


# Celebrity and lifestyle sections tell stories about floods, not reports of one (hot.detik.com, 20 Nov 2026: a singer's
# house "floods every year").
NOT_NEWS = re.compile(r"^https://(hot|wolipop|food|travel|health|oto|sport|inet)\.detik\.com/")
# Articles about where floods could happen, not about one that did ("12 Titik Rawan Banjir di Kebayoran Baru", 7 Dec 2026).
NOT_A_REPORT = re.compile(r"titik rawan|rawan banjir|potensi banjir|antisipasi banjir", re.I)


def build(news: pd.DataFrame, places: re.Pattern) -> dict:
    news = news[news["title"].map(lambda t: jakarta_title(str(t), places)) & ~news["url"].str.match(NOT_NEWS)
                & ~news["title"].str.contains(NOT_A_REPORT, na=False)]
    days = {}
    for date, g in news.sort_values(["date", "time"]).groupby("date"):
        arts = g.drop_duplicates("url")
        days[str(date)] = {
            "first": arts["time"].iloc[0],
            "articles": [{"title": r.title, "url": r.url, "time": r.time} for r in arts.head(MAX_ARTICLES).itertuples()],
        }
        if str(date) in ONSET:
            days[str(date)]["onset"] = ONSET[str(date)]
        if str(date) in AREAS:
            days[str(date)]["areas"] = {"names": AREAS[str(date)], "from": "bpbd"}
        elif names := title_areas(arts["title"], places):
            days[str(date)]["areas"] = {"names": names, "from": "titles"}
    return days


def checked_through(written: datetime):
    """Last day the news can be read as complete: the day before, once that day's next morning is over. A flood in the
    evening is often first reported the next morning (the 6 Dec 2026 02:35 WIB fetch had nothing yet on the 5 Dec
    evening Kali Krukut rise)."""
    return written.date() - timedelta(days=1 if written.hour >= 12 else 2)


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
        "through": checked_through(written).isoformat(),
        "days": build(news, places),
    }
    Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(out['days'])} flood days, checked through {out['through']} -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
