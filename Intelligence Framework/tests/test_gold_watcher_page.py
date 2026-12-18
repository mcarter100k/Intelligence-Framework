"""
test_gold_watcher_page.py — GW-1's stages and the "where we are" page (plan Task 4).

docs/specs/gold_watcher_spec.md Part 1 (the stages table), §2.3 (stages, NEARING, the page), AGENTS.md rules 4, 8 and 9.
The stage is read from the frozen replay's state; the page is rendered from run_record's summary. Most records here
are made by hand (every level worked out below); a few come from Task 1's hand-made candles through the real replay.
Nothing is fetched and no file outside tmp_path is touched.
"""
import os
from datetime import datetime, timedelta, timezone

import pytest

import gold_pullback_rule as R
import gold_watcher as W
from _plain_english import BANNED, BANNED_RAW
from test_gold_pullback_rule import Q, above, drift, scenario, to_stop, to_target, touch

UTC = timezone.utc
NOW = datetime(2026, 12, 17, 17, 20, tzinfo=UTC)           # Thu 17 Dec 2026 9:20 AM PT, gold open
ORDER_T = datetime(2026, 12, 17, 14, tzinfo=UTC)           # Thu 17 Dec 6:00 AM PT


def made(outcome="open", side="long", exit_how=None, **kw):
    """A replay record by hand. Buy: A 3600, top 3700, daily range 40 -> order line 3700 - 0.382 * 100 = 3661.80,
    stop 3700 - 50 - 0.05 * 40 = 3648.00, target 3700 + 27 - 0.02 * 40 = 3726.20. Sell, the mirror about 3700 on the
    other side: A 3800, bottom 3700 -> order line 3738.20, stop 3752.00, target 3673.80 (mirror(p) = 7400 - p)."""
    A, B, atr = (3600.0 if side == "long" else 3800.0), 3700.0, 40.0
    if side == "long":
        z, stop, target, _ = R.levels(A, B, atr)
    else:
        z, stop, target = (-v for v in R.levels(-A, -B, atr)[:3])
    rec = {"key": f"{ORDER_T:%Y-%m-%dT%H:%MZ} {side}", "rule_id": R.RULE_ID, "side": side, "A": A,
           "B0": B, "atr": atr, "entry0": z, "stop0": stop, "target0": target, "order_t": ORDER_T, "cancel_by": None,
           "outcome": outcome, "decided_t": None, "B": B, "entry": z, "stop": stop, "target": target,
           "fill_t": None, "fill_px": None, "exit_how": exit_how, "exit_detail": exit_how, "exit_t": None,
           "exit_px": None, "gross_r": None, "cost_r": None, "r": None}
    if outcome == "filled":
        rec.update(fill_t=ORDER_T + timedelta(hours=1), fill_px=z)
    rec.update(kw)
    return rec


def mirror(p, side):
    return p if side == "long" else 7400.0 - p


def summary(replay=(), ok=True, source=W.RECORD, side="long", reason=None, errors=(), counts=None, **kw):
    out = {"ok": ok, "reason": reason, "source": source, "side": side,
           "side_reason": "The trend record says long for December 2026, in force since Tue 01 Dec 2026 2:00 PM PT.",
           "files": None, "written": dict.fromkeys(W.LEDGERS, 0), "late": 0, "missed": [], "disagreements": [],
           "pending": [], "random_waiting": [], "stranded": [], "errors": list(errors), "replay": list(replay),
           "counts": counts if counts is not None else ({"orders": 1, "ends": 0, "trades": 0, "late": 0, "missed": 0,
                                                         "random": 0, "total_r": 0.0} if ok else {})}
    out.update(kw)
    return out


