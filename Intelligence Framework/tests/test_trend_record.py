"""
test_trend_record.py — the monthly trend record (docs/specs/trend_record_spec.md).

Prices here are invented and seeded. The rule and the results are compared with the frozen study's own
code (GST-1, gold_slow_trend_study.py), so the live record and the history test are the same rule.
"""
import csv
import os
import random
import re
import sys
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import pytest

from _paths import ROOT
from _plain_english import BANNED, BANNED_RAW

sys.path.insert(0, os.path.join(ROOT, "studies", "rule_screens"))
import gold_slow_trend_study as G
import trend_record as T

PT = ZoneInfo("America/Los_Angeles")
JAN, FEB, MAR = (2027, 1), (2027, 2), (2027, 3)


def pt(y, mo, d, h=4, mi=0):
    return datetime(y, mo, d, h, mi, tzinfo=PT)


def prices(first=date(2025, 6, 2), last=date(2028, 6, 30), seed=3, drift=0.0, start=3000.0):
    rnd, out, p, d = random.Random(seed), [], start, first
    while d <= last:
        if T.gold_trades(d):
            p *= 1 + drift + rnd.gauss(0, 0.012)
            out.append((d, round(p, 3)))
        d += timedelta(days=1)
    return out


def rates(first=date(2025, 1, 2), last=date(2028, 6, 30)):
    out, d = [], first
    while d <= last:
        if d.weekday() < 5:
            out.append((d, round(1.5 + 0.1 * d.month + 0.7 * (d.year - 2025), 2)))      # no two months alike
        d += timedelta(days=1)
    return out[::-1]                                       # newest first, as the Treasury reader gives it


class Feed:
    """Stands in for the two sources. Gives only what would have been published by `now`."""
    def __init__(self, monkeypatch, px=None, gold_fails="", bills_fail=""):
        self.px, self.rt, self.now = px or prices(), rates(), None
        self.gold_fails, self.bills_fail, self.gold_calls = gold_fails, bills_fail, 0
        monkeypatch.setattr(T, "gold_closes", self.gold)
        monkeypatch.setattr(T, "bill_rates", self.bills)

    def gold(self):
        self.gold_calls += 1
        if self.gold_fails:
            raise T.NotReady(f"prices could not be read [{self.gold_fails}]")
        return [(d, p) for d, p in self.px if datetime(d.year, d.month, d.day, 14, tzinfo=PT) <= self.now][-300:]

    def bills(self, month):
        if self.bills_fail:
            raise T.NotReady(f"prices could not be read [{self.bills_fail}]")
        return [(d, r) for d, r in self.rt if d < self.now.date()]

    def run(self, now, **kw):
        self.now = now
        said = []
        rc = T.run_once(lambda: self.now, out=said.append, **kw)
        return rc, "\n".join(said)


def rows(path):
    if not os.path.exists(path):
        return []
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


# ── when gold trades ────────────────────────────────────────────────────────

def test_gold_trades_matches_the_days_our_saved_prices_have_no_close():
    """Seen 17 Dec 2026 in OANDA's daily gold candles, 2022 to 2026: no close on Good Friday, nor on
    Mon 2 Jan 2023. Before AF-1 the shared calendar (market_basics) called those days open; since 17 Dec 2026 it agrees."""
    shut = [date(2022, 4, 15), date(2023, 4, 7), date(2024, 3, 29), date(2025, 4, 18), date(2026, 4, 3),
            date(2012, 1, 2), date(2023, 1, 2), date(2026, 12, 25), date(2027, 1, 1), date(2027, 1, 2)]
    assert [d for d in shut if T.gold_trades(d)] == []
    assert all(T.gold_trades(d) for d in (date(2027, 1, 4), date(2025, 1, 2), date(2024, 3, 28), date(2024, 4, 1)))


@pytest.mark.parametrize("month, first, last", [
    (JAN, date(2027, 1, 4), date(2027, 1, 29)),
    (FEB, date(2027, 2, 1), date(2027, 2, 26)),
    ((2029, 3), date(2029, 3, 1), date(2029, 3, 29)),            # Good Friday is 30 March
    ((2034, 1), date(2034, 1, 3), date(2034, 1, 31)),            # New Year's Day is a Sunday
])
def test_a_months_first_and_last_day_of_trading(month, first, last):
    assert (T.first_day(month), T.last_day(month)) == (first, last)


# ── the rule ────────────────────────────────────────────────────────────────

def _study(px, rt, months):
    bills = {m: T.bill_return(rt, m) for m in months}
    return G.months(px, G.month_ends(px), bills)


