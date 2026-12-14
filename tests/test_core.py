import datetime as dt

from lead_quality_gate.core import check_rows, parse_date


def test_parse_date_accepts_common_formats():
    assert parse_date("2026-12-01") == dt.date(2026, 12, 1)
    assert parse_date("01 Dec 2026") == dt.date(2026, 12, 1)
    assert parse_date("not a date") is None


def test_good_trigger_passes_and_weak_signal_fails():
    rows = [
        {"business": "Northstar Studio", "signal": "opened a new outlet and is hiring", "signal_date": "2026-12-01", "pay_evidence": "three outlets", "phone": "555-0101"},
        {"business": "Harbor Goods", "signal": "30 reviews and no website", "signal_date": "2026-12-10", "pay_evidence": "", "phone": "555-0102"},
    ]
    result = check_rows(rows, today=dt.date(2026, 12, 14))
    assert result[0][1] == []
    assert "signal is only reviews/rating/no-website" in result[1][1]


def test_duplicate_phone_fails_both_businesses():
    rows = [
        {"business": "One", "signal": "raised seed funding", "signal_date": "2026-12-10", "phone": "555-0101"},
        {"business": "Two", "signal": "raised seed funding", "signal_date": "2026-12-10", "phone": "555-0101"},
    ]
    results = check_rows(rows, today=dt.date(2026, 12, 14))
    assert all("phone shared by 2 different businesses" in reasons for _, reasons in results)
