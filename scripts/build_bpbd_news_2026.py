"""BPBD flood figures for 2026 quoted in the news, every month.

bpbd.jakarta.go.id posted no flood (genangan) updates for most of 2026, and
data/processed/bpbd_updates_2026.csv covers only 1-25 May. This script reads the cached
detik.com articles behind frontend/src/data/floodReports.json and
data/processed/news_flood_reports_2026_clean.csv and keeps each sentence that quotes BPBD
with a count of flooded RT (or names flooded RW/kelurahan), one row per article.

Writes data/processed/bpbd_news_2026.csv and prints a per-month summary.
Needs the article cache in data/raw/news/ (fetch_news_flood_days.py); nothing is fetched.
"""
from __future__ import annotations

import csv
import hashlib
import html
import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / "data" / "raw" / "news"
OUT = ROOT / "data" / "processed" / "bpbd_news_2026.csv"

RT = re.compile(r"(\d{1,4})\s*(?:RT|rukun tetangga)\b", re.I)
BPBD = re.compile(r"\bBPBD\b")


def body_text(url: str) -> str:
    path = CACHE / f"article_{hashlib.md5(url.encode()).hexdigest()[:16]}.html"
    if not path.exists():
        return ""
    raw = path.read_text(encoding="utf-8", errors="ignore")
    body = re.search(r'<div class="detail__body-text[^"]*">(.*?)<div class="detail__body-tag', raw, re.S)
    text = body.group(1) if body else ""
    text = re.sub(r'<table class="linksisip".*?</table>|<script.*?</script>|<style.*?</style>', " ", text, flags=re.S)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", text))).strip()


def sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+(?=[A-Z\"'])", text) if s.strip()]


def articles() -> dict[str, dict]:
    """url -> {date, time, title}, from the site's flood days and the cleaned 2026 news list."""
    out: dict[str, dict] = {}
    days = json.loads((ROOT / "frontend" / "src" / "data" / "floodReports.json").read_text(encoding="utf-8"))["days"]
    for day, info in days.items():
        for a in info.get("articles", []):
            out.setdefault(a["url"], {"date": day, "time": a.get("time", ""), "title": a["title"]})
    clean = ROOT / "data" / "processed" / "news_flood_reports_2026_clean.csv"
    if clean.exists():
        for r in csv.DictReader(clean.open(encoding="utf-8")):
            out.setdefault(r["url"], {"date": r["date"], "time": r.get("time", ""), "title": r["title"]})
    return out


def main() -> int:
    rows = []
    for url, a in sorted(articles().items(), key=lambda kv: (kv[1]["date"], kv[1]["time"])):
        if not a["date"].startswith("2026"):
            continue
        text = body_text(url)
        if not text:
            continue
        quotes = [s for s in sentences(text) if BPBD.search(s) and (RT.search(s) or re.search(r"\bRW\b|kelurahan", s, re.I))]
        if not quotes:
            continue
        counts = [int(m) for q in quotes for m in RT.findall(q)]
        rows.append({
            "date": a["date"], "time": a["time"], "title": a["title"], "url": url,
            "max_rt_quoted": max(counts) if counts else "",
            # One short sentence only: the article itself stays at its URL.
            "bpbd_quote": next((q for q in quotes if RT.search(q)), quotes[0])[:160],
        })
    with OUT.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    per_month: dict[str, dict] = defaultdict(lambda: {"days": set(), "articles": 0, "max_rt": 0})
    for r in rows:
        m = per_month[r["date"][:7]]
        m["days"].add(r["date"])
        m["articles"] += 1
        if r["max_rt_quoted"] != "":
            m["max_rt"] = max(m["max_rt"], r["max_rt_quoted"])
    print(f"{len(rows)} articles quoting BPBD -> {OUT.relative_to(ROOT)}")
    for month in sorted(per_month):
        m = per_month[month]
        print(f"{month}: {len(m['days'])} days, {m['articles']} articles, largest {m['max_rt']} RT")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