@pytest.mark.parametrize("seed, drift", [(3, 0.0), (4, 0.0012), (5, -0.0008)])
def test_the_side_and_size_are_the_frozen_studys(seed, drift):
    px, rt = prices(seed=seed, drift=drift), rates()
    held = [T.step(JAN, k) for k in range(15)]
    study = {(r.enter.year, r.enter.month): r for r in _study(px, rt, [T.step(JAN, k) for k in range(-14, 16)])}
    for m in held:
        row = T.decide(px, rt, m)
        assert row["side"] == {1: "long", -1: "short"}[study[m].side], m
        assert float(row["size"]) == pytest.approx(study[m].size, abs=5e-5)
        assert row["last_close_date"] == study[m].signal.isoformat()
        assert float(row["bill_12m"]) == pytest.approx(np.prod([1 + T.bill_return(rt, T.step(m, -k)) for k in range(1, 13)]) - 1, abs=1e-6)


def test_both_sides_come_up_in_the_comparison():
    """Otherwise the test above could pass with a rule that always says the same thing."""
    sides = {T.decide(prices(seed=s, drift=dr), rates(), T.step(JAN, k))["side"]
             for s, dr in ((3, 0.0), (4, 0.0012), (5, -0.0008)) for k in range(15)}
    assert sides == {"long", "short"}


def test_the_rule_by_hand():
    """Flat at 100, then 103 on the last day. Bills at 4% compound to about 4.07%, so gold did worse."""
    days = [d for d, _ in prices(last=date(2026, 12, 31))]
    px = [(d, 100.0) for d in days[:-1]] + [(days[-1], 103.0)]
    rt = [(d, 4.0) for d, _ in rates()]
    row = T.decide(px, rt, JAN)
    grown = np.prod([1 + 0.04 * n / 365 for n in (31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)]) - 1
    assert row["side"] == "short" and float(row["bill_12m"]) == pytest.approx(grown, abs=1e-6)
    assert (row["last_close"], row["last_close_date"]) == ("103.000", "2026-12-31")
    assert (row["year_ago_close"], row["year_ago_date"]) == ("100.000", "2025-12-31")
    assert T.decide(px[:-1] + [(days[-1], 105.0)], rt, JAN)["side"] == "long"


def test_the_size_is_capped():
    px = [(d, 100.0 + 0.001 * k) for k, (d, _) in enumerate(prices())]
    assert T.decide(px, rates(), JAN)["size"] == "1.5000"


def test_nothing_after_the_decision_changes_it():
    px, rt = prices(), rates()
    want = T.decide(px, rt, JAN)
    cut = date(2026, 12, 31)
    wild = [(d, p if d <= cut else p * 3) for d, p in px]
    rate_wild = [(d, r if d <= cut else 99.0) for d, r in rt]
    assert T.decide(wild, rate_wild, JAN) == want
    assert T.decide([x for x in px if x[0] <= cut], [x for x in rt if x[0] <= cut], JAN) == want


def test_a_months_bill_return_uses_the_last_rate_before_it_starts():
    rt = [(date(2027, 2, 1), 9.0), (date(2027, 1, 29), None), (date(2027, 1, 28), 4.0), (date(2027, 1, 27), 7.0)]
    assert T.bill_return(rt, FEB) == pytest.approx(0.04 * 28 / 365)


def test_an_old_bill_rate_is_refused():
    with pytest.raises(T.NotReady, match="Treasury bill"):
        T.bill_return([(date(2027, 1, 20), 4.0)], FEB)


def test_a_missing_last_close_is_refused_never_replaced_by_the_day_before():
    px = [x for x in prices() if x[0] != date(2026, 12, 31)]
    with pytest.raises(T.NotReady, match="Thu 31 Dec"):
        T.decide(px, rates(), JAN)


def test_a_close_on_a_day_we_took_for_shut_is_used():
    """In 2013 gold did have a close on Good Friday, 29 March, and the study used it."""
    good_friday = date(2029, 3, 30)
    px = prices(first=date(2028, 1, 3), last=date(2029, 3, 29))
    px.append((good_friday, px[-1][1] * 1.01))
    assert T.decide(px, rates(last=date(2029, 4, 30)), (2029, 4))["last_close_date"] == good_friday.isoformat()


def test_too_little_history_is_refused():
    px = [x for x in prices() if x[0] >= date(2026, 1, 5)]
    with pytest.raises(T.NotReady, match="31 Dec 2025"):
        T.decide(px, rates(), JAN)


