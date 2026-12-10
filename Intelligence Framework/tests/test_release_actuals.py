"""
test_release_actuals.py — RAF-1 (docs/specs/release_actuals_spec.md §7).

Gate 1, controlled inputs. The sources are monkeypatched; conftest blocks
the network. The pinned case is the real CPI of Thu 10 Dec 2026 (November
data, fetched from the BLS API that morning): -0.1 / 3.7 / 0.2 / 2.9, all
equal to forecast, and the same arithmetic reproduces the calendar's
"previous" 0.4 and 0.3.

Rule 12: every notification is tested for whether it should reach the
owner (once per finished release; never while waiting, never when nothing
is due, never for an uncovered event), not only for its wording.
"""
from datetime import datetime, timedelta, timezone
import csv
import os
import re

import pytest

import release_actuals as ra

UTC = timezone.utc
T_CPI = datetime(2026, 12, 10, 13, 30, tzinfo=UTC)
T_FED = datetime(2026, 12, 9, 19, 0, tzinfo=UTC)
BANNED = re.compile(r'\bADX\b|HH/HL|LH/LL|\bpivot\b|ATR ratio')

CAL = """time,currency,event,actual,forecast,previous,impact
2026-12-09 19:00,USD,Federal Funds Rate,,4.25%,4.00%,High
2026-12-09 19:00,USD,FOMC Statement,,,,High
2026-12-10 13:30,USD,Core CPI m/m,,0.2%,0.3%,High
2026-12-10 13:30,USD,Core CPI y/y,,2.9%,2.6%,High
2026-12-10 13:30,USD,CPI m/m,,-0.1%,0.4%,High
2026-12-10 13:30,USD,CPI y/y,,3.7%,3.7%,High
"""

NOV = {
    "CUSR0000SA0": {"2026-11": "337.196", "2026-10": "337.476", "2026-09": "336.298"},
    "CUUR0000SA0": {"2026-11": "336.040", "2025-11": "324.122", "2026-10": "337.511"},
    "CUSR0000SA0L1E": {"2026-11": "340.732", "2026-10": "339.900", "2026-09": "338.896"},
    "CUUR0000SA0L1E": {"2026-11": "339.968", "2025-11": "330.425", "2026-10": "339.921"},
}


def _bls_body(values, status="REQUEST_SUCCEEDED"):
    series = []
    for sid, vals in values.items():
        data = [{"year": p[:4], "period": "M" + p[5:], "value": v} for p, v in vals.items()]
        data.append({"year": "2025", "period": "M13", "value": "1"})   # annual: ignored
        series.append({"seriesID": sid, "data": data})
    return {"status": status, "message": [], "Results": {"series": series}}


def _only(values, upto):
    return {s: {p: v for p, v in d.items() if p <= upto} for s, d in values.items()}


@pytest.fixture
def cal(tmp_path):
    p = tmp_path / "calendar.csv"
    p.write_text(CAL)
    return str(p)


@pytest.fixture
def bls(monkeypatch):
    """Serve BLS answers; .values / .error / .calls control the fake."""
    class Fake:
        values = NOV
        error = None
        body = None
        calls = []

    def post(url, payload):
        Fake.calls.append(payload)
        if Fake.error:
            raise Fake.error
        if Fake.body is not None:
            return Fake.body
        return _bls_body({s: Fake.values[s] for s in payload["seriesid"] if s in Fake.values})
    monkeypatch.setattr(ra, "_post_json", post)
    monkeypatch.setattr(ra, "_get_text", lambda url: (_ for _ in ()).throw(AssertionError("no Fed call expected")))
    Fake.calls = []
    return Fake


def _run(cal, now):
    return ra.run(now=now, calendar_path=cal)


def _rows():
    if not os.path.exists(ra.LEDGER):
        return []
    with open(ra.LEDGER, newline="") as f:
        return list(csv.DictReader(f))


def _cpi_only(cal_path):
    with open(cal_path, "w") as f:
        f.write("\n".join(l for l in CAL.splitlines() if "CPI" in l or l.startswith("time")) + "\n")


# ── the pinned real case ─────────────────────────────────────────────────────

