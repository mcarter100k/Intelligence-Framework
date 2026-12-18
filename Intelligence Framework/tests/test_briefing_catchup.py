"""
Catch-up for the gold BRIEFING (docs/specs/configuration_detector_spec.md
§14.3, owner rulings 2026-11-30): the due window, the done record, late,
missed mornings, the heartbeat line, the network wait and the plist.
The wrapper's should-it-reach-the-owner cases are in test_gold_briefing.py.
"""
import os
import plistlib
import sys
from datetime import date, datetime

import pytest

from _paths import ROOT

sys.path.insert(0, os.path.join(ROOT, "scripts"))
import briefing_catchup as C  # noqa: E402

PLIST = os.path.join(ROOT, "scripts", "launchd", "com.quis.intelligence.briefing.plist")


def pt(s):
    return datetime.fromisoformat(f"2026-{s}:00-08:00")


def block(logs, day, hm, rc, zone="PST"):
    with open(logs / f"briefing_{day}.log", "a") as f:
        f.write(f"===== briefing {day} {hm}:00 {zone} =====\nGOLD BRIEFING\n")
        if rc is not None:
            f.write(f"exit {rc}\n")
        f.write("\n")


@pytest.fixture
def logs(tmp_path):
    d = tmp_path / "logs"
    d.mkdir()
    return d


# ── the due window, in PT ────────────────────────────────────────────────────

@pytest.mark.parametrize("now,due", [("11-30T03:44", False), ("11-30T03:45", True),
                                     ("11-30T13:59", True), ("11-30T14:00", False),
                                     ("11-30T00:30", False), ("11-30T22:00", False)])
def test_the_window_runs_from_3_45_am_to_2_pm_pt(logs, now, due):
    assert C.decide(pt(now), str(logs))["run"] is due


@pytest.mark.parametrize("zone", ["America/New_York", "Asia/Tokyo", "UTC"])
def test_the_window_is_pt_whatever_the_process_zone(logs, monkeypatch, zone):
    """9:00 AM PT on Mon 30 Nov is already Tue 1 Dec in Tokyo. A window read
    in the Mac's own zone would look for Tuesday's BRIEFING and skip
    Monday's (New York alone cannot show this: its date never differs from
    PT's between 3:45 AM and 2:00 PM PT)."""
    import time
    monkeypatch.setenv("TZ", zone)
    time.tzset()
    try:
        assert C.decide(pt("11-30T09:00"), str(logs))["run"] is True
    finally:
        monkeypatch.undo()
        time.tzset()


def test_the_window_ignores_the_offset_the_time_arrives_in(logs):
    ny = datetime.fromisoformat("2026-11-30T06:46:00-05:00")     # 3:46 AM PT
    assert C.decide(ny, str(logs))["run"] is True


# ── done: exit 0 or 3 inside today's window ─────────────────────────────────

@pytest.mark.parametrize("rc,run,fail_ok", [(0, False, None), (3, False, None),
                                            (2, True, False), (None, True, False)])
def test_done_is_a_sent_or_closed_block_and_a_failure_is_not(logs, rc, run, fail_ok):
    block(logs, "2026-11-30", "03:52", rc)
    d = C.decide(pt("11-30T09:00"), str(logs))
    assert d["run"] is run
    if run:
        assert d["fail_ok"] is fail_ok


def test_a_block_from_before_the_window_does_not_count_today(logs):
    block(logs, "2026-11-30", "03:30", 0)            # a manual run before 3:45 AM PT
    assert C.decide(pt("11-30T03:50"), str(logs))["run"] is True


def test_yesterdays_briefing_does_not_count_today(logs):
    block(logs, "2026-11-29", "09:00", 0)
    assert C.decide(pt("11-30T03:50"), str(logs))["run"] is True


@pytest.mark.parametrize("hm,zone", [("06:50", "EST"), ("03:50", "PST"), ("11:50", "UTC")])
def test_header_zones_are_converted(logs, hm, zone):
    block(logs, "2026-11-30", hm, 0, zone)                  # each is 3:50 AM PT
    assert C.decide(pt("11-30T09:00"), str(logs))["run"] is False