def test_a_hole_at_the_year_old_close_is_refused_never_replaced_by_the_day_before():
    px = [x for x in prices() if x[0] != date(2025, 12, 31)]
    with pytest.raises(T.NotReady, match="31 Dec 2025"):
        T.decide(px, rates(), JAN)


@pytest.mark.parametrize("day", [date(2026, 12, 31), date(2026, 11, 18), date(2025, 12, 31)])     # last, in the last 60, a year ago
@pytest.mark.parametrize("wrong", [0.1, 10.0, 0.0, float("nan")])
def test_a_price_that_cannot_be_right_is_refused(day, wrong):
    px = [(d, p * wrong if d == day else p) for d, p in prices()]
    with pytest.raises(T.NotReady, match="cannot be right"):
        T.decide(px, rates(), JAN)


@pytest.mark.parametrize("rate", [40.0, -1.0, float("nan")])
def test_a_bill_rate_that_cannot_be_right_is_refused(rate):
    with pytest.raises(T.NotReady, match="cannot be right"):
        T.bill_return([(date(2027, 1, 29), rate)], FEB)


# ── when a line is due ──────────────────────────────────────────────────────

@pytest.mark.parametrize("now, due", [
    (pt(2026, 12, 17), False), (pt(2027, 1, 1, 12), False), (pt(2027, 1, 4, 3, 59), False), (pt(2027, 1, 4, 4, 0), True),
    (pt(2027, 1, 20), True),                                     # still owed, as a LATE line
])
def test_the_line_is_due_from_4_am_on_the_first_day_gold_trades(now, due):
    assert T.is_due(now)[0] is due


def test_before_the_start_it_says_not_started_and_writes_nothing(monkeypatch):
    feed = Feed(monkeypatch)
    rc, said = feed.run(pt(2026, 12, 17))
    assert rc == T.NOT_STARTED and "Mon 04 Jan 2027 4:00 AM PT" in said and "has not started" in said
    assert os.listdir(".") == [] and feed.gold_calls == 0


def test_the_first_line_is_written_once(monkeypatch):
    feed = Feed(monkeypatch)
    assert feed.run(pt(2027, 1, 4))[0] == T.RAN
    first = rows(T.RECORD)
    assert [(r["id"], r["month"], r["status"]) for r in first] == [("GOLD_TREND12_v1", "2027-01", "OK")]
    assert first[0]["written_at"] == "2027-01-04T12:00:00Z"
    assert T.is_due(pt(2027, 1, 4, 4, 5)) [0] is False
    assert feed.run(pt(2027, 1, 4, 4, 5))[0] == T.ALREADY and rows(T.RECORD) == first


def test_two_runs_at_once_still_leave_one_line():
    """The month is looked for again under the lock, right before writing."""
    for side in ("long", "short"):
        T._append(T.RECORD, T.RECORD_FIELDS, JAN, {"side": side}, pt(2027, 1, 4))
    assert [r["side"] for r in rows(T.RECORD)] == ["long"]


@pytest.mark.parametrize("month, day", [(JAN, date(2027, 1, 4)), ((2027, 7), date(2027, 7, 1))])     # winter, summer time
def test_late_starts_exactly_at_the_entry_close(monkeypatch, tmp_path, month, day):
    for minute, status in (((13, 59), "OK"), ((14, 0), "LATE")):
        path = str(tmp_path / f"{minute[0]}.csv")
        Feed(monkeypatch).run(pt(day.year, day.month, day.day, *minute), first=month, record=path)
        assert rows(path)[0]["status"] == status
    assert datetime(day.year, day.month, day.day, 17, tzinfo=ZoneInfo("America/New_York")) == T.entry_close(month)


def test_on_labor_day_the_line_must_be_written_before_9_am(monkeypatch, tmp_path):
    """Gold stops early on Labor Day (seen 2021 to 2026: between the 9 AM and 11 AM hours, PT), so the day's
    last price is known well before 2:00 PM. It is September's first day of trading in 2029."""
    sep = (2029, 9)
    assert T.entry_close(sep) == pt(2029, 9, 3, 9) and T.entry_close((2027, 9)) == pt(2027, 9, 1, 14)
    px = prices(first=date(2028, 6, 1), last=date(2029, 9, 28))
    for minute, status in (((8, 59), "OK"), ((9, 0), "LATE")):
        feed = Feed(monkeypatch, px)
        feed.rt = rates(last=date(2029, 9, 28))
        path = str(tmp_path / f"{minute[0]}.csv")
        feed.run(pt(2029, 9, 3, *minute), first=sep, record=path)
        assert rows(path)[0]["status"] == status