def test_pinned_cpi_of_10_dec_2026(cal, bls):
    _cpi_only(cal)
    logs, notes, due = _run(cal, T_CPI + timedelta(seconds=45))
    assert due and len(notes) == 1
    got = {r["event"]: r for r in _rows() if r["status"] == "GOT IT"}
    assert {k: v["actual"] for k, v in got.items()} == {
        "Core CPI m/m": "0.2%", "Core CPI y/y": "2.9%", "CPI m/m": "-0.1%", "CPI y/y": "3.7%"}
    assert all(v["period"] == "2026-11" and v["surprise"] == "0.0" for v in got.values())
    assert got["CPI y/y"]["raw_values"] == "2026-11=336.040; 2025-11=324.122"
    assert notes[0].startswith("US CPI (November): as expected.")
    assert "Core prices +0.2% in the month (as forecast); core +2.9% over the year (as forecast)" in notes[0]
    assert "all prices -0.1% in the month" in notes[0]
    assert len(notes[0]) < 300                           # notify trims at 400 with the log path
    assert not BANNED.search(notes[0])


def test_the_same_arithmetic_reproduces_the_calendars_previous():
    """Positive control on the method: October from the same series gives
    the calendar's 'previous' 0.4% and 0.3%."""
    assert ra.bls_figure("cpi_mm", NOV["CUSR0000SA0"], "2026-10")[1] == "0.4%"
    assert ra.bls_figure("core_mm", NOV["CUSR0000SA0L1E"], "2026-10")[1] == "0.3%"


@pytest.mark.parametrize("a,b,want", [("100.05", "100", "0.1%"), ("99.95", "100", "-0.1%"),
                                      ("100.049", "100", "0.0%"), ("337.196", "337.476", "-0.1%")])
def test_rounding_is_half_away_from_zero_on_the_published_tenth(a, b, want):
    assert ra.bls_figure("cpi_mm", {"2026-11": a, "2026-10": b}, "2026-11")[1] == want


# ── the one correctness rule: only the new period ───────────────────────────

def test_last_months_numbers_are_waiting_never_the_actual(cal, bls):
    _cpi_only(cal)
    bls.values = _only(NOV, "2026-10")
    logs, notes, _ = _run(cal, T_CPI + timedelta(seconds=45))
    rows = _rows()
    assert [r["status"] for r in rows] == ["WAITING"]
    assert "waiting for 2026-11; latest at source 2026-10" in rows[0]["note"]
    assert notes == []                                   # rule 12: no send while waiting


def test_the_expected_period_is_the_month_before_release():
    assert ra.expected_period(T_CPI) == "2026-11"
    assert ra.expected_period(datetime(2027, 1, 13, 13, 30, tzinfo=UTC)) == "2026-12"


# ── failures are logged and retried, never written as an actual ─────────────

@pytest.mark.parametrize("kind", ["raise", "not_processed", "missing_series"])
def test_source_failures_are_source_error_rows(cal, bls, kind):
    _cpi_only(cal)
    if kind == "raise":
        bls.error = OSError("connection reset")
    elif kind == "not_processed":
        bls.body = {"status": "REQUEST_NOT_PROCESSED", "message": ["daily threshold"]}
    else:
        bls.body = _bls_body({"CUSR0000SA0": NOV["CUSR0000SA0"]})
    logs, notes, _ = _run(cal, T_CPI + timedelta(seconds=45))
    rows = _rows()
    assert [r["status"] for r in rows] == ["SOURCE ERROR"]
    assert rows[0]["actual"] == "" and notes == []
    assert logs[0].startswith("SOURCE ERROR CPI")


def test_a_missing_base_month_is_a_source_gap_not_a_number(cal, bls):
    _cpi_only(cal)
    vals = {k: dict(v) for k, v in NOV.items()}
    del vals["CUUR0000SA0"]["2025-11"]                   # like BLS's missing Oct 2025
    bls.values = vals
    _, notes, _ = _run(cal, T_CPI + timedelta(seconds=45))
    gap = [r for r in _rows() if r["status"] == "SOURCE GAP"]
    assert [r["event"] for r in gap] == ["CPI y/y"] and gap[0]["actual"] == ""
    assert "all prices over the year: not published at the source" in notes[0]


# ── the retry schedule ──────────────────────────────────────────────────────