def test_an_unknown_header_zone_is_loud(logs):
    block(logs, "2026-11-30", "03:50", 0, "XYZ")
    with pytest.raises(ValueError):
        C.decide(pt("11-30T09:00"), str(logs))


# ── late ─────────────────────────────────────────────────────────────────────

@pytest.mark.parametrize("now,late", [("11-30T03:45", False), ("11-30T03:59", False),
                                      ("11-30T04:00", True), ("11-30T13:59", True)])
def test_late_from_4_am_pt(logs, now, late):
    assert C.decide(pt(now), str(logs))["late"] is late


def test_a_later_try_names_the_first_failures_time(logs):
    block(logs, "2026-11-30", "03:59", 2)
    block(logs, "2026-11-30", "04:20", 2)
    assert C.decide(pt("11-30T09:00"), str(logs))["note"] == "an earlier try failed at 3:59 AM PT"


# ── missed mornings ──────────────────────────────────────────────────────────

def test_missed_weekdays_since_the_first_record(logs):
    block(logs, "2026-11-23", "03:52", 0)
    block(logs, "2026-11-24", "03:45", 0)
    for d in ("2026-11-25", "2026-11-26", "2026-11-27"):
        block(logs, d, "03:55", 2)
    assert [d.day for d in C.missed(C.blocks(str(logs)), pt("11-30T09:00").date())] == [25, 26, 27]
    assert C.decide(pt("11-30T09:00"), str(logs))["note"] == \
        "missed: Wed 25 Nov, Thu 26 Nov, Fri 27 Nov"


def test_weekends_and_days_before_the_first_record_are_not_missed(logs):
    block(logs, "2026-11-26", "03:52", 0)                 # first record: Thu
    got = C.missed(C.blocks(str(logs)), pt("12-01T09:00").date())   # Tue 1 Dec
    assert [d.isoformat() for d in got] == ["2026-11-27", "2026-11-30"]


def test_no_record_at_all_names_no_missed_day(logs):
    assert C.decide(pt("11-30T09:00"), str(logs))["note"] == ""


# ── the heartbeat line ───────────────────────────────────────────────────────

@pytest.fixture
def installed(tmp_path):
    d = tmp_path / "agents"
    d.mkdir()
    (d / f"{C.LABEL}.plist").write_bytes(open(PLIST, "rb").read())
    return d


def test_report_names_each_trading_day_and_flags_missed_days(tmp_path, logs, installed):
    block(logs, "2026-11-23", "03:52", 0)
    block(logs, "2026-11-24", "09:10", 0)
    block(logs, "2026-11-25", "03:59", 2)
    block(logs, "2026-11-26", "03:52", 3)
    out = C.report(pt("11-29T12:30"), project=str(tmp_path), directory=str(installed), disabled=set())
    assert out[0] == ("briefing (last 7d): Mon 23 Nov on time; Tue 24 Nov late; "
                      "Wed 25 Nov MISSED (1 failed try); Thu 26 Nov market closed; Fri 27 Nov MISSED")
    assert out[1] == "briefing: SHORTFALL — 2 of 5 trading days missed (Wed 25 Nov, Fri 27 Nov)"


def test_a_full_week_is_not_a_shortfall(tmp_path, logs, installed):
    for d in ("23", "24", "25", "26", "27"):
        block(logs, f"2026-11-{d}", "03:46", 0)
    out = C.report(pt("11-29T12:30"), project=str(tmp_path), directory=str(installed), disabled=set())
    assert len(out) == 1 and "SHORTFALL" not in out[0] and "MISSED" not in out[0]


@pytest.mark.parametrize("now,judged", [("11-30T14:14", False), ("11-30T14:15", True)])
def test_today_is_judged_only_after_the_cutoff(tmp_path, logs, installed, now, judged):
    block(logs, "2026-11-23", "03:46", 0)
    out = C.report(pt(now), project=str(tmp_path), directory=str(installed), disabled=set())
    assert ("Mon 30 Nov" in out[0]) is judged