def test_a_run_that_starts_in_time_and_ends_after_the_close_is_late(monkeypatch):
    feed = Feed(monkeypatch)
    feed.now = pt(2027, 1, 4, 13, 59)
    times = iter([pt(2027, 1, 4, 13, 59)] + [pt(2027, 1, 4, 14, 1)] * 5)
    T.run_once(lambda: next(times), out=lambda s: None)
    assert rows(T.RECORD)[0]["status"] == "LATE"


# ── when a source fails ─────────────────────────────────────────────────────

@pytest.mark.parametrize("broken", [{"gold_fails": "request timed out"}, {"bills_fail": "request timed out"}])
def test_a_failure_before_the_close_is_retried_not_written(monkeypatch, broken):
    feed = Feed(monkeypatch, **broken)
    rc, said = feed.run(pt(2027, 1, 4))
    assert rc == T.WAITING and "request timed out" in said and rows(T.RECORD) == []
    assert "This month's side: not written yet. Prices could not be read.\n" in open(T.PAGE).read()
    assert T.is_due(pt(2027, 1, 4, 4, 5))[0]
    feed.gold_fails = feed.bills_fail = ""
    assert feed.run(pt(2027, 1, 4, 4, 5))[0] == T.RAN and rows(T.RECORD)[0]["status"] == "OK"


@pytest.mark.parametrize("broken", [{"gold_fails": "request timed out"}, {"bills_fail": "request timed out"}])
def test_a_failure_after_the_close_is_a_no_data_line_without_a_side(monkeypatch, broken):
    Feed(monkeypatch, **broken).run(pt(2027, 1, 4, 14, 5))
    row, = rows(T.RECORD)
    assert (row["status"], row["side"], row["size"]) == ("NO DATA", "", "") and "request timed out" in row["note"]
    page = open(T.PAGE).read()
    assert "request timed out" not in page and "could not be read" in page            # the reason in full is in the log and the file
    assert "SHORT" not in page and "LONG" not in page and "does not count" in page


def test_a_fault_in_the_rule_is_not_hidden_as_missing_data(monkeypatch):
    feed = Feed(monkeypatch)
    monkeypatch.setattr(T, "decide", lambda *a: 1 / 0)
    with pytest.raises(ZeroDivisionError):
        feed.run(pt(2027, 1, 4, 14, 5))
    assert rows(T.RECORD) == []


# ── the results ─────────────────────────────────────────────────────────────

def _walk(feed, months, skip=()):
    for m in months:
        d = T.first_day(m)
        if m not in skip:
            feed.run(pt(d.year, d.month, d.day))
        feed.run(pt(d.year, d.month, d.day, 14, 5))


def test_the_results_are_the_frozen_studys(monkeypatch):
    px = prices(seed=3)
    held = [T.step(JAN, k) for k in range(14)]
    _walk(Feed(monkeypatch, px), held)
    got = rows(T.RESULTS)
    assert [r["month"] for r in got] == [f"{y}-{m:02d}" for y, m in held[:-1]]         # the last month is still open
    study = [r for r in _study(px, rates(), [T.step(JAN, k) for k in range(-14, 16)]) if (r.enter.year, r.enter.month) in held[:-1]]
    side, size, gold = G.arrays(study)
    paid, bill = G.net(side, size, gold), np.array([r.bill for r in study])
    assert len(set(side)) == 2
    assert [float(r["rule"]) for r in got] == pytest.approx(list(paid), abs=2e-5)
    assert [float(r["rule_no_interest"]) for r in got] == pytest.approx(list(paid - np.where(side < 0, size, 0) * bill), abs=2e-5)
    assert [float(r["always_long"]) for r in got] == pytest.approx(list(G.net(np.ones(len(size)), size, gold)), abs=2e-5)
    assert [(r["entry_date"], r["exit_date"]) for r in got] == [(r.enter.isoformat(), r.leave.isoformat()) for r in study]


def _line(month, side="short", size="0.5000", bill="0.003000", status="OK"):
    return dict.fromkeys(T.RECORD_FIELDS, "") | {"id": T.ID, "month": T.key(month), "side": side, "size": size,
                                                 "bill_month": bill, "status": status}


PX = [(date(2027, 1, 4), 4000.0), (date(2027, 1, 29), 3500.0), (date(2027, 2, 1), 3800.0), (date(2027, 3, 1), 3990.0)]