def flat_bars(close=3680.0, first=datetime(2026, 12, 1, tzinfo=UTC)):
    """A few 15-minute and 4-hour candles: no swing; the last 15-minute close is `close`."""
    t = [first + k * Q for k in range(20)]
    h4 = [first + k * R.H4BAR for k in range(12)]
    hi = [3690, 3692, 3694, 3696, 3720, 3696, 3694, 3692, 3690, 3688, 3686, 3684]   # a 4-bar swing high at 3720
    lo = [3650, 3648, 3646, 3644, 3640, 3610, 3642, 3644, 3646, 3648, 3650, 3652]   # a 4-bar swing low at 3610
    return {"M15": {"t": t, "O": [close] * 20, "H": [close + 1] * 20, "L": [close - 1] * 20, "C": [close] * 20},
            "H4": {"t": h4, "O": [3670.0] * 12, "H": [float(v) for v in hi], "L": [float(v) for v in lo], "C": [3670.0] * 12},
            "H1": {"t": t[::4], "O": [close] * 5, "H": [close] * 5, "L": [close] * 5, "C": [close] * 5},
            "D": {"t": [first], "O": [close], "H": [close], "L": [close], "C": [close]}}


CAL = ([{"time": "2026-12-18 13:30", "currency": "USD", "event": "Core PCE Price Index m/m", "impact": "High"},
        {"time": "2026-12-16 13:30", "currency": "USD", "event": "Core Retail Sales m/m", "impact": "High"}], "")


def page(s, bars=None, **kw):
    return W.render_page(NOW, s, bars=bars if bars is not None else flat_bars(), calendar=kw.pop("calendar", CAL), **kw)


def plain(text):
    assert not BANNED.search(text), BANNED.search(text).group(0)
    assert not BANNED_RAW.search(text), BANNED_RAW.search(text).group(0)


# ── stage: every rule outcome has its stage ──────────────────────────────────

@pytest.mark.parametrize("outcome,exit_how,want", [
    ("open", None, W.FORMING),
    ("filled", "open", W.FILLED),
    ("filled", "target", W.WON),
    ("filled", "stop", W.STOPPED),
    ("filled", "time", W.TIME_UP),
    ("left without a pullback", None, W.MOVED_ON),
    ("no pullback in time", None, W.NO_PULLBACK),
    ("below 1:3", None, W.SKIPPED),
    ("opened through stop", None, W.SKIPPED),
    ("cancelled", None, W.CANCELLED),
    ("side changed", None, W.CANCELLED),
])
def test_each_rule_outcome_is_its_stage(outcome, exit_how, want):
    assert W.stage(made(outcome, exit_how=exit_how)) == want


def test_no_record_is_quiet_and_the_stage_names_are_the_specs():
    assert W.stage(None) == W.QUIET
    assert W.STAGES == ("QUIET", "SETUP FORMING", "NEARING", "FILLED", "SKIPPED", "WON", "STOPPED", "TIME UP",
                        "MOVED ON WITHOUT US", "NO PULLBACK IN TIME", "CANCELLED")


def test_an_unknown_outcome_is_refused_not_guessed():
    with pytest.raises(ValueError):
        W.stage(made("something new"))


@pytest.mark.parametrize("side", ["long", "short"])
def test_nearing_is_within_a_quarter_of_the_daily_range_of_the_order_line(side):
    r = made(side=side)
    sgn = 1 if side == "long" else -1
    edge = r["entry"] + sgn * 0.25 * r["atr"]                 # 10.00 from the order line, on the top's side
    assert W.stage(r, last_close=edge) == W.NEARING
    assert W.stage(r, last_close=edge + sgn * 0.01) == W.FORMING
    assert W.stage(r, last_close=None) == W.FORMING


def test_nearing_never_changes_a_finished_stage_or_a_waiting_order():
    near = made()["entry"] + 1
    assert W.stage(made("filled", exit_how="open"), last_close=near) == W.FILLED
    assert W.stage(made(), last_close=near, pending=True) == W.FORMING


def test_stages_reached_name_each_stage_with_its_time_in_order():
    r = made("filled", exit_how="stop", exit_px=3648.0, exit_t=ORDER_T + timedelta(hours=3),
             decided_t=ORDER_T + timedelta(hours=3), r=-1.02)
    got = W.stages_reached(r, NOW)
    assert got == [(W.FORMING, ORDER_T), (W.FILLED, ORDER_T + timedelta(hours=1) + Q),
                   (W.STOPPED, ORDER_T + timedelta(hours=3))]
    nearing = W.stages_reached(made(), NOW, last_close=made()["entry"] + 1)
    assert nearing == [(W.FORMING, ORDER_T), (W.NEARING, NOW)]