def test_installed_with_no_record_is_a_shortfall(tmp_path, logs, installed):
    out = C.report(pt("11-29T12:30"), project=str(tmp_path), directory=str(installed), disabled=set())
    assert out[-1].startswith("briefing: SHORTFALL")


def test_not_installed_and_stopped_expect_nothing(tmp_path, logs, installed):
    empty = tmp_path / "none"
    empty.mkdir()
    assert C.report(pt("11-29T12:30"), project=str(tmp_path), directory=str(empty)) == \
        ["briefing (last 7d): not installed; no runs expected"]
    out = C.report(pt("11-29T12:30"), project=str(tmp_path), directory=str(installed),
                   disabled={C.LABEL})
    assert out == [f"briefing (last 7d): stopped (launchd job disabled: {C.LABEL}); no runs expected"]


def test_a_broken_report_is_loud(tmp_path, logs, installed):
    block(logs, "2026-11-23", "03:46", 0, "XYZ")
    out = C.report(pt("11-29T12:30"), project=str(tmp_path), directory=str(installed), disabled=set())
    assert out[0].startswith("briefing: BRIEFING CHECK UNAVAILABLE")


# ── the network wait ─────────────────────────────────────────────────────────

class _Clock:
    def __init__(self):
        self.t = 0.0

    def __call__(self):
        return self.t

    def sleep(self, s):
        self.t += s


def test_wait_net_returns_once_a_connection_opens():
    clock, tries = _Clock(), []

    class Conn:
        def close(self):
            pass

    def connect(addr, timeout):
        tries.append(addr)
        if len(tries) < 3:
            raise OSError("network down")
        return Conn()
    assert C.wait_net(120, "api.example", connect, clock.sleep, clock) is True
    assert tries == [("api.example", 443)] * 3 and clock.t == 10


def test_wait_net_gives_up_after_its_limit():
    clock = _Clock()

    def connect(addr, timeout):
        raise OSError("network down")
    assert C.wait_net(120, "api.example", connect, clock.sleep, clock) is False
    assert 120 <= clock.t <= 125


# ── the plist ────────────────────────────────────────────────────────────────

def test_the_plist_fires_every_5_minutes_at_load_in_pt():
    with open(PLIST, "rb") as f:
        d = plistlib.load(f)
    assert d["StartCalendarInterval"] == [{"Minute": m} for m in range(0, 60, 5)]
    assert d["RunAtLoad"] is True and "StartInterval" not in d
    assert d["EnvironmentVariables"]["TZ"] == "America/Los_Angeles"
    assert d["ProgramArguments"][-1].endswith("/scripts/scheduled_briefing.sh")




# ── gold's holidays are not missed mornings (AF-1, docs/specs/one_source_fixes_spec.md §2.2) ──

def test_golds_holidays_are_not_missed(logs):
    block(logs, "2026-12-21", "03:52", 0)                 # first record: Mon 21 Dec
    got = C.missed(C.blocks(str(logs)), pt("12-29T09:00").date())   # Tue 29 Dec
    assert [d.isoformat() for d in got] == ["2026-12-22", "2026-12-23", "2026-12-24", "2026-12-28"]  # not Fri 25 Dec


def test_good_friday_is_not_missed(logs):
    block(logs, "2027-03-22", "03:52", 0, zone="PDT")
    got = C.missed(C.blocks(str(logs)), datetime.fromisoformat("2027-03-30T09:00:00-07:00").date())
    assert date(2027, 3, 26) not in got and date(2027, 3, 25) in got


def test_the_heartbeat_counts_no_holiday_as_a_trading_day(tmp_path, logs, installed):
    for d in ("2026-12-21", "2026-12-22", "2026-12-23", "2026-12-24"):
        block(logs, d, "03:52", 0)
    out = C.report(pt("12-27T12:30"), project=str(tmp_path), directory=str(installed), disabled=set())
    assert len(out) == 1 and "25 Dec" not in out[0] and "MISSED" not in out[0], out