def test_a_short_by_hand():
    """Gold falls 5%. Half the account short gains 2.5%, plus 0.15% interest, less costs."""
    book = {JAN: _line(JAN), FEB: _line(FEB)}
    r = T.result(PX, book, JAN)
    cost = 0.5 * 0.01 / 12 + 0.0005 * 0.5                      # the year's markup for a month; getting in
    assert float(r["rule"]) == pytest.approx(0.5 * 0.05 + 0.5 * 0.003 - cost, abs=1e-6)
    assert float(r["rule_no_interest"]) == pytest.approx(0.5 * 0.05 - cost, abs=1e-6)
    assert float(r["always_long"]) == pytest.approx(-0.5 * 0.05 - 0.5 * 0.003 - cost, abs=1e-6)
    assert (r["entry"], r["exit"]) == ("4000.000", "3800.000")


def test_a_long_after_a_short_pays_for_the_whole_change():
    book = {JAN: _line(JAN), FEB: _line(FEB, "long", "0.4000"), MAR: _line(MAR)}
    r = T.result(PX, book, FEB)
    gain, markup = 0.4 * (3990 / 3800 - 1 - 0.003), 0.4 * 0.01 / 12
    assert float(r["rule"]) == pytest.approx(gain - markup - 0.0005 * 0.9, abs=1e-6)
    assert float(r["rule_no_interest"]) == float(r["rule"])                        # a long is paid nothing either way
    assert float(r["always_long"]) == pytest.approx(gain - markup - 0.0005 * 0.1, abs=1e-6)


@pytest.mark.parametrize("status", ["LATE", "NO DATA", None])
def test_beside_a_month_that_does_not_count_the_rule_gets_in_and_out_in_full(status):
    book = {JAN: _line(JAN, status=status), FEB: _line(FEB), MAR: _line(MAR, status=status)}
    if status is None:
        del book[JAN], book[MAR]
    r = T.result(PX, book, FEB)
    assert float(r["rule"]) == pytest.approx(-0.5 * (3990 / 3800 - 1 - 0.003) - 0.5 * 0.01 / 12 - 0.0005 * (0.5 + 0.5), abs=1e-6)


@pytest.mark.parametrize("gone, extra", [(date(2027, 1, 4), []), (date(2027, 2, 1), []), (date(2027, 1, 4), [(date(2027, 1, 1), 3990.0)])])
def test_a_result_uses_the_first_days_own_close_or_waits(gone, extra):
    """A hole must not move the entry to the next day, nor a stray 1 January close move it to before the line was written."""
    book = {JAN: _line(JAN), FEB: _line(FEB)}
    px = PX + [(date(2027, 1, 5), 4010.0), (date(2027, 2, 2), 3810.0)]
    assert T.result(sorted(px + [(date(2027, 1, 1), 3990.0)]), book, JAN)["entry_date"] == "2027-01-04"
    with pytest.raises(T.NotReady, match="Jan 2027|Feb 2027"):
        T.result(sorted([x for x in px if x[0] != gone] + extra), book, JAN)


@pytest.mark.parametrize("day", [date(2027, 2, 1), date(2027, 3, 1)])
def test_a_result_refuses_a_price_that_cannot_be_right(day):
    book = {FEB: _line(FEB), MAR: _line(MAR)}
    with pytest.raises(T.NotReady, match="cannot be right"):
        T.result([(d, p / 10 if d == day else p) for d, p in PX], book, FEB)


def test_a_damaged_results_file_does_not_stop_the_months_line(monkeypatch):
    feed = Feed(monkeypatch)
    _walk(feed, [JAN, FEB])
    with open(T.RESULTS) as f:
        text = f.read()
    with open(T.RESULTS, "w") as f:
        f.write(text.replace("2027-01,", "Jan-27,"))
    with pytest.raises(ValueError):                                                # loud: the wrapper logs it
        feed.run(pt(2027, 3, 1))
    assert [r["month"] for r in rows(T.RECORD)] == ["2027-01", "2027-02", "2027-03"]


def test_a_file_cut_off_before_its_last_newline_is_not_glued_to_the_next_line(monkeypatch):
    feed = Feed(monkeypatch)
    _walk(feed, [JAN])
    before = rows(T.RECORD)
    with open(T.RECORD) as f:
        text = f.read()
    with open(T.RECORD, "w", newline="") as f:
        f.write(text.rstrip("\n"))
    feed.run(pt(2027, 2, 1))
    assert rows(T.RECORD)[:1] == before and [r["month"] for r in rows(T.RECORD)] == ["2027-01", "2027-02"]