def test_the_real_replay_gives_the_stages():
    """Task 1's hand-made buy through the frozen rule: waiting, filled, won, stopped, moved on."""
    cases = [(lambda x: above(x, 3), W.FORMING), (lambda x: [touch(x)] + drift(x, 2), W.FILLED),
             (lambda x: [touch(x), to_target(x)], W.WON), (lambda x: [touch(x), to_stop(x)], W.STOPPED),
             (lambda x: above(x) + [(x["B0"], x["target"] + 0.05 * x["u"], x["B0"] - 0.3 * x["u"], x["target"])],
              W.MOVED_ON)]
    for tail, want in cases:
        bars, fr, x, tt = scenario(tail)
        (rec,) = R.replay(bars, lambda t: "long", lambda t: 5.0, R.NEVER.replace(year=1900), R.NEVER)
        assert W.stage(rec, last_close=bars["M15"]["C"][-1]) == want, tail


# ── the page ─────────────────────────────────────────────────────────────────

def test_the_page_has_its_parts():
    text = page(summary([made()]))
    for part in ("GOLD WATCHER", "Thu 17 Dec 2026 9:20 AM PT",                      # title and run time
                 "Buy side (trend up)", "RECORD", "The trend record says long",       # side, source, reason
                 "Swing high $3,720.00", "Swing low $3,610.00",                      # the last 4-bar swings
                 "SETUP FORMING", "$3,661.80", "$3,648.00", "$3,726.20", "to 1",       # stage and levels
                 "Core PCE Price Index m/m", "Fri 18 Dec 5:30 AM PT",                 # next release
                 "Too few to mean anything before 20",
                 "Gold is open now",
                 "This is a record of a rule, not a recommendation."):
        assert part in text, part
    assert "Core Retail Sales" not in text                                           # already past
    assert "Price is $18.20 from the order level; NEARING is within $10.00" in text  # 3680 - 3661.80
    plain(text)


def test_nearing_says_the_distance_once():
    text = page(summary([made()]), bars=flat_bars(close=3665.0))
    assert text.count("from the order level") == 1 and "Price $3,665.00 is $3.20 from the order level" in text


EARLIER = NOW - timedelta(minutes=30)


@pytest.mark.parametrize("stage_name,outcome,kw,last_close", [
    ("SETUP FORMING", "open", {}, 3690.0),
    ("NEARING", "open", {}, 3665.0),
    ("FILLED", "filled", {"exit_how": "open"}, 3670.0),
    ("SKIPPED", "below 1:3", {"decided_t": EARLIER}, 3670.0),
    ("SKIPPED", "opened through stop", {"decided_t": EARLIER}, 3640.0),
    ("WON", "filled", {"exit_how": "target", "exit_px": 3726.2, "exit_t": EARLIER, "decided_t": EARLIER, "r": 1.83}, 3730.0),
    ("STOPPED", "filled", {"exit_how": "stop", "exit_px": 3648.0, "exit_t": EARLIER, "decided_t": EARLIER, "r": -1.03}, 3640.0),
    ("TIME UP", "filled", {"exit_how": "time", "exit_px": 3680.0, "exit_t": EARLIER, "decided_t": EARLIER, "r": 1.2}, 3680.0),
    ("MOVED ON WITHOUT US", "left without a pullback", {"decided_t": EARLIER}, 3730.0),
    ("NO PULLBACK IN TIME", "no pullback in time", {"decided_t": EARLIER}, 3700.0),
    ("CANCELLED", "side changed", {"decided_t": EARLIER}, 3700.0),
    ("CANCELLED", "cancelled", {"decided_t": EARLIER}, 3700.0),
])
@pytest.mark.parametrize("side", ["long", "short"])
def test_each_stage_is_rendered_plainly(stage_name, outcome, kw, last_close, side):
    kw = {k: (mirror(v, side) if k == "exit_px" else v) for k, v in kw.items()}
    rec = made(outcome, side=side, **kw)
    text = page(summary([rec], side=side), bars=flat_bars(close=mirror(last_close, side)))
    assert W.stage(rec, last_close=mirror(last_close, side)) == stage_name
    if stage_name in W.ENDINGS:
        assert "Stage now: QUIET" in text and f"Last setup: {stage_name}" in text
    else:
        assert f"Stage now: {stage_name}" in text
    assert ("Sell side (trend down)" if side == "short" else "Buy side (trend up)") in text
    plain(text)


