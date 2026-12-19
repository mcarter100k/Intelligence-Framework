"""
test_gold_watcher_messages.py — GW-1's message queue (plan Task 5), AGENTS.md rule 12: a notification is tested for
whether it should reach the owner, not only for what it says.

docs/specs/gold_watcher_spec.md §2.4 and §2.9 items 1, 5 and 6. Python only queues: it appends to
watcher_messages.csv (through ledger_io) and writes logs/watcher/outbox.txt; the shell wrapper (Task 7) sends and
reports back with mark_sent. Every file here is in tmp_path; nothing is fetched or sent.
"""
import csv
import os
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import pytest

import gold_pullback_rule as R
import gold_watcher as W
import ledger_io
import market_basics
from _plain_english import BANNED, BANNED_RAW
from test_gold_pullback_rule import Q, above, drift, session_day, to_stop, touch, window_at
from test_gold_watcher_page import ORDER_T, flat_bars, made, mirror, summary
from test_gold_watcher_record import (JAN, MIN, after, jan_bars, line, nov_bars, practice_inputs, write_book)

UTC = timezone.utc
PT = ZoneInfo("America/Los_Angeles")
DAY = datetime(2026, 12, 17, 9, 20, tzinfo=PT)              # Thu 17 Dec 2026 9:20 AM PT: open, not quiet
SINCE = datetime(2026, 12, 1, tzinfo=UTC)                   # the watcher began before every hand-made event
H = timedelta(hours=1)


def pt(y, mo, d, h, mi=0):
    return datetime(y, mo, d, h, mi, tzinfo=PT)


def q(now, s, log, muted=False, close=None, since=SINCE):
    return W.queue_messages(now, s, str(log), muted, last_close=close, since=since)


def rows(log):
    if not os.path.exists(log):
        return []
    with open(log, newline="") as f:
        return list(csv.DictReader(f))


def plain(text):
    assert not BANNED.search(text), BANNED.search(text).group(0)
    assert not BANNED_RAW.search(text), BANNED_RAW.search(text).group(0)


def stopped(**kw):
    """The hand-made buy: filled at 7:00 AM PT, stopped at 9:00 AM PT, -1.03 R."""
    t = ORDER_T + 3 * H
    return made("filled", exit_how="stop", exit_px=3648.0, exit_t=t, decided_t=t, r=-1.03, **kw)


@pytest.fixture
def log(tmp_path):
    return tmp_path / W.MESSAGES_FILE


# ── the log's columns and names ──────────────────────────────────────────────

def test_the_message_log_is_pinned():
    assert W.MESSAGES_FILE == "watcher_messages.csv"
    assert W.MESSAGE_FIELDS == ["key", "stage", "due_t", "status", "written_at", "text"]
    assert (W.QUEUED, W.SENT, W.FELL_BACK, W.MUTED, W.HELD) == ("QUEUED", "SENT", "FELL BACK", "MUTED", "HELD")
    assert W.OUTBOX == os.path.join("logs", "watcher", "outbox.txt")
    assert W.MUTE_FILE == "ALERTS_MUTED"


def test_a_new_setup_is_queued_with_its_words(log):
    (r,) = q(DAY, summary([made()]), log)
    assert (r["key"], r["stage"], r["status"]) == ("2026-12-17T14:00Z long SETUP FORMING", "SETUP FORMING", W.QUEUED)
    assert r["due_t"] == r["written_at"] == W.ts(DAY)
    assert r["text"].split("\n")[0] == "GOLD SETUP FORMING — buy side (trend up)"
    assert "Order level: buy at $3,661.80 (moves up while gold keeps rising)." in r["text"]
    assert "Stop $3,648.00. Target $3,726.20. Pays 4.4 to 1 right now." in r["text"]
    assert "Thu 17 Dec 6:00 AM PT" in r["text"]
    assert rows(log) == [r]


# ── rule 12: should it reach the owner? ──────────────────────────────────────

def test_two_consecutive_runs_one_message(log):
    assert len(q(DAY, summary([made()]), log)) == 1
    assert q(DAY + 15 * MIN, summary([made()]), log) == []
    assert len(rows(log)) == 1