def test_a_line_cut_off_in_the_middle_is_shown_and_not_counted(monkeypatch):
    feed = Feed(monkeypatch)
    _walk(feed, [JAN])
    with open(T.RECORD, "a") as f:
        f.write("GOLD_TREND12_v1,2027-02,2027-0")
    feed.run(pt(2027, 2, 1))
    assert "This month's side: none. The line in the file is damaged.\n  This month does not count." in open(T.PAGE).read()
    feed.run(pt(2027, 3, 1))
    page = open(T.PAGE).read()
    assert [r["month"] for r in rows(T.RECORD)] == ["2027-01", "2027-02", "2027-03"]
    assert "February 2027: the line in the file is damaged" in page and re.search("This month's side: (LONG|SHORT)", page)


def test_the_heartbeat_keeps_alarming_on_a_damaged_file(monkeypatch):
    feed = Feed(monkeypatch)
    _walk(feed, [JAN, FEB])
    good = open(T.RECORD).read()
    with open(T.RECORD, "w") as f:
        f.write(good.replace(",OK,", ",,"))
    for d in (7, 21):
        assert T.heartbeat_lines(pt(2027, 2, d, 12, 30))[0] == "trend record: SHORTFALL — February 2027 is DAMAGED and does not count"
    with open(T.RECORD, "w") as f:
        f.write(good)
    with open(T.RESULTS, "a") as f:
        f.write("GOLD_TREND12_v1,2027-02,2027-0")
    with pytest.raises((TypeError, ValueError)):                                   # the command line turns this into TREND CHECK UNAVAILABLE
        T.heartbeat_lines(pt(2027, 2, 7, 12, 30))


def test_a_result_waits_for_the_exit_close(monkeypatch):
    feed = Feed(monkeypatch)
    feed.run(pt(2027, 1, 4)), feed.run(pt(2027, 2, 1))
    assert T.is_due(pt(2027, 2, 1, 14, 4))[0] is False and T.is_due(pt(2027, 2, 1, 14, 5))[0]
    keep, feed.px = feed.px, [x for x in feed.px if x[0] != date(2027, 2, 1)]
    rc, said = feed.run(pt(2027, 2, 1, 14, 5))
    assert rc == T.WAITING and rows(T.RESULTS) == [] and "January 2027" in said
    feed.px = keep
    assert feed.run(pt(2027, 2, 1, 14, 10))[0] == T.RAN and [r["month"] for r in rows(T.RESULTS)] == ["2027-01"]
    assert T.is_due(pt(2027, 2, 1, 14, 15))[0] is False


def test_late_and_no_data_months_get_no_result(monkeypatch):
    feed = Feed(monkeypatch)
    feed.run(pt(2027, 1, 4, 15))                                                   # LATE
    _walk(feed, [FEB, MAR])
    assert [r["status"] for r in rows(T.RECORD)] == ["LATE", "OK", "OK"]
    assert [r["month"] for r in rows(T.RESULTS)] == ["2027-02"]


def test_a_month_nobody_wrote_is_never_filled_in_later(monkeypatch):
    feed = Feed(monkeypatch)
    _walk(feed, [JAN])
    feed.run(pt(2027, 3, 1))                                                       # the Mac was off all February
    assert [r["month"] for r in rows(T.RECORD)] == ["2027-01", "2027-03"]
    feed.run(pt(2027, 3, 1, 14, 5))
    assert [r["month"] for r in rows(T.RESULTS)] == ["2027-01"]
    assert "February 2027: nothing was written" in open(T.PAGE).read()


# ── the page ────────────────────────────────────────────────────────────────

def test_the_page_says_the_side_why_and_how_big(monkeypatch):
    Feed(monkeypatch, prices(seed=5, drift=-0.0008)).run(pt(2027, 1, 4))
    page = open(T.PAGE).read()
    row, = rows(T.RECORD)
    last, ago, size = float(row["last_close"]), float(row["year_ago_close"]), float(row["size"])
    assert page.startswith("GOLD'S SLOW TREND: January 2027\n")
    assert "This month's side: SHORT" in page and "Gold did worse, so the rule is short." in page
    assert f"Gold ended December at ${last:,.0f}. A year earlier it was ${ago:,.0f}, so it fell {1 - last / ago:.1%}." in page
    assert f"Size: {size:.2f} of the account. On $10,000 that is about ${size * 10000:,.0f} of gold." in page
    assert "Last month: not counted. The record starts in January 2027." in page
    assert "So far: 0 months finished. Too few to mean anything before 20." in page
    assert page.rstrip().endswith("This is a record of a rule, not a recommendation. It does not say where to enter.")


