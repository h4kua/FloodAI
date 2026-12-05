from datetime import date, datetime

from scripts.build_flood_reports import checked_through
from scripts.fetch_news_flood_days import WIB


def test_news_fetched_before_noon_leaves_yesterday_unchecked():
    # An evening flood is often first reported the next morning (5 Dec 2026 Kali Krukut, fetched 6 Dec 02:35 WIB).
    assert checked_through(datetime(2026, 12, 6, 2, 35, tzinfo=WIB)) == date(2026, 12, 4)
    assert checked_through(datetime(2026, 12, 6, 12, 0, tzinfo=WIB)) == date(2026, 12, 5)