def test_a_closed_market_with_unchanged_state_queues_nothing(log):
    fri = pt(2026, 12, 18, 13, 50)
    sat = pt(2026, 12, 19, 10, 0)
    assert market_basics.gold_open(fri) and not market_basics.gold_open(sat)
    assert len(q(fri, summary([made()]), log)) == 1
    for k in range(8):                                      # Saturday's runs: the same candles, the same state
        assert q(sat + k * 15 * MIN, summary([made()]), log) == []
    assert q(sat, summary([]), log) == []                   # nothing at all happened
    assert len(rows(log)) == 1


def test_nothing_happened_writes_nothing_at_all(log):
    assert q(DAY, summary([]), log) == []
    assert not os.path.exists(log)


def test_a_stage_change_seen_after_fridays_close_is_queued(log):
    """§2.9 item 6: news is sent at the first run that sees it, even with gold closed."""
    after_close = pt(2026, 12, 18, 14, 30)                  # Fri 2:30 PM PT: gold closed at 2:00 PM PT
    won = made("filled", exit_how="target", exit_px=3726.2, exit_t=after_close - 40 * MIN,
               decided_t=after_close - 40 * MIN, r=1.83)
    q(DAY, summary([made()]), log)
    (r,) = q(after_close, summary([won]), log)
    assert r["stage"] == "FILLED + WON" and r["status"] == W.QUEUED


def test_fill_and_stop_in_one_run_is_one_message_naming_both_in_order(log):
    q(DAY - 3 * H, summary([made()]), log)
    got = q(DAY, summary([stopped()]), log)
    assert len(got) == 1
    (r,) = got
    assert r["stage"] == "FILLED + STOPPED" and r["key"] == "2026-12-17T14:00Z long FILLED + STOPPED"
    text = r["text"]
    assert text.split("\n")[0] == "GOLD FILLED, then STOPPED — buy side (trend up)"
    assert text.index("Filled: buy at $3,661.80") < text.index("Stopped at $3,648.00")
    assert "a loss of 1.03 times the risk" in text
    assert q(DAY + 15 * MIN, summary([stopped()]), log) == []


def test_each_stage_is_sent_once_however_the_runs_fall(log):
    """SETUP FORMING, then NEARING, back to SETUP FORMING, NEARING again, then FILLED: four distinct stages, each
    once (NEARING at most once per setup)."""
    seen = []
    for k, close in enumerate([3690.0, 3665.0, 3690.0, 3664.0]):
        seen += [r["stage"] for r in q(DAY + k * 15 * MIN, summary([made()]), log, close=close)]
    seen += [r["stage"] for r in q(DAY + H, summary([made("filled", exit_how="open")]), log, close=3670.0)]
    assert seen == ["SETUP FORMING", "NEARING", "FILLED"]


@pytest.mark.parametrize("season,night,morning", [
    ("winter", pt(2026, 12, 17, 22, 15), pt(2026, 12, 18, 4, 0)),
    ("summer", pt(2026, 7, 16, 22, 15), pt(2026, 7, 17, 4, 0)),
])
def test_quiet_hours_hold_then_one_combined_message_at_4_am_pt(log, season, night, morning):
    order_t = night - 10 * MIN
    forming = made(order_t=order_t, key=f"{order_t.astimezone(UTC):%Y-%m-%dT%H:%MZ} long")
    filled = dict(forming, outcome="filled", exit_how="open", fill_t=night + H, fill_px=forming["entry"])
    since = order_t - 24 * H
    (h1,) = q(night, summary([forming]), log, since=since)
    assert h1["status"] == W.HELD and h1["due_t"] == W.ts(morning)
    (h2,) = q(night + 2 * H, summary([filled]), log, since=since)
    assert h2["status"] == W.HELD and h2["stage"] == "FILLED"
    assert q(morning - MIN, summary([filled]), log, since=since) == []          # 3:59 AM PT: still quiet
    (c,) = q(morning, summary([filled]), log, since=since)                      # 4:00 AM PT: one message
    assert c["status"] == W.QUEUED and c["stage"] == W.OVERNIGHT and c["key"] == f"OVERNIGHT {W.ts(morning)}"
    text = c["text"]
    assert text.split("\n")[0] == "GOLD OVERNIGHT — 2 messages held during quiet hours (9:00 PM to 4:00 AM PT)"
    assert text.split("\n")[1] == "Each is as it was when held; the page has the levels now."
    assert text.index("1) GOLD SETUP FORMING") < text.index("2) GOLD FILLED")
    assert text.count(W.NOT_PROVEN) == 1 and text.endswith(W.NOT_PROVEN)
    assert "10:15 PM PT" in text and "12:15 AM PT" in text                     # each with its time
    assert q(morning + 15 * MIN, summary([filled]), log, since=since) == []    # carried once, never again
    assert [r["status"] for r in rows(log)] == [W.HELD, W.HELD, W.QUEUED]