def test_the_page_shows_a_close_call_as_one():
    """Whole percents once read: gold rose 4%, bills paid 4%, gold did worse."""
    row = _line(JAN) | {"last_close": "103.700", "year_ago_close": "100.000", "bill_12m": "0.041000"}
    text = "\n".join(T._side_lines(pt(2027, 1, 4), JAN, row, []))
    assert "rose 3.7%" in text and "paid about 4.1%" in text and "Gold did worse" in text


def test_the_page_for_a_long(monkeypatch):
    Feed(monkeypatch, prices(seed=4, drift=0.0015)).run(pt(2027, 1, 4))
    page = open(T.PAGE).read()
    assert "This month's side: LONG" in page and "Gold did better, so the rule is long." in page and "so it rose" in page


def test_the_scoreboard_adds_up_the_finished_months(monkeypatch):
    feed = Feed(monkeypatch)
    _walk(feed, [T.step(JAN, k) for k in range(4)])
    page, got = open(T.PAGE).read(), rows(T.RESULTS)
    assert len(got) == 3 and "So far: 3 months finished. Too few to mean anything before 20." in page
    for name, column in (("The rule", "rule"), ("The rule, if shorts are paid no interest", "rule_no_interest"),
                         ("Always long, same size", "always_long")):
        total = sum(float(r[column]) for r in got) * 10000
        assert f"  {name}: {'up' if total >= 0 else 'down'} ${abs(total):,.0f}\n" in page
    assert re.search(r"Last month \(March 2027\): the rule was \w+, and gold went from \$[\d,]+ to \$[\d,]+\.\n  On \$10,000 the rule was (up|down) "
                     r"\$\d+, after costs and beyond what Treasury bills paid\.\n", page), page


def test_the_page_before_a_months_line_is_due_says_when(monkeypatch):
    """Sat 1 May 2027: gold's first day is Monday the 3rd."""
    feed = Feed(monkeypatch)
    feed.run(pt(2027, 4, 1))
    assert feed.run(pt(2027, 5, 1, 9))[0] == T.ALREADY
    assert "This month's side: due Mon 03 May 4:00 AM PT." in open(T.PAGE).read()


def test_the_page_names_the_next_check():
    said = {n: T.progress(n) for n in (0, 19, 20, 29, 30, 59, 60)}
    assert said[0].endswith("Too few to mean anything before 20.") and said[19].endswith("before 20.")
    assert "one check for failure" in said[20] and "one check for failure" in said[29]
    assert "a look, no decision" in said[30] and "a look, no decision" in said[59]
    assert "time to decide" in said[60]


def test_the_page_stays_plain_english(monkeypatch):
    feed = Feed(monkeypatch)
    pages = []
    for run in (pt(2027, 1, 4), pt(2027, 2, 1), pt(2027, 3, 1), pt(2027, 3, 1, 14, 5), pt(2027, 4, 1, 14, 5)):
        feed.run(run)
        pages.append(open(T.PAGE).read())
    feed.gold_fails = "request timed out"
    feed.run(pt(2027, 5, 3)), pages.append(open(T.PAGE).read())
    feed.run(pt(2027, 5, 3, 15)), pages.append(open(T.PAGE).read())
    assert len(set(pages)) == len(pages)
    for page in pages:
        assert not BANNED.search(page) and not BANNED_RAW.search(page), page


def test_a_page_that_cannot_be_written_does_not_lose_the_line(monkeypatch):
    feed = Feed(monkeypatch)
    open("logs", "w").close()                                                      # a file where the folder should be
    rc, said = feed.run(pt(2027, 1, 4))
    assert rc == T.RAN and len(rows(T.RECORD)) == 1 and "page not written" in said


# ── the sources ─────────────────────────────────────────────────────────────

def test_gold_comes_from_300_daily_candles_dated_by_their_close(monkeypatch):
    import oanda_feed
    asked = []
    times = pd.to_datetime(["2026-12-30T22:00Z", "2026-12-29T22:00Z", "2026-07-01T21:00Z"])
    frame = pd.DataFrame({"High": 1.0, "Low": 1.0, "Close": [3.0, 2.0, 1.0]}, index=times)
    monkeypatch.setattr(oanda_feed, "get_daily_bars", lambda pair, count: asked.append((pair, count)) or frame)
    assert T.gold_closes() == [(date(2026, 7, 2), 1.0), (date(2026, 12, 30), 2.0), (date(2026, 12, 31), 3.0)]
    assert asked == [("XAU_USD", 300)]


