from datetime import date, datetime

import re

import pandas as pd

from scripts.build_flood_reports import build, checked_through, title_areas
from scripts.fetch_news_flood_days import WIB


def test_news_fetched_before_noon_leaves_yesterday_unchecked():
    # An evening flood is often first reported the next morning (5 Dec 2026 Kali Krukut, fetched 6 Dec 02:35 WIB).
    assert checked_through(datetime(2026, 12, 6, 2, 35, tzinfo=WIB)) == date(2026, 12, 4)
    assert checked_through(datetime(2026, 12, 6, 12, 0, tzinfo=WIB)) == date(2026, 12, 5)


def test_areas_come_from_the_titles_and_never_from_a_river_name():
    places = re.compile(r"\b(pondok labu|krukut|petogogan)\b", re.I)
    titles = ["Kali Krukut Meluap, 32 RT di Jaksel Banjir", "Sejumlah Wilayah di Jaksel Banjir, Tinggi Air di Pondok Labu Capai 80 Cm"]
    assert title_areas(titles, places) == ["Pondok Labu", "Jakarta Selatan"]
    angke = re.compile(r"\b(angke)\b", re.I)  # kelurahan Angke is in Tambora; Muara Angke is in Pluit
    assert title_areas(["Banjir Rob di Muara Angke, Polisi Siapkan Perahu Karet"], angke) == ["Muara Angke"]


def test_bpbd_list_wins_over_title_places_and_flood_prone_articles_are_dropped():
    places = re.compile(r"\b(pondok labu|kebayoran baru)\b", re.I)
    news = pd.DataFrame([
        {"date": "2026-12-13", "time": "16:40", "url": "https://news.detik.com/a", "title": "Banjir di Pondok Labu Jakarta"},
        {"date": "2026-12-07", "time": "10:00", "url": "https://news.detik.com/b", "title": "12 Titik Rawan Banjir di Kebayoran Baru"},
        {"date": "2026-03-08", "time": "09:00", "url": "https://news.detik.com/c", "title": "Banjir Rendam Pondok Labu Jaksel"},
    ])
    days = build(news, places)
    assert "2026-12-07" not in days
    assert days["2026-12-13"]["areas"]["from"] == "bpbd" and "Petogogan" in days["2026-12-13"]["areas"]["names"]
    assert days["2026-03-08"]["areas"] == {"names": ["Pondok Labu", "Jakarta Selatan"], "from": "titles"}