@pytest.mark.parametrize("now,quiet", [
    (pt(2026, 12, 17, 20, 59), False), (pt(2026, 12, 17, 21, 0), True), (pt(2026, 12, 18, 3, 59), True),
    (pt(2026, 12, 18, 4, 0), False), (pt(2026, 7, 16, 21, 0), True), (pt(2026, 7, 17, 4, 0), False),
])
def test_quiet_hours_edges(now, quiet):
    assert W.quiet_hours(now) is quiet
    assert W.quiet_hours(now.astimezone(UTC)) is quiet


def test_a_quiet_hours_release_waits_for_a_run_outside_quiet_hours(log):
    """The Mac asleep from 3 AM to 10 PM: the held message is carried at the next run outside quiet hours."""
    night = pt(2026, 12, 17, 22, 15)
    since = night - 24 * H
    rec = made(order_t=night - 10 * MIN, key="2026-12-18T06:05Z long")
    q(night, summary([rec]), log, since=since)
    assert q(pt(2026, 12, 18, 22, 0), summary([rec]), log, since=since) == []   # woke in the next quiet hours
    (c,) = q(pt(2026, 12, 19, 4, 5), summary([rec]), log, since=since)
    assert c["stage"] == W.OVERNIGHT


def test_muted_is_logged_and_never_sent_even_after_unmute(log, tmp_path):
    (m,) = q(DAY, summary([made()]), log, muted=True)
    assert m["status"] == W.MUTED
    assert W.outbox([m], str(tmp_path / "outbox.txt")) == 0
    assert q(DAY + 15 * MIN, summary([made()]), log, muted=False) == []        # unmuted: no backlog released
    (r,) = q(DAY + H, summary([made("filled", exit_how="open")]), log)          # only the new stage
    assert r["stage"] == "FILLED" and r["status"] == W.QUEUED


def test_mute_at_the_release_mutes_the_combined_message_for_good(log):
    night, morning = pt(2026, 12, 17, 22, 15), pt(2026, 12, 18, 4, 0)
    rec = made(order_t=night - 10 * MIN, key="2026-12-18T06:05Z long")
    since = night - 24 * H
    q(night, summary([rec]), log, since=since)
    (c,) = q(morning, summary([rec]), log, muted=True, since=since)
    assert c["stage"] == W.OVERNIGHT and c["status"] == W.MUTED
    assert q(morning + 15 * MIN, summary([rec]), log, since=since) == []


def test_muted_in_quiet_hours_is_muted_not_held(log):
    night = pt(2026, 12, 17, 22, 15)
    rec = made(order_t=night - 10 * MIN, key="2026-12-18T06:05Z long")
    (m,) = q(night, summary([rec]), log, muted=True, since=night - H)
    assert m["status"] == W.MUTED
    assert q(pt(2026, 12, 18, 4, 0), summary([rec]), log, since=night - H) == []