def test_no_candles_is_a_reason_not_a_crash(monkeypatch):
    import oanda_feed
    monkeypatch.setattr(oanda_feed, "get_daily_bars", lambda pair, count: None)
    monkeypatch.setattr(oanda_feed, "last_error", lambda: "request timed out (D XAU_USD, 3 attempts)")
    with pytest.raises(T.NotReady, match="request timed out"):
        T.gold_closes()


@pytest.mark.parametrize("month, years", [(JAN, [2025, 2026]), (FEB, [2026, 2027]), ((2027, 12), [2026, 2027])])
def test_bills_ask_only_for_the_years_needed(monkeypatch, month, years):
    from desks import sources
    asked = []
    monkeypatch.setattr(sources, "treasury_rates", lambda kind, column, year: asked.append((kind, column, year)) or [(date(year, 6, 1), 4.0)])
    got = T.bill_rates(month)
    assert asked == [("daily_treasury_bill_rates", "4 WEEKS COUPON EQUIVALENT", y) for y in years]
    assert [d.year for d, _ in got] == years[::-1]                                 # newest first


def test_a_treasury_failure_is_a_reason(monkeypatch):
    from desks import sources

    def boom(*a):
        raise sources.SourceError("the US Treasury answered with HTTP 503")
    monkeypatch.setattr(sources, "treasury_rates", boom)
    with pytest.raises(T.NotReady, match="HTTP 503"):
        T.bill_rates(JAN)


# ── the Sunday heartbeat ────────────────────────────────────────────────────

ALARM = "SHORTFALL"


def test_the_heartbeat_says_not_started_before_the_first_line():
    line, = T.heartbeat_lines(pt(2026, 12, 20, 12, 30))
    assert "not started" in line and "Mon 04 Jan 2027 4:00 AM PT" in line and ALARM not in line


def test_the_heartbeat_on_a_healthy_month(monkeypatch):
    feed = Feed(monkeypatch)
    _walk(feed, [JAN, FEB])
    line, = T.heartbeat_lines(pt(2027, 2, 7, 12, 30))
    assert line == "trend record: February 2027 written, OK; 1 month finished"
    # Sunday 1 Aug 2027: August's line is due on Monday, so July's is the one to look at.
    assert "July 2027" in T.heartbeat_lines(pt(2027, 8, 1, 12, 30))[0]


def test_the_heartbeat_alarms_on_a_line_nobody_wrote():
    assert T.heartbeat_lines(pt(2027, 1, 10, 12, 30)) == ["trend record: SHORTFALL — nothing was written for January 2027"]


def test_a_late_line_alarms_the_first_sunday_only(monkeypatch):
    Feed(monkeypatch).run(pt(2027, 1, 4, 15))
    first, later = (T.heartbeat_lines(pt(2027, 1, d, 12, 30)) for d in (10, 17))
    assert ALARM in first[0] and "LATE" in first[0] and ALARM not in later[0] and "LATE" in later[0]


def test_a_line_written_after_the_first_sunday_still_alarms_once(monkeypatch):
    Feed(monkeypatch).run(pt(2027, 1, 14))                                         # the Mac was off over Sunday the 10th
    assert [ALARM in T.heartbeat_lines(pt(2027, 1, d, 12, 30))[0] for d in (17, 24)] == [True, False]


def test_the_heartbeat_alarms_on_a_result_nobody_wrote(monkeypatch):
    feed = Feed(monkeypatch)
    feed.run(pt(2027, 1, 4)), feed.run(pt(2027, 2, 1))
    lines = T.heartbeat_lines(pt(2027, 2, 7, 12, 30))
    assert lines[-1] == "trend record: SHORTFALL — no result was written for January 2027"


def test_the_heartbeat_when_the_job_is_not_installed_or_stopped():
    """Stopped is the owner's choice. Never installed, once the first line is due, is a month being lost."""
    line, = T.heartbeat_lines(pt(2027, 1, 10, 12, 30), stopped=True)
    assert ALARM not in line and "no lines expected" in line
    line, = T.heartbeat_lines(pt(2026, 12, 20, 12, 30), installed=False)
    assert ALARM not in line and line == "trend record: not installed; the first line is due Mon 04 Jan 2027 4:00 AM PT"
    line, = T.heartbeat_lines(pt(2027, 1, 10, 12, 30), installed=False)
    assert line == "trend record: SHORTFALL — not installed, so no line is being written"
