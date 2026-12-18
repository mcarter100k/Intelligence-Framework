"""
test_week_ahead.py
──────────────────
scripts/week_ahead.py: the Sunday week-ahead JSON for the gold page. Offline
(synthetic bars and calendars; no network). Covers the pinned values on a
Sunday, that each figure follows its bars, the weekend level read, the
calendar that does not cover the week (flag and note, never a silent empty
list), 12-hour PT times everywhere, the plain-language floor, unknown said
as unknown, the stale price flag, the 2026 reaction table, the atomic write,
the exit codes, and that nothing but the output file is ever opened for
writing.

Run: pytest tests/test_week_ahead.py
"""
import builtins
import csv
import hashlib
import json
import os
import random
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

from _paths import ROOT
from _plain_english import BANNED, BANNED_RAW
from test_owner_clock import CLOCK_24

sys.path.insert(0, os.path.join(ROOT, "scripts"))
import week_ahead as W        # noqa: E402
import gold_levels as G       # noqa: E402

PT = ZoneInfo("America/Los_Angeles")
NY = ZoneInfo("America/New_York")
UTC = timezone.utc
SCRIPT = os.path.join(ROOT, "scripts", "week_ahead.py")
SUNDAY = "2026-11-22T12:31:00-08:00"            # Sun 22 Nov 2026 12:31 PM PT
CLOCK_12 = re.compile(r"^(Sun|Mon|Tue|Wed|Thu|Fri|Sat) (\d\d [A-Z][a-z]{2} )?(\d{4} )?"
                      r"(1[0-2]|[1-9]):[0-5]\d [AP]M PT$")
WINDOW = re.compile(r"^(1[0-2]|[1-9])( [AP]M)?–(1[0-2]|[1-9]) [AP]M PT$")
TECH_KEYS = {"source", "definition"}                     # file names allowed here
ENUM_KEYS = {"tercile", "direction", "side", "status", "kind", "impact", "currency", "day"}


@pytest.fixture(autouse=True)
def _zone(monkeypatch):
    monkeypatch.delenv("DISPLAY_TZ", raising=False)


# ── synthetic inputs ─────────────────────────────────────────────────────────