def test_schedule_one_attempt_per_slot_and_catch_up_once(cal, bls):
    _cpi_only(cal)
    bls.values = _only(NOV, "2026-10")
    assert not _run(cal, T_CPI + timedelta(seconds=20))[2]          # before T + 30 s
    assert _run(cal, T_CPI + timedelta(seconds=40))[2]              # slot 30 s
    assert not _run(cal, T_CPI + timedelta(seconds=55))[2]          # same slot
    assert _run(cal, T_CPI + timedelta(seconds=65))[2]              # slot 60 s
    n = len(bls.calls)
    assert _run(cal, T_CPI + timedelta(hours=3, seconds=5))[2]      # slept: one try
    assert not _run(cal, T_CPI + timedelta(hours=3, minutes=1))[2]
    assert len(bls.calls) == n + 1
    assert len(ra.ATTEMPTS_S) == 14 and ra.ATTEMPTS_S[-1] == ra.GIVE_UP_S == 21600


def test_after_six_hours_not_found_is_written_and_sent_once(cal, bls):
    _cpi_only(cal)
    bls.values = _only(NOV, "2026-10")
    _, notes, _ = _run(cal, T_CPI + timedelta(hours=6, minutes=1))
    assert sorted(r["status"] for r in _rows()) == ["NOT FOUND"] * 4
    assert len(notes) == 1 and "NOT FOUND 6 hours after the 5:30 AM PT release" in notes[0]
    again = _run(cal, T_CPI + timedelta(hours=6, minutes=2))
    assert again == ([], [], False)                                  # never repeated


def test_a_finished_release_is_never_fetched_or_sent_again(cal, bls):
    _cpi_only(cal)
    assert len(_run(cal, T_CPI + timedelta(seconds=45))[1]) == 1
    calls = len(bls.calls)
    for m in (2, 10, 70):
        assert _run(cal, T_CPI + timedelta(minutes=m)) == ([], [], False)
    assert len(bls.calls) == calls and len(_rows()) == 4


def test_nothing_due_means_nothing_written_or_sent(cal, bls):
    _cpi_only(cal)
    assert _run(cal, T_CPI - timedelta(minutes=5)) == ([], [], False)
    assert _run(cal, T_CPI + timedelta(hours=25)) == ([], [], False)   # outside the lookback
    assert not os.path.exists(ra.LEDGER) and bls.calls == []


def test_a_first_attempt_after_an_hour_is_marked_late(cal, bls):
    _cpi_only(cal)
    _, notes, _ = _run(cal, T_CPI + timedelta(hours=2))
    assert notes[0].startswith("LATE · US CPI (November)")


# ── uncovered events and the Fed ────────────────────────────────────────────

def test_uncovered_event_is_recorded_once_and_never_sent(cal, bls, monkeypatch):
    monkeypatch.setattr(ra, "fed_statement", lambda t: None)
    now = T_FED + timedelta(seconds=45)
    assert _run(cal, now)[1] == []                       # FOMC waiting + NOT COVERED: silent
    nc = [r for r in _rows() if r["status"] == "NOT COVERED"]
    assert [r["event"] for r in nc] == ["FOMC Statement"] and nc[0]["actual"] == "not covered"
    _, notes, _ = _run(cal, now + timedelta(seconds=30))
    assert len([r for r in _rows() if r["status"] == "NOT COVERED"]) == 1
    assert notes == []


FEED = """<rss><channel><item><title>Federal Reserve issues FOMC statement</title>
<link><![CDATA[https://www.federalreserve.gov/newsevents/pressreleases/monetary20261209a.htm]]></link>
<pubDate><![CDATA[Wed, 9 Dec 2026 19:00:00 GMT]]></pubDate></item></channel></rss>"""
PAGE = ("<p>The Federal Open Market Committee approved the following statement for release "
        "by a 12-0 vote: The Committee decided to raise the target range for the federal funds "
        "rate by 1/4 percentage point to 4 to 4-1/4 percent, in support of ...</p>")


