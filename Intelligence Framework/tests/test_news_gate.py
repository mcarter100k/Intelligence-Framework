"""
test_news_gate.py

Pins news_gate.covered_through, the calendar's coverage rule used by the
gold week-ahead plan: the ForexFactory feed is a Sun–Sat week in US Eastern
time, so a calendar covers through 23:59:59 ET on the Saturday of its newest
event's week.

Expected values are worked by hand from the calendar (Thu 10 Dec 2026;
EST = UTC-5, EDT = UTC-4), not produced by the function under test.

Run: pytest tests/test_news_gate.py
"""
from datetime import datetime

import pytest

from news_gate import covered_through


@pytest.mark.parametrize("newest, end", [
    # Wed 9 Dec 8:30 AM EST -> Sat 12 Dec 11:59:59 PM EST
    (datetime(2026, 12, 9, 13, 30), datetime(2026, 12, 13, 4, 59, 59)),
    # summer: Wed 15 Jul 8:30 AM EDT -> Sat 18 Jul 11:59:59 PM EDT
    (datetime(2026, 7, 15, 12, 30), datetime(2026, 7, 19, 3, 59, 59)),
    # Saturday itself covers through its own end
    (datetime(2026, 12, 12, 20, 0), datetime(2026, 12, 13, 4, 59, 59)),
    # Sunday starts the next feed week
    (datetime(2026, 12, 13, 23, 0), datetime(2026, 12, 20, 4, 59, 59)),
    # UTC says Sunday 13th, US Eastern says Saturday 12th 10 PM: Eastern decides
    (datetime(2026, 12, 13, 3, 0), datetime(2026, 12, 13, 4, 59, 59)),
])
def test_coverage_ends_on_the_eastern_saturday_of_the_newest_event(newest, end):
    assert covered_through(newest) == end