def test_a_waiting_order_is_named_with_why_it_waits():
    r = made("cancelled", decided_t=ORDER_T + timedelta(hours=5))
    s = summary([r], pending=[{"key": r["key"], "since": r["decided_t"],
                               "why": "The order from Thu 17 Dec 6:00 AM PT waits: the trend record has no line yet."}])
    text = page(s)
    assert "Stage now: SETUP FORMING" in text and "waits: the trend record has no line yet" in text
    assert "CANCELLED" not in text
    plain(text)


# ── rules 8 and 9: "no setup yet" is not "not running" ───────────────────────

def test_no_setup_yet_says_since_when():
    text = page(summary([], counts={"orders": 0, "ends": 0, "trades": 0, "late": 0, "missed": 0, "random": 0,
                                    "total_r": 0.0}))
    assert "Stage now: QUIET" in text
    assert "no setup on the trend's side in the candles seen, back to Mon 30 Nov 2026 4:00 PM PT" in text
    assert "did not complete" not in text.lower()
    assert "Orders 0" in text
    plain(text)


@pytest.mark.parametrize("why", [
    "No candles: gold's 15-minute candles could not be read (request timed out). Nothing was written; the next run tries again.",
    "The frozen rule's file has changed (fingerprint 0123456789ab, pinned dc73fedfca98), so nothing was written. A changed rule is a new candidate with its own empty record.",
    "The trend record could not be read ([Errno 2] No such file: '/x/trend_record.csv'), so nothing was written.",
])
def test_a_run_that_did_not_complete_never_reads_as_quiet(why):
    text = page(summary([], ok=False, reason=why), bars={})
    assert "THIS RUN DID NOT COMPLETE" in text
    assert "no setup" not in text.lower() and "QUIET" not in text
    assert "Orders 0" not in text and "not zero: unknown" in text
    assert why.split(":")[0].split("(")[0].strip()[:20] in text
    plain(text)


def test_a_failed_ledger_write_is_loud_on_the_page_and_its_file_names_are_said_plainly():
    s = summary([made()], ok=False, errors=["the record could not be written: pullback_orders.csv's header is not "
                                            "the watcher's; nothing was added to it"])
    text = page(s)
    assert "THIS RUN DID NOT COMPLETE" in text and "the order ledger" in text
    plain(text)


def test_no_side_is_said_with_its_reason():
    s = summary([], side=None, source=W.NONE,
                side_reason="No side for January 2027: the trend record has no line for it, so no new orders.")
    text = page(s)
    assert "No side now" in text and "the trend record has no line for it" in text
    plain(text)


def test_the_page_says_how_to_tell_the_watcher_is_not_running():
    text = page(summary([]))
    assert "more than 30 minutes old" in text


def test_practice_is_marked_and_its_open_orders_note_is_shown():
    s = summary([made()], source=W.PRACTICE,
                side_reason="Practice only: the trend record's own rule says long for December 2026.")
    text = page(s)
    assert "PRACTICE" in text and "not graded" in text and "left unfinished in the practice files" in text
    plain(text)