def test_practice_messages_start_with_practice(log):
    (r,) = q(DAY, summary([made()], source=W.PRACTICE), log)
    assert r["text"].startswith("PRACTICE — GOLD SETUP FORMING — buy side (trend up)")
    night = pt(2026, 12, 17, 22, 15)
    rec = made(order_t=night - 10 * MIN, key="2026-12-18T06:05Z long")
    q(night, summary([rec], source=W.PRACTICE), log, since=night - H)
    (c,) = q(pt(2026, 12, 18, 4, 0), summary([rec], source=W.PRACTICE), log, since=night - H)
    assert c["text"].startswith("PRACTICE — GOLD OVERNIGHT")


def test_a_record_run_that_did_not_complete_queues_nothing(log):
    for s in (summary([made()], ok=False, reason="The frozen rule's file has changed, so nothing was written."),
              summary([made()], ok=False, errors=["the record could not be written: disk full"])):
        assert q(DAY, s, log) == []
    assert not os.path.exists(log)


def test_a_message_log_that_cannot_be_written_queues_nothing_and_says_so(tmp_path):
    bad = tmp_path / "watcher_messages.csv"
    os.mkdir(bad)                                            # a folder where the log should be
    s = summary([made()])
    assert q(DAY, s, bad) == []
    assert s["errors"] and "messages could not be written" in s["errors"][0]
    page = W.render_page(DAY, s, bars=flat_bars(), calendar=([], ""))
    assert "PROBLEMS THIS RUN" in page and "messages could not be written" in page
    assert not BANNED_RAW.search(page)


def test_a_write_that_fails_part_way_sends_nothing(log, tmp_path, monkeypatch):
    """Two messages in one run; the second append fails. Nothing goes to the outbox: the first row stays QUEUED and
    unreported (counted on the page), never sent twice."""
    real, calls = ledger_io.append_row, []

    def flaky(path, fields, row):
        calls.append(row["key"])
        if len(calls) == 2:
            raise OSError("disk full")
        return real(path, fields, row)
    monkeypatch.setattr(ledger_io, "append_row", flaky)
    s = summary([made(), dict(made(), key="2026-12-17T18:00Z short", side="short")])
    got = q(DAY, s, log)
    assert got == [] and len(calls) == 2 and "disk full" in s["errors"][0]
    box = tmp_path / "outbox.txt"
    assert W.outbox(got, str(box)) == 0 and box.read_text() == ""
    monkeypatch.setattr(ledger_io, "append_row", real)
    assert W.message_counts(rows(log), DAY + 15 * MIN)["unconfirmed"] == 1


def test_a_message_log_whose_header_drifted_is_refused(log):
    with open(log, "w", newline="") as f:
        csv.writer(f).writerow(W.MESSAGE_FIELDS[:-1])
    s = summary([made()])
    assert q(DAY, s, log) == [] and s["errors"]


def test_history_before_the_watcher_began_is_never_sent(log):
    won = made("filled", exit_how="target", exit_px=3726.2, exit_t=ORDER_T + 3 * H, decided_t=ORDER_T + 3 * H, r=1.8)
    assert q(DAY, summary([won]), log, since=DAY - 5 * MIN) == []
    got = q(DAY, summary([made()]), log, close=3665.0, since=DAY - 5 * MIN)   # an open setup from before: news now
    assert [r["stage"] for r in got] == ["NEARING"]


def test_a_stage_seen_late_says_so(log):
    (r,) = q(DAY + 5 * H, summary([made()]), log)
    assert "Seen late: this began Thu 17 Dec 6:00 AM PT; the watcher saw it Thu 17 Dec 2:20 PM PT" in r["text"]
    (r2,) = q(ORDER_T + 5 * MIN, summary([made(key="other long")]), log)
    assert "Seen late" not in r2["text"]