def make_bars(end=datetime(2026, 11, 20, 22, 0, tzinfo=UTC), seed=11):
    """A gold-like hourly walk from Sun 1 Mar 2026 to `end` (exclusive; the
    default ends at Friday 20 Nov's 5 PM New York close), with daily and
    4-hour bars on 5 PM New York sessions, and four 15-minute bars in the
    last hour. Every daily bar is complete (the weekend case)."""
    rng = random.Random(seed)
    t = datetime(2026, 3, 1, 22, 0, tzinfo=UTC)
    c, anchor, rows = 3000.0, 3000.0, []
    while t < end:
        ny = t.astimezone(NY)
        trading = not ((ny.weekday() == 4 and ny.hour >= 17) or ny.weekday() == 5
                       or (ny.weekday() == 6 and ny.hour < 17))
        if trading:
            if rng.random() < 0.01:
                anchor = c + rng.gauss(0, 60)
            o = c
            c = c + 0.04 * (anchor - c) + rng.gauss(0, 6)
            rows.append((t, o, max(o, c) + abs(rng.gauss(0, 3)), min(o, c) - abs(rng.gauss(0, 3)), c))
        t += timedelta(hours=1)

    def bucket(t, hours):
        ny = t.astimezone(NY)
        day0 = (ny - timedelta(hours=17)).replace(hour=0, minute=0) + timedelta(hours=17)
        off = (ny - day0).total_seconds() // 3600
        return (day0 + timedelta(hours=hours * (off // hours))).astimezone(UTC)

    def agg(hours):
        out = {"t": [], "O": [], "H": [], "L": [], "C": []}
        for r in rows:
            b = bucket(r[0], hours) if hours else r[0]
            if out["t"] and out["t"][-1] == b:
                out["H"][-1] = max(out["H"][-1], r[2]); out["L"][-1] = min(out["L"][-1], r[3]); out["C"][-1] = r[4]
            else:
                for k, v in zip("tOHLC", (b, *r[1:])):
                    out[k].append(v)
        return out

    last = rows[-1]
    m15 = {"t": [last[0] + timedelta(minutes=15 * k) for k in range(4)],
           "O": [last[1]] * 4, "H": [last[2]] * 4, "L": [last[3]] * 4,
           "C": [last[1], last[1], last[1], last[4]]}
    return {"D": agg(24), "H4": agg(4), "H1": agg(0), "M15": m15}


@pytest.fixture(scope="module")
def bars():
    return make_bars()


CAL_ROWS = [  # time (naive UTC), currency, event, forecast, previous, impact
    ("2026-11-22 23:00", "USD", "Sunday Thing", "", "", "High"),        # Sunday: outside Mon-Fri
    ("2026-11-24 13:30", "USD", "Core PCE Price Index m/m", "0.2%", "0.3%", "High"),
    ("2026-11-24 19:00", "USD", "FOMC Meeting Minutes", "", "", "High"),
    ("2026-11-25 07:00", "EUR", "CPI Flash Estimate y/y", "2.2%", "2.1%", "High"),  # not USD
    ("2026-11-25 13:30", "USD", "CPI m/m", "0.3%", "0.4%", "High"),
    ("2026-11-25 15:00", "USD", "Medium Thing", "", "", "Medium"),      # not High
    ("2026-11-25 19:00", "USD", "Federal Funds Rate", "3.75%", "4.00%", "High"),
    ("2026-11-27 13:30", "USD", "Non-Farm Employment Change", "50K", "119K", "High"),
]
OLD_CAL = [  # the week of Sun 15 Nov: what the live calendar holds on Thu 19 Nov
    ("2026-11-16 17:00", "USD", "Fed Chairman Warsh Speaks", "", "", "High"),
    ("2026-11-18 19:00", "USD", "FOMC Meeting Minutes", "", "", "High"),
    ("2026-11-19 10:00", "EUR", "Final CPI y/y", "2.1%", "2.1%", "High"),
]


def write_cal(path, rows):
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["time", "currency", "event", "actual", "forecast", "previous", "impact"])
        for t, cur, ev, fc, pv, imp in rows:
            w.writerow([t, cur, ev, "", fc, pv, imp])
    return str(path)


def run(tmp_path, bars, now=SUNDAY, rows=CAL_ROWS, out="week.json"):
    cal = write_cal(tmp_path / "cal.csv", rows)
    path = tmp_path / out
    rc = W.main(["--out", str(path), "--now", now, "--calendar", cal], fetch=lambda: bars)
    return rc, (json.loads(path.read_text()) if path.exists() else None)


@pytest.fixture(scope="module")
def sunday(bars, tmp_path_factory):
    rc, data = run(tmp_path_factory.mktemp("sun"), bars)
    assert rc == 0
    return data


def strings(node, key=None):
    """(key, string) for every string value in the JSON."""
    if isinstance(node, dict):
        for k, v in node.items():
            yield from strings(v, k)
    elif isinstance(node, list):
        for v in node:
            yield from strings(v, key)
    elif isinstance(node, str):
        yield key, node


# ── pinned values ────────────────────────────────────────────────────────────

def test_pinned_sunday_values(sunday):
    d = sunday
    assert d["schema"] == 1
    assert d["generated_at_pt"] == "Sun 22 Nov 2026 12:31 PM PT"
    assert d["week"] == {"label": "Week of Mon 23 Nov 2026", "start_date": "2026-11-23",
                         "end_date": "2026-11-27"}
    assert d["price"]["as_of_pt"] == "Fri 20 Nov 2026 2:00 PM PT"
    assert d["levels_meta"]["as_of_pt"] == "Sun 22 Nov 2026 3:00 PM PT"
    assert d["last_week"]["week_of"] == "Mon 16 Nov 2026"
    assert d["last_week"]["complete"] is True and d["last_week"]["sessions"] == 5
    assert d["trend_13w"]["last_session_pt"] == "Fri 20 Nov 2:00 PM PT"
    assert d["trend_13w"]["status"] == "untested on gold"
    assert d["trend_13w"]["definition"] == "first_pullback_study_spec.md §4.3"
    # bar-derived figures pinned from the seeded walk (recomputed independently below)
    assert d["price"]["value"] == PIN["price"]
    assert d["volatility"]["atr_daily"] == PIN["atr"]
    assert d["trend_13w"]["change"] == PIN["trend"]
    assert d["last_week"]["high"] == PIN["wk_high"]
    assert d["last_week"]["low"] == PIN["wk_low"]


# Read off the seeded walk once (2026-11-19) and pinned; test_figures_follow_the_bars
# recomputes each from the bars independently.
PIN = {"price": 2529.14, "atr": 46.74, "trend": -362.39, "wk_high": 2533.07, "wk_low": 2459.91}


def test_calendar_events_and_reactions(sunday):
    cal = sunday["calendar"]
    assert cal["covers_week"] is True
    assert cal["covers_from_pt"] == "Sat 21 Nov 9:00 PM PT"      # Sun 00:00 New York
    assert cal["covers_to_pt"] == "Sat 28 Nov 8:59 PM PT"        # Sat 23:59 New York
    ev = cal["events"]
    assert [(e["time_pt"], e["day"], e["event"]) for e in ev] == [
        ("Tue 24 Nov 5:30 AM PT", "Tue", "Core PCE Price Index m/m"),
        ("Tue 24 Nov 11:00 AM PT", "Tue", "FOMC Meeting Minutes"),
        ("Wed 25 Nov 5:30 AM PT", "Wed", "CPI m/m"),
        ("Wed 25 Nov 11:00 AM PT", "Wed", "Federal Funds Rate"),
        ("Fri 27 Nov 5:30 AM PT", "Fri", "Non-Farm Employment Change")]
    assert ev[2]["forecast"] == "0.3%" and ev[2]["previous"] == "0.4%"
    kinds = [e["gold_reaction"]["kind"] for e in ev]
    assert kinds == ["other", "other", "CPI", "FOMC", "NFP"]
    other = ev[0]["gold_reaction"]
    assert other["text"] == "Not measured for gold." and other["n"] is None
    cpi, fomc, nfp = (ev[i]["gold_reaction"] for i in (2, 3, 4))
    assert (cpi["n"], fomc["n"], nfp["n"]) == (11, 7, 10)
    assert "median $19.92" in cpi["text"] and "in 6 of 11 releases" in cpi["text"]
    assert "median $14.78" in fomc["text"] and "in 6 of 7 releases" in fomc["text"]
    assert "median $23.65" in nfp["text"] and "in 8 of 10 releases" in nfp["text"]
    for r in (cpi, fomc, nfp):
        assert "2026 learning data, not evidence" in r["text"]
        assert "not known in advance" in r["text"]
        assert "Appendix B" in r["source"]
    assert "US releases only" in cal["note"]


def test_reaction_table_matches_the_logged_counts():
    r = W.read_reactions()
    assert {k: (v["n"], v["kept"]) for k, v in r.items()} == {"FOMC": (7, 6), "CPI": (11, 6), "NFP": (10, 8)}
    assert (r["FOMC"]["median_move"], r["CPI"]["median_move"]) == (14.78, 19.92)
    assert r["NFP"]["median_move"] == pytest.approx(23.65)


def test_a_reaction_table_that_disagrees_with_itself_fails(tmp_path):
    text = open(os.path.join(ROOT, W.REACTIONS_FILE)).read()
    bad = tmp_path / "r.md"
    bad.write_text(text.replace("| 2026-01-13 CPI | 4600.94 | +10.62 | +25.63 | kept |",
                                "| 2026-01-13 CPI | 4600.94 | +10.62 | +25.63 | reversed |"))
    with pytest.raises(W.InputError):
        W.read_reactions(str(bad))


# ── each figure follows its bars ─────────────────────────────────────────────

def test_figures_follow_the_bars(sunday, bars):
    d1, h1 = bars["D"], bars["H1"]
    t = sunday["trend_13w"]
    ch = d1["C"][-1] - d1["C"][-66]
    assert t["change"] == round(ch, 2)
    assert t["direction"] == ("up" if ch > 0 else "down")
    assert (t["last_close"], t["base_close"]) == (round(d1["C"][-1], 2), round(d1["C"][-66], 2))
    week = [i for i, x in enumerate(d1["t"]) if G.trading_week(x) == (2026, 47)]
    lw = sunday["last_week"]
    assert lw["open"] == round(d1["O"][week[0]], 2) and lw["close"] == round(d1["C"][week[-1]], 2)
    hi, lo = max(d1["H"][i] for i in week), min(d1["L"][i] for i in week)
    assert (lw["high"], lw["low"], lw["range"]) == (round(hi, 2), round(lo, 2), round(hi - lo, 2))
    hours = [j for j, x in enumerate(h1["t"]) if G.trading_week(x) == (2026, 47)]
    jh = max(hours, key=lambda j: h1["H"][j])
    assert lw["high_at_pt"] == W.to_display(h1["t"][jh], "day_date")
    atr = sum(max(d1["H"][i] - d1["L"][i], abs(d1["H"][i] - d1["C"][i - 1]), abs(d1["L"][i] - d1["C"][i - 1]))
              for i in range(len(d1["C"]) - 14, len(d1["C"]))) / 14
    v = sunday["volatility"]
    assert v["atr_daily"] == round(atr, 2)
    assert v["atr_pct_of_price"] == round(atr / d1["C"][-1] * 100, 3)
    assert lw["range_atr"] == round((hi - lo) / atr, 2)
    pct = atr / d1["C"][-1] * 100
    assert v["tercile"] == ("low" if pct < 1.206 else "middle" if pct <= 1.480 else "high")
    assert sunday["price"]["value"] == round(bars["M15"]["C"][-1], 2)


def test_levels_nearest_first_each_side(sunday, bars):
    price, atr = bars["M15"]["C"][-1], sunday["volatility"]["atr_daily"]
    lv = sunday["levels"]
    assert lv, "no levels"
    for side in ("above", "below"):
        rows = [x for x in lv if x["side"] == side]
        assert 1 <= len(rows) <= 6
        dists = [x["distance"] for x in rows]
        assert dists == sorted(dists), f"{side} not nearest first"
        for x in rows:
            assert (x["price"] > price) == (side == "above")
            assert x["distance"] == pytest.approx(abs(x["price"] - price), abs=0.006)
            assert x["distance_atr"] == pytest.approx(abs(x["price"] - price) / atr, abs=0.011)
    # nothing nearer was left out
    _, every = G.levels_now(bars, W.week_open(datetime(2026, 11, 23).date()))
    above = sorted({round(p, 2) for *_, p in every if p > price})[:6]
    assert [x["price"] for x in lv if x["side"] == "above"] == above


def test_weekend_levels_are_read_for_the_coming_open(sunday, bars):
    """The prior-week levels are the week just ended (16-20 Nov), not the week
    before it: at a Sunday hour gold_levels.trading_week still names the
    ended week, so the script reads the levels for Sunday's 5 PM New York open."""
    lw = sunday["last_week"]
    by_kind = {x["price"]: x["kind_plain"] for x in sunday["levels"]}
    for p, word in ((lw["high"], "prior week's high"), (lw["low"], "prior week's low")):
        if p in by_kind:
            assert word in by_kind[p]
    _, every = G.levels_now(bars, W.week_open(datetime(2026, 11, 23).date()))
    pweek = sorted(round(p, 2) for k, lid, p in every if k == "PWEEK")
    assert pweek == sorted([lw["low"], lw["high"]])


def test_midweek_reads_levels_now_and_flags_the_partial_week(tmp_path):
    b = make_bars(end=datetime(2026, 11, 19, 12, 0, tzinfo=UTC))        # Thu 19 Nov 4 AM PT
    b["D"] = {k: v[:-1] for k, v in b["D"].items()}                      # session in progress omitted
    rc, d = run(tmp_path, b, now="2026-11-19T04:20:00-08:00", rows=OLD_CAL)
    assert rc == 0
    assert d["levels_meta"]["as_of_pt"] == "Thu 19 Nov 2026 4:00 AM PT"
    assert "hour in progress" in d["levels_meta"]["note"]
    assert d["last_week"]["complete"] is False and d["last_week"]["sessions"] == 3
    assert "not over" in d["last_week"]["note"]
    # the hour of the high and low comes from the completed sessions only, as the daily bars
    # do: hours of the session in progress (Wed 4 PM New York onward) never count
    done = W.session_close(b["D"]["t"][-1])
    hours = [j for j, x in enumerate(b["H1"]["t"]) if G.trading_week(x) == (2026, 47) and x < done]
    jl = min(hours, key=lambda j: b["H1"]["L"][j])
    assert d["last_week"]["low_at_pt"] == W.to_display(b["H1"]["t"][jl], "day_date")
    assert d["last_week"]["high_at_pt"] is not None


def test_in_progress_session_never_moves_the_week_low_hour(tmp_path):
    b = make_bars(end=datetime(2026, 11, 19, 12, 0, tzinfo=UTC))
    b["D"] = {k: v[:-1] for k, v in b["D"].items()}
    b["H1"]["L"][-1] = min(b["H1"]["L"]) - 50                            # a new low in the open session
    rc, d = run(tmp_path, b, now="2026-11-19T04:20:00-08:00", rows=OLD_CAL)
    assert rc == 0 and d["last_week"]["low_at_pt"] is not None
    assert d["last_week"]["low"] == round(min(b["D"]["L"][i] for i, x in enumerate(b["D"]["t"])
                                              if G.trading_week(x) == (2026, 47)), 2)


def test_a_side_with_no_level_is_said(tmp_path):
    b = make_bars()
    b["M15"] = {**b["M15"], "C": b["M15"]["C"][:-1] + [100.0]}          # below every level
    rc, d = run(tmp_path, b)
    meta = d["levels_meta"]
    assert rc == 0 and meta["count_below"] == 0 and meta["count_above"] == 6
    assert meta["sides_note"] == "No qualifying level below the price."


# ── the calendar that does not cover the week ────────────────────────────────

def test_calendar_not_covering_the_week_is_flagged_never_silent(tmp_path, bars):
    rc, d = run(tmp_path, bars, rows=OLD_CAL)
    assert rc == 0
    cal = d["calendar"]
    assert cal["covers_week"] is False
    assert cal["events"] == []
    assert cal["covers_to_pt"] == "Sat 21 Nov 8:59 PM PT"
    assert "Next week's calendar is fetched Sunday 12:00 PM PT" in cal["note"]
    assert "not known yet" in cal["note"]


def test_covering_calendar_with_no_us_release_says_so(tmp_path, bars):
    rows = [("2026-11-25 07:00", "EUR", "CPI Flash Estimate y/y", "", "", "High")]
    rc, d = run(tmp_path, bars, rows=rows)
    assert rc == 0
    assert d["calendar"]["covers_week"] is True and d["calendar"]["events"] == []
    assert "has none for this week" in d["calendar"]["note"]


def test_an_empty_event_list_always_carries_a_flag_or_a_note(tmp_path, bars):
    for rows in (OLD_CAL, [("2026-11-25 07:00", "EUR", "CPI Flash Estimate y/y", "", "", "High")]):
        rc, d = run(tmp_path, bars, rows=rows)
        cal = d["calendar"]
        assert cal["events"] == []
        assert cal["covers_week"] is False or "none" in cal["note"]


# ── times, language, unknowns ────────────────────────────────────────────────

TIME_KEYS = {"generated_at_pt", "as_of_pt", "last_session_pt", "base_session_pt", "high_at_pt",
             "low_at_pt", "covers_from_pt", "covers_to_pt", "time_pt"}


def test_every_time_is_12_hour_pt(sunday, tmp_path, bars):
    _, mid = run(tmp_path, bars, rows=OLD_CAL)
    for d in (sunday, mid):
        seen = 0
        for k, s in strings(d):
            assert not CLOCK_24.findall(s), f"24-hour time in {k}: {s!r}"
            if k in TIME_KEYS:
                assert CLOCK_12.match(s), f"{k} not 12-hour PT: {s!r}"
                seen += 1
            if k == "window_pt":
                assert WINDOW.match(s), f"window not 12-hour PT: {s!r}"
        assert seen >= 8


def test_clock_windows_on_the_winter_clock(sunday):
    assert [c["window_pt"] for c in sunday["clock"]] == [
        "4–8 AM PT", "5–6 AM PT", "5–6 PM PT", "1–2 PM PT", "8–9 PM PT", "2–3 PM PT"]
    assert "67%" in sunday["clock"][0]["text"]


def test_plain_language_in_every_text_field(sunday, tmp_path, bars):
    _, mid = run(tmp_path, bars, rows=OLD_CAL)
    for d in (sunday, mid):
        for k, s in strings(d):
            assert not BANNED.search(s), f"banned token in {k}: {s!r}"
            if k in TECH_KEYS or k in ENUM_KEYS:
                continue
            assert not re.search(r"\bATR\b", s), f"'ATR' in plain text {k}: {s!r}"
            assert not BANNED_RAW.search(s), f"internal name in {k}: {s!r}"


def test_both_sides_present_leaves_the_sides_note_empty(sunday):
    meta = sunday["levels_meta"]
    assert meta["count_above"] >= 1 and meta["count_below"] >= 1 and meta["sides_note"] == ""


def test_unknown_is_null_never_zero(sunday, tmp_path):
    assert all(x["visits"] is None and x["held"] is None for x in sunday["levels"])
    assert "Unknown, not zero" in sunday["levels_meta"]["history"]
    short = make_bars()
    short["D"] = {k: v[-40:] for k, v in short["D"].items()}           # 40 sessions: < 66
    rc, d = run(tmp_path, short)
    assert rc == 0
    t = d["trend_13w"]
    assert t["direction"] == "unknown"
    assert t["change"] is None and t["last_close"] is None and t["base_close"] is None
    assert "Not enough daily history" in t["note"]


def test_stale_price_is_flagged_and_fresh_is_not(sunday, tmp_path):
    p = sunday["price"]
    assert p["stale"] is True and p["age_minutes"] == 46 * 60 + 31   # Fri 2:00 PM -> Sun 12:31 PM
    assert "1d 22h old" in p["note"]
    fresh = make_bars(end=datetime(2026, 11, 19, 12, 0, tzinfo=UTC))
    fresh["D"] = {k: v[:-1] for k, v in fresh["D"].items()}
    rc, d = run(tmp_path, fresh, now="2026-11-19T04:20:00-08:00", rows=OLD_CAL)
    assert d["price"]["stale"] is False and d["price"]["age_minutes"] == 20 and d["price"]["note"] == ""


def test_evidence_items_are_sourced(sunday):
    ev = sunday["evidence"]
    assert 6 <= len(ev) <= 10
    allowed = {"TESTED descriptive", "REFUTED", "UNTESTED", "INCONCLUSIVE", "UNINFORMATIVE"}
    findings = open(os.path.join(ROOT, "foundation", "research_findings.md")).read()
    for e in ev:
        assert e["status"] in allowed and e["claim"] and e["source"]
        for path in re.findall(r"[\w/.-]+\.md", e["source"]):
            assert os.path.isfile(os.path.join(ROOT, path)), path
        # R-numbers cited after research_findings.md are findings; others
        # (e.g. "owner rulings R2" in a report citation) are ruling ids.
        cited = e["source"].split("research_findings.md", 1)[1] if "research_findings.md" in e["source"] else ""
        for r in re.findall(r"\bR(\d+)\b", cited):
            assert f"| R{r} |" in findings, f"R{r} not in research_findings"
    assert "20 of 28" in ev[-1]["claim"]


# ── atomic write, exit codes, read-only ──────────────────────────────────────

def test_a_failed_write_leaves_no_file_and_keeps_the_old_one(tmp_path, bars, monkeypatch):
    out = tmp_path / "week.json"
    real_dump = json.dump

    def half(obj, f, **k):
        f.write('{"schema": 1, "half":')
        raise OSError("disk full")
    monkeypatch.setattr(W.json, "dump", half)
    cal = write_cal(tmp_path / "cal.csv", CAL_ROWS)
    rc = W.main(["--out", str(out), "--now", SUNDAY, "--calendar", cal], fetch=lambda: bars)
    assert rc == 2 and not out.exists()
    assert [n for n in os.listdir(tmp_path) if n.startswith(".week_ahead.")] == []
    out.write_text("OLD\n")
    rc = W.main(["--out", str(out), "--now", SUNDAY, "--calendar", cal], fetch=lambda: bars)
    assert rc == 2 and out.read_text() == "OLD\n"
    monkeypatch.setattr(W.json, "dump", real_dump)


def test_exit_codes(tmp_path, bars, capsys):
    cal = write_cal(tmp_path / "cal.csv", CAL_ROWS)
    out = str(tmp_path / "w.json")
    assert W.main(["--out", out, "--now", SUNDAY, "--calendar", cal], fetch=lambda: bars) == 0
    assert "week ahead written" in capsys.readouterr().out

    def no_bars():
        raise W.InputError("no D bars for gold (timeout)")

    def crash():
        raise KeyError("boom")
    cases = [
        (["--now", "yesterday", "--calendar", cal], lambda: bars, "not an ISO 8601 time"),
        (["--now", "2026-11-22T12:31:00", "--calendar", cal], lambda: bars, "needs a UTC offset"),
        (["--now", SUNDAY, "--calendar", str(tmp_path / "missing.csv")], lambda: bars, "could not be read"),
        (["--now", SUNDAY, "--calendar", cal], no_bars, "no D bars for gold"),
        (["--now", SUNDAY, "--calendar", cal], crash, "KeyError"),
    ]
    for args, fetch, why in cases:
        o = tmp_path / "fail.json"
        assert W.main(["--out", str(o), *args], fetch=fetch) == 2
        text = capsys.readouterr().out
        assert text.startswith("WEEK AHEAD FAILED") and why in text and "Nothing was written" in text
        assert not o.exists()
    empty = tmp_path / "empty.csv"
    empty.write_text("time,currency,event,actual,forecast,previous,impact\n")
    assert W.main(["--out", str(tmp_path / "e.json"), "--now", SUNDAY, "--calendar", str(empty)],
                  fetch=lambda: bars) == 2
    assert "is empty" in capsys.readouterr().out


def test_cli_exit_code_and_reason_on_stdout(tmp_path):
    """The real command line, failing before any fetch (no network)."""
    p = subprocess.run([sys.executable, SCRIPT, "--out", str(tmp_path / "x.json"), "--now", "nope"],
                       cwd=tmp_path, capture_output=True, text=True, timeout=120,
                       env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    assert p.returncode == 2
    assert p.stdout.startswith("WEEK AHEAD FAILED: --now is not an ISO 8601 time")
    assert not (tmp_path / "x.json").exists()


def test_nothing_but_the_output_is_opened_for_writing(tmp_path, bars, monkeypatch):
    """Ledger copies sit in the working directory; the run must open none of
    them (or anything else) for writing, and leave every file byte-identical."""
    monkeypatch.chdir(tmp_path)
    for name in ("calendar.csv", "notification_log.csv", "release_actuals_log.csv"):
        src = os.path.join(ROOT, name)
        if name == "calendar.csv":
            write_cal(tmp_path / name, CAL_ROWS)
        elif os.path.exists(src):
            (tmp_path / name).write_bytes(open(src, "rb").read())
        else:
            (tmp_path / name).write_text("x\n")
    (tmp_path / "logs").mkdir()
    (tmp_path / "logs" / "day.log").write_text("log\n")
    out_dir = tmp_path / "out"
    out_dir.mkdir()

    def digest():
        return {os.path.join(d, f): hashlib.sha256(open(os.path.join(d, f), "rb").read()).hexdigest()
                for d, _, fs in os.walk(tmp_path) for f in fs if not d.startswith(str(out_dir))}
    before = digest()
    writes = []
    real_open, real_os_open = builtins.open, os.open

    def spy_open(file, mode="r", *a, **k):
        if any(c in mode for c in "wax+"):
            writes.append(("open", str(file)))
        return real_open(file, mode, *a, **k)

    def spy_os_open(path, flags, *a, **k):
        if flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_APPEND):
            writes.append(("os.open", str(path)))
        return real_os_open(path, flags, *a, **k)
    monkeypatch.setattr(builtins, "open", spy_open)
    monkeypatch.setattr(os, "open", spy_os_open)
    rc = W.main(["--out", str(out_dir / "week.json"), "--now", SUNDAY], fetch=lambda: bars)
    monkeypatch.setattr(builtins, "open", real_open)
    monkeypatch.setattr(os, "open", real_os_open)
    assert rc == 0
    assert writes and all(os.path.dirname(p) == str(out_dir) and
                          os.path.basename(p).startswith(".week_ahead.") for _, p in writes), writes
    assert digest() == before
    assert os.listdir(out_dir) == ["week.json"]


def test_the_script_has_no_ledger_writer():
    src = open(SCRIPT).read()
    for token in ("ledger_io", "append_row", "atomic_write_rows", "migrate_header", '"a")', "'a')"):
        assert token not in src, token


# ── US market holidays (added 2026-11-21) ────────────────────────────────────

GOLD_UNVERIFIED = "not verified for OANDA gold — check before trading"
NYSE = "https://www.nyse.com/markets/hours-calendars"
SIFMA = "https://www.sifma.org/resources/guides-playbooks/holiday-schedule"
HOLIDAY_KEYS = {"date", "day", "name", "markets", "gold_hours", "releases_note", "source"}


def table_weeks():
    """Every Monday the holiday table answers for."""
    m = W.HOLIDAYS_COVER[0]
    while m + timedelta(days=4) <= W.HOLIDAYS_COVER[1]:
        yield m
        m += timedelta(days=7)


def test_thanksgiving_week_shows_thursday_and_the_friday_early_close(sunday):
    rows = sunday["holidays"]
    assert [(r["date"], r["day"]) for r in rows] == [("2026-11-26", "Thu"), ("2026-11-27", "Fri")]
    thu, fri = rows
    assert thu["name"] == "Thanksgiving (US)"
    assert thu["markets"] == ("US stock markets (NYSE): closed all day. US bond market "
                              "(SIFMA recommendation): closed all day.")
    # NYSE 1:00 PM New York and SIFMA 2:00 PM New York, in PT
    assert fri["markets"] == ("US stock markets (NYSE): closing early at 10:00 AM PT. US bond "
                              "market (SIFMA recommendation): closing early at 11:00 AM PT.")
    for r in rows:
        assert set(r) == HOLIDAY_KEYS
        assert r["gold_hours"] == GOLD_UNVERIFIED          # never guessed hours
        assert NYSE in r["source"] and SIFMA in r["source"]
        assert "live calendar shows the actual times" in r["releases_note"]
    assert "moved" in thu["releases_note"] and "early-close" in fri["releases_note"]
    # AF-1 (17 Dec 2026), old -> new: "Gold's own holiday hours are not verified" -> gold's closures were
    # checked against its 5-minute candles 2022-2026 (one_source_fixes_spec.md §1); early closes were not.
    assert "Gold closed on Good Friday and on Christmas and New Year's Day as observed in 2022–2026" in sunday["holidays_note"]
    assert "early closes were not checked" in sunday["holidays_note"]


def test_a_week_with_no_holiday_gives_an_empty_list_and_says_so(tmp_path):
    late = make_bars(end=datetime(2026, 12, 4, 22, 0, tzinfo=UTC))      # through Fri 4 Dec
    rc, d = run(tmp_path, late, now="2026-12-06T12:31:00-08:00")
    assert rc == 0 and d["week"]["start_date"] == "2026-12-07"
    assert d["holidays"] == []
    assert d["holidays_note"] == "No US market holidays this week."


def test_every_table_week_is_never_silent_and_rows_land_on_their_dates():
    seen = {}
    for monday in table_weeks():
        rows, note = W.holidays_section(monday)
        assert note, monday
        if not rows:
            assert note.startswith(("No US market holidays this week.",
                                    "No US stock market holidays this week")), (monday, note)
        for r in rows:
            day = datetime.strptime(r["date"], "%Y-%m-%d").date()
            assert monday <= day <= monday + timedelta(days=4)
            assert r["day"] == f"{day:%a}"
            seen[r["date"]] = r
    assert set(seen) == {"2026-11-26", "2026-11-27", "2026-12-24", "2026-12-25", "2026-12-31",
                         "2027-01-01", "2027-01-18"}
    assert "closing early at 10:00 AM PT" in seen["2026-12-24"]["markets"]
    assert "(NYSE): open at normal hours" in seen["2026-12-31"]["markets"]
    assert "closing early at 11:00 AM PT" in seen["2026-12-31"]["markets"]
    assert "(SIFMA recommendation): not verified" in seen["2027-01-18"]["markets"]


def test_bond_market_after_sifmas_published_list_is_said_unverified():
    rows, note = W.holidays_section(datetime(2027, 1, 11).date())
    assert rows == [] and note.startswith("No US stock market holidays this week (NYSE).")
    assert "not verified for this week" in note
    _, dec = W.holidays_section(datetime(2026, 11, 30).date())
    assert dec == "No US market holidays this week."


def test_a_week_outside_the_table_is_unknown_never_holiday_free():
    for monday in (datetime(2026, 11, 9).date(), datetime(2027, 2, 1).date()):
        rows, note = W.holidays_section(monday)
        assert rows == []
        assert "not known" in note and "No US" not in note


def test_holiday_fields_are_plain_and_12_hour_in_every_table_week():
    swept = set()
    for monday in table_weeks():
        rows, note = W.holidays_section(monday)
        for k, s in strings({"holidays": rows, "holidays_note": note}):
            swept.add(k)
            assert not BANNED.search(s), f"banned token in {k}: {s!r}"
            assert not CLOCK_24.findall(s), f"24-hour time in {k}: {s!r}"
            if k in TECH_KEYS or k in ENUM_KEYS or k == "date":
                continue
            assert not re.search(r"\bATR\b", s), f"'ATR' in plain text {k}: {s!r}"
            assert not BANNED_RAW.search(s), f"internal name in {k}: {s!r}"
    assert swept == HOLIDAY_KEYS | {"holidays_note"}


def test_every_holiday_row_cites_a_web_source():
    for day, name, stocks, bonds, sources in W.HOLIDAYS:
        assert sources and all(u.startswith("https://") for u in sources), name
        assert W.NYSE_URL in sources and W.SIFMA_URL in sources, name
        assert W.HOLIDAYS_COVER[0] <= day <= W.HOLIDAYS_COVER[1], name


def test_gold_reopens_3pm_pt_sunday():
    # OANDA's first Sunday hourly gold bar starts 3:00 PM PT (Sun 15 Nov 2026,
    # read-only pull 2026-11-21); FX opens an hour earlier. Correction
    # 2026-11-21: this was 5:00 PM New York (2:00 PM PT) before.
    opens = W.week_open(datetime(2026, 11, 23).date())
    assert opens.astimezone(ZoneInfo("America/Los_Angeles")).strftime("%a %d %b %I:%M %p") == "Sun 22 Nov 03:00 PM"


def test_week_ahead_session_report_path_exists():
    # The session report moved into studies/timing_and_move_size/ on 2026-12-10;
    # a stale path would drop that section of the plan without saying why.
    assert os.path.isfile(os.path.join(ROOT, W.SESSION_REPORT)), W.SESSION_REPORT