def test_the_record_counts_late_missed_and_the_rest():
    s = summary([], counts={"orders": 7, "ends": 6, "trades": 4, "late": 2, "missed": 1, "random": 3, "total_r": 2.5},
                pending=[{"key": "k", "since": NOW, "why": "A buy setup waits for the trend record's line."}],
                disagreements=[{"key": "k", "row": "END", "fields": {}, "why": "x"}] * 2,
                stranded=["2026-10-01T06:00Z long"], random_waiting=["a", "b"])
    text = page(s)
    for part in ("Orders 7", "trades 4", "+2.50 R", "Written late: 2", "Missed stretches: 1",
                 "Waiting for the trend record's line: 1", "Disagreements with revised candles: 2",
                 "Orders left without an end: 1", "Trades waiting for their random-entry comparison: 2"):
        assert part in text, part
    plain(text)


def test_gold_closed_is_said():
    sat = datetime(2026, 12, 19, 18, tzinfo=UTC)
    text = W.render_page(sat, summary([]), bars=flat_bars(), calendar=CAL)
    assert "Gold is closed now" in text


@pytest.mark.parametrize("cal,want", [
    ((None, "the calendar file was not found"), "The calendar could not be read: the calendar file was not found"),
    (([{"time": "2026-12-08 13:30", "event": "Old", "impact": "High"}], ""), "not known"),
    (([{"time": "2026-12-16 13:30", "event": "Core Retail Sales m/m", "impact": "High"}], ""),
     "No high-impact US release is left in the calendar"),
])
def test_the_next_release_says_which_kind_of_none(cal, want):
    text = page(summary([]), calendar=cal)
    assert want in text
    plain(text)


def test_the_swings_use_the_rules_four_bar_swing():
    s = W.last_swings(flat_bars())
    assert (s["high"], s["low"]) == (3720.0, 3610.0)
    assert W.last_swings({}) is None


def test_messages_on_the_page():
    m = {"queued": 1, "held": 2, "muted": 3, "sent": 4, "fell_back": 1, "unconfirmed": 1}
    text = page(summary([]), messages=m)
    for part in ("Queued this run: 1", "Held for quiet hours: 2", "Muted, never sent: 3", "Sent by iMessage: 4",
                 "Sent as a Mac banner instead (the iMessage failed): 1", "Queued but never reported sent: 1"):
        assert part in text, part
    assert "The message log could not be read" in page(summary([]), messages=None)


def test_the_recipient_never_appears_on_the_page(monkeypatch):
    monkeypatch.setenv("IMESSAGE_TO", "+15550001111")
    text = page(summary([made()]))
    assert "15550001111" not in text and "IMESSAGE" not in text


def test_write_page_replaces_the_file(tmp_path):
    p = tmp_path / "logs" / "watcher" / "latest.txt"
    W.write_page("one\n", str(p))
    W.write_page("two\n", str(p))
    assert p.read_text() == "two\n"
    assert os.listdir(p.parent) == ["latest.txt"]


# ── a closed market is not a stopped watcher (final review I1, 18 Dec 2026) ─────────────────────────────────────
# With gold closed and the candles up to the close checked, the job does not run, so the page keeps its last run
# time through the weekend. It must say when the next run is, not tell the owner an old time means "not running".

@pytest.mark.parametrize("made,opens", [
    (datetime(2026, 12, 18, 22, 15, tzinfo=UTC), datetime(2026, 12, 20, 23, tzinfo=UTC)),   # Fri close -> Sun 6 PM NY
    (datetime(2026, 12, 24, 22, 15, tzinfo=UTC), datetime(2026, 12, 27, 23, tzinfo=UTC)),   # Christmas Fri 25 Dec
    (datetime(2026, 12, 17, 22, 15, tzinfo=UTC), datetime(2026, 12, 17, 23, tzinfo=UTC)),   # the daily break
])
def test_a_page_made_while_gold_is_closed_says_when_the_next_run_is(made, opens):
    text = W.render_page(made, summary([]), bars=flat_bars(), calendar=CAL)
    assert "Gold is closed now" in text
    assert f"runs again when gold opens, {W.to_display(opens)}" in text
    assert "not running" not in text
    plain(text)


def test_a_page_made_while_gold_is_open_says_how_to_tell_it_stopped():
    text = page(summary([]))
    assert "Gold is open now." in text
    assert f"more than {W.STALE_AFTER_MIN} minutes old while gold is open and the Mac is awake, the watcher is not " \
           "running" in text