STAGE_CASES = [
    ("open", {}, 3690.0), ("open", {}, 3665.0), ("filled", {"exit_how": "open"}, 3670.0),
    ("below 1:3", {"decided_t": ORDER_T + H}, 3670.0), ("opened through stop", {"decided_t": ORDER_T + H}, 3640.0),
    ("filled", {"exit_how": "target", "exit_px": 3726.2, "exit_t": ORDER_T + 2 * H, "decided_t": ORDER_T + 2 * H, "r": 1.83}, 3730.0),
    ("filled", {"exit_how": "stop", "exit_detail": "stop_gap", "exit_px": 3640.0, "exit_t": ORDER_T + 2 * H,
                "decided_t": ORDER_T + 2 * H, "r": -1.5}, 3640.0),
    ("filled", {"exit_how": "time", "exit_px": 3680.0, "exit_t": ORDER_T + 2 * H, "decided_t": ORDER_T + 2 * H, "r": 1.2}, 3680.0),
    ("left without a pullback", {"decided_t": ORDER_T + H}, 3730.0),
    ("no pullback in time", {"decided_t": ORDER_T + H}, 3700.0),
    ("side changed", {"decided_t": ORDER_T + H}, 3700.0), ("cancelled", {"decided_t": ORDER_T + H}, 3700.0),
]


@pytest.mark.parametrize("outcome,kw,close", STAGE_CASES)
@pytest.mark.parametrize("side", ["long", "short"])
@pytest.mark.parametrize("source", [W.RECORD, W.PRACTICE])
def test_every_message_ends_not_proven_and_is_plain(tmp_path, outcome, kw, close, side, source):
    kw = {k: (mirror(v, side) if k == "exit_px" else v) for k, v in kw.items()}
    rec = made(outcome, side=side, **kw)
    (r,) = q(DAY, summary([rec], source=source), tmp_path / "m.csv", close=mirror(close, side))
    assert r["text"].endswith("\nNot proven: a forward record, not a recommendation.")
    assert r["text"].startswith("PRACTICE — GOLD " if source == W.PRACTICE else "GOLD ")
    assert W.stage(rec, mirror(close, side)) in r["text"].split("\n")[0]
    assert " PT" in r["text"] and "$" in r["text"]
    plain(r["text"])
    night = pt(2026, 12, 18, 1, 0)                           # the same message held, then combined
    (h,) = q(night, summary([dict(rec, key="held " + side)], source=source), tmp_path / "n.csv", close=mirror(close, side))
    (c,) = q(pt(2026, 12, 18, 4, 0), summary([], source=source), tmp_path / "n.csv")
    assert c["text"].endswith("\n" + W.NOT_PROVEN)
    plain(c["text"])


# ── the outbox and the wrapper's report ──────────────────────────────────────

def test_the_outbox_holds_only_queued_messages_each_headed_by_its_key(log, tmp_path):
    box = tmp_path / "logs" / "watcher" / "outbox.txt"
    got = q(DAY, summary([made(), dict(made(), key="2026-12-17T18:00Z short", side="short")]), log)
    held = {"key": "k HELD", "stage": "FILLED", "status": W.HELD, "text": "x"}
    assert W.outbox(got + [held], str(box)) == 2
    text = box.read_text()
    heads = [ln for ln in text.split("\n") if ln.startswith("=== ")]
    assert heads == [f"=== {r['key']}" for r in got]
    assert text.split("=== ")[1].split("\n", 1)[1].rstrip("\n") == got[0]["text"]
    W.outbox([], str(box))
    assert box.read_text() == ""                             # replaced every run: never sent twice from it


def test_a_message_line_that_would_split_a_block_is_refused(tmp_path):
    with pytest.raises(ValueError):
        W.outbox([{"key": "k", "status": W.QUEUED, "text": "a\n=== b"}], str(tmp_path / "o.txt"))


def test_mark_sent_appends_a_status_row_never_an_edit(log):
    (r,) = q(DAY, summary([made()]), log)
    before = rows(log)
    W.mark_sent(r["key"], W.SENT, str(log), now=DAY + MIN)
    after_ = rows(log)
    assert after_[:1] == before and len(after_) == 2
    assert (after_[1]["key"], after_[1]["status"], after_[1]["text"]) == (r["key"], W.SENT, "")
    with pytest.raises(ValueError):
        W.mark_sent(r["key"], W.FELL_BACK, str(log))         # already reported
    assert q(DAY + 15 * MIN, summary([made()]), log) == []