def test_fomc_rate_from_the_statement(cal, monkeypatch):
    pages = {ra.FED_FEED: FEED,
             "https://www.federalreserve.gov/newsevents/pressreleases/monetary20261209a.htm": PAGE}
    monkeypatch.setattr(ra, "_get_text", lambda url: pages[url])
    _, notes, _ = _run(cal, T_FED + timedelta(seconds=45))
    rate = [r for r in _rows() if r["event"] == "Federal Funds Rate"]
    assert rate[0]["status"] == "GOT IT" and rate[0]["actual"] == "4.25%"
    assert rate[0]["surprise"] == "0.00"
    fed = [n for n in notes if n.startswith("Fed rate decision")]
    assert fed == ["Fed rate decision: as expected. Fed raised to 4.00-4.25%, vote 12-0 "
                   "(as forecast)."]


def test_fomc_without_a_statement_near_the_time_is_waiting(cal, monkeypatch):
    monkeypatch.setattr(ra, "_get_text", lambda url: FEED.replace("9 Dec 2026", "28 Oct 2026"))
    _run(cal, T_FED + timedelta(seconds=45))
    assert [r["status"] for r in _rows() if r["release"] == "FOMC"] == ["WAITING"]


@pytest.mark.parametrize("text,want", [
    ("decided to maintain the target range for the federal funds rate at 3-3/4 to 4 percent", "4.00%"),
    ("decided to lower the target range for the federal funds rate by 1/2 percentage point to 3 to 3-1/4 percent", "3.25%"),
])
def test_fed_sentence_forms(text, want):
    assert ra.fed_figure(text)[0] == want


# ── the jobs report and the notification wording ────────────────────────────

def test_jobs_report_figures_and_a_surprise(tmp_path, monkeypatch):
    t = datetime(2026, 12, 4, 13, 30, tzinfo=UTC)
    cal = tmp_path / "c.csv"
    cal.write_text("time,currency,event,actual,forecast,previous,impact\n"
                   "2026-12-04 13:30,USD,Non-Farm Employment Change,,50K,119K,High\n"
                   "2026-12-04 13:30,USD,Unemployment Rate,,4.4%,4.4%,High\n"
                   "2026-12-04 13:30,USD,Average Hourly Earnings m/m,,0.3%,0.2%,High\n")
    vals = {"CES0000000001": {"2026-11": "159500", "2026-10": "159436"},
            "LNS14000000": {"2026-11": "4.5"},
            "CES0500000003": {"2026-11": "37.10", "2026-10": "37.00"}}
    monkeypatch.setattr(ra, "_post_json", lambda u, p: _bls_body(vals))
    _, notes, _ = ra.run(now=t + timedelta(seconds=45), calendar_path=str(cal))
    got = {r["event"]: r["actual"] for r in _rows()}
    assert got == {"Non-Farm Employment Change": "64K", "Unemployment Rate": "4.5%",
                   "Average Hourly Earnings m/m": "0.3%"}
    assert notes[0].startswith("US jobs report (November): not as expected.")
    assert "Jobs added +64K (forecast 50K, higher)" in notes[0]
    assert "unemployment 4.5% (forecast 4.4%, higher)" in notes[0]
    assert "pay +0.3% in the month (as forecast)" in notes[0]


def test_the_bls_key_is_sent_when_set(cal, bls, monkeypatch):
    _cpi_only(cal)
    monkeypatch.setenv("BLS_API_KEY", "k123")
    _run(cal, T_CPI + timedelta(seconds=45))
    assert bls.calls[0]["registrationkey"] == "k123"
    assert bls.calls[0]["startyear"] == "2024" and bls.calls[0]["endyear"] == "2026"


# ── the command line ────────────────────────────────────────────────────────

def test_main_exit_codes(cal, bls, monkeypatch, tmp_path):
    monkeypatch.setattr(ra, "datetime", type("D", (datetime,), {
        "now": classmethod(lambda cls, tz=None: T_CPI + timedelta(seconds=45))}))
    _cpi_only(cal)
    out = tmp_path / "notes"
    assert ra.main(["due", "--calendar", cal]) == 0
    assert not os.path.exists(ra.LEDGER)                 # 'due' only decides
    assert ra.main(["run", "--calendar", cal, "--notify-out", str(out)]) == 0
    assert out.read_text().count("\n") == 1
    assert ra.main(["due", "--calendar", cal]) == 10
    assert ra.main(["due", "--calendar", str(tmp_path / "missing.csv")]) == 2
