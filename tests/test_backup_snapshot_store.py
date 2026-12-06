from datetime import datetime, timezone

from scripts.backup_snapshot_store import month_bounds, months


def test_months_cross_the_year():
    assert months("2026-11-05T10:00:00+00:00", datetime(2027, 2, 3, tzinfo=timezone.utc)) == [
        "2026-11", "2026-12", "2027-01", "2027-02"]


def test_month_bounds_december_rolls_over():
    assert month_bounds("2026-12") == ("2026-12-01T00:00:00+00:00", "2027-01-01T00:00:00+00:00")
    assert month_bounds("2026-11")[1] == "2026-12-01T00:00:00+00:00"