@pytest.mark.parametrize("status", [W.QUEUED, W.MUTED, "sent", ""])
def test_mark_sent_takes_only_sent_or_fell_back(log, status):
    (r,) = q(DAY, summary([made()]), log)
    with pytest.raises(ValueError):
        W.mark_sent(r["key"], status, str(log))


def test_mark_sent_refuses_a_key_that_is_not_a_queued_message(log):
    q(DAY, summary([made()]), log, muted=True)
    with pytest.raises(ValueError):
        W.mark_sent("2026-12-17T14:00Z long SETUP FORMING", W.SENT, str(log))   # muted: never sent
    with pytest.raises(ValueError):
        W.mark_sent("no such key", W.SENT, str(log))


def test_message_counts_for_the_page(log):
    (a,) = q(DAY, summary([made()]), log)
    W.mark_sent(a["key"], W.FELL_BACK, str(log), now=DAY + MIN)
    (b,) = q(DAY + H, summary([made("filled", exit_how="open")]), log)            # never reported
    (c,) = q(DAY + 2 * H, summary([stopped()]), log, muted=True)
    night = pt(2026, 12, 17, 22, 0)
    d = q(night, summary([dict(made(), key="2026-12-18T05:00Z long", order_t=night - 5 * MIN)]), log)
    later = night + 15 * MIN
    got = W.message_counts(rows(log), later, queued_now=[])
    assert got == {"queued": 0, "held": 1, "muted": 1, "sent": 0, "fell_back": 1, "unconfirmed": 1}
    assert W.message_counts(rows(log), DAY + H, queued_now=[b])["queued"] == 1


def test_is_muted_reads_notify_shs_switch(tmp_path):
    assert not W.is_muted(str(tmp_path))
    (tmp_path / "ALERTS_MUTED").write_text("")
    assert W.is_muted(str(tmp_path))


# ── the whole run: the record, then the messages, the page, the outbox ───────

def play(tmp_path, bars, runs, muted=False):
    """The job every 15 minutes: run_record on the candles finished by then, then the queue. Returns every row."""
    sess = [session_day(t) for t in bars["D"]["t"]]
    out = []
    for now in runs:
        win = window_at(bars, sess, now)
        s = W.run_record(now, fetch=lambda: win, project_dir=str(tmp_path))
        assert s["ok"], (s["reason"], s["errors"])
        out += W.queue_messages(now, s, str(tmp_path / W.MESSAGES_FILE), muted, last_close=W.last_close(win))
    return out


def test_played_forward_every_stage_reaches_the_owner_once(tmp_path):
    """The January buy (order Thu 28 Jan 2027 10:00 PM PT, quiet hours), price near the order line by morning, a fill,
    then a stop; the job run after every 15-minute close, from before the break."""
    def tail(x):
        near_row = (x["Z"] + 0.3 * x["atr"], x["Z"] + 0.35 * x["atr"], x["Z"] + 0.1 * x["atr"], x["Z"] + 0.2 * x["atr"])
        return above(x, 40) + [near_row, touch(x)] + drift(x, 2) + [to_stop(x)]
    bars, tt = jan_bars(tail)
    write_book(str(tmp_path), line(JAN))
    q15 = bars["M15"]["t"]
    start = q15.index(tt[0]) - 8                             # two hours before the order time
    got = play(tmp_path, bars, [t + Q + MIN for t in q15[start:]])
    queued = [(r["stage"], r["status"]) for r in got]
    assert queued == [("SETUP FORMING", W.HELD), (W.OVERNIGHT, W.QUEUED), ("NEARING", W.QUEUED),
                      ("FILLED", W.QUEUED), ("STOPPED", W.QUEUED)], queued
    assert all(r["text"].endswith(W.NOT_PROVEN) for r in got)
    overnight = got[1]
    assert overnight["written_at"] == W.ts(datetime(2027, 1, 29, 12, 1, tzinfo=UTC))   # the 4:00 AM PT slot's run


def test_played_forward_the_first_run_sends_no_history_and_a_fill_and_stop_between_runs_is_one_message(tmp_path):
    bars, tt = jan_bars(lambda x: above(x, 2) + [touch(x), to_stop(x)] + drift(x, 2))
    write_book(str(tmp_path), line(JAN))
    first = play(tmp_path, bars, [tt[1] + Q + MIN])          # after the order, before the touch: the watcher's first run
    assert first == []                                       # the setup began before the watcher did: history
    (r,) = play(tmp_path, bars, [tt[-1] + Q + MIN])          # the Mac slept through the fill and the stop
    assert r["stage"] == "FILLED + STOPPED" and "Seen late" in r["text"]


def test_a_failed_ledger_write_sends_nothing_and_the_page_says_so(tmp_path):
    bars, tt = jan_bars(lambda x: above(x, 2) + [touch(x)])
    write_book(str(tmp_path), line(JAN))
    os.mkdir(tmp_path / "pullback_trades.csv")               # the trade ledger cannot be written
    now = after(tt)
    s = W.run_record(now, fetch=lambda: bars, project_dir=str(tmp_path))
    assert not s["ok"]
    assert W.queue_messages(now, s, str(tmp_path / W.MESSAGES_FILE), False, since=now - 1000 * H) == []
    page = W.render_page(now, s, bars=bars, calendar=([], ""))
    assert "THIS RUN DID NOT COMPLETE" in page and "could not be written" in page
    assert not BANNED_RAW.search(page)


def test_practice_runs_queue_practice_messages(tmp_path):
    bars, tt = nov_bars(lambda x: above(x, 2) + [touch(x)])
    now = after(tt)
    s = W.run_record(now, fetch=lambda: bars, project_dir=str(tmp_path), practice=practice_inputs)
    assert s["ok"] and s["source"] == W.PRACTICE
    got = W.queue_messages(now, s, str(tmp_path / W.MESSAGES_FILE), False, since=now - 1000 * H)
    assert got and all(r["text"].startswith("PRACTICE — ") for r in got)


def test_the_recipient_never_appears_in_a_message_the_log_the_outbox_or_the_page(tmp_path, monkeypatch, capsys):
    secret = "+15550001111"
    monkeypatch.setenv("IMESSAGE_TO", secret)
    (tmp_path / ".env").write_text(f"IMESSAGE_TO={secret}\n")
    bars, tt = jan_bars(lambda x: above(x, 2) + [touch(x), to_stop(x)])
    write_book(str(tmp_path), line(JAN))
    now = after(tt)
    s = W.run_record(now, fetch=lambda: bars, project_dir=str(tmp_path))
    got = W.queue_messages(now, s, str(tmp_path / W.MESSAGES_FILE), False, since=now - 1000 * H)
    W.outbox(got, str(tmp_path / W.OUTBOX))
    log_rows = W.read_messages(str(tmp_path / W.MESSAGES_FILE))
    W.write_page(W.render_page(now, s, bars=bars, calendar=([], ""), messages=W.message_counts(log_rows, now, got)),
                 str(tmp_path / W.PAGE))
    assert got
    for path in (W.MESSAGES_FILE, W.OUTBOX, W.PAGE):
        text = (tmp_path / path).read_text()
        assert "15550001111" not in text and "IMESSAGE" not in text, path
    out = capsys.readouterr()
    assert "15550001111" not in out.out + out.err


# ── one ending per order (final review M5, 18 Dec 2026) ──────────────────────────────────────────────────────────
# A trade's end is written once and never changed; if a revised candle later gives the replay another ending, the
# record keeps the first, so the owner must not get a second message that contradicts it.

def test_an_order_that_was_messaged_an_ending_gets_no_second_ending(log):
    (first,) = q(DAY, summary([stopped()]), log)
    assert W.STOPPED in first["stage"].split(W.JOIN)
    t = ORDER_T + 3 * H
    won = made("filled", exit_how="target", exit_px=3726.2, exit_t=t, decided_t=t, r=4.4)
    assert W.stage(won) == W.WON
    assert q(DAY + 15 * MIN, summary([won]), log) == []
    assert len(rows(log)) == 1
