"""
trend_record.py — the monthly trend record: one line a month, written before the month is known.

docs/specs/trend_record_spec.md. The rule is the one tested as GST-1 (R63): at the end of a month, long
if gold beat Treasury bills over the past 12 months, short if it did not, sized to equal risk. This
file writes down the rule's side each month and, a month later, what happened. It is a record, not a
signal: it sends nothing and nothing else reads it.

FROZEN from the first line on: the rule, the size and the costs below are never edited. A changed rule
is a new id with a new, empty record (AGENTS.md).

A line written after its own entry price exists is LATE and never counts. A failed source is tried
again every 5 minutes until that price exists; after that the month gets a NO DATA line, never a side.
scripts/run_trend_record.py is the command line; scripts/scheduled_trend_record.sh starts it.
"""
import csv
import math
import os
import statistics
from datetime import date, datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import ledger_io
import market_basics
from display_time import to_display

ID = "GOLD_TREND12_v1"
FIRST = (2027, 1)                                  # the first month that counts
RECORD, RESULTS = "trend_record.csv", "trend_results.csv"                # relative: they land in the cwd
PAGE = os.path.join("logs", "trend", "latest.txt")
RECORD_FIELDS = ["id", "month", "written_at", "last_close_date", "last_close", "year_ago_date", "year_ago_close",
                 "bill_12m", "bill_month", "side", "size", "yearly_vol", "status", "note"]
RESULT_FIELDS = ["id", "month", "written_at", "entry_date", "entry", "exit_date", "exit",
                 "rule", "rule_no_interest", "always_long"]
OK, LATE, NO_DATA = "OK", "LATE", "NO DATA"
LONG, SHORT = "long", "short"
RAN, NOT_STARTED, ALREADY, WAITING = 0, 3, 4, 5    # run_once's return codes

LOOK_BACK, VOL_DAYS, RISK, CAP = 12, 60, 0.10, 1.5          # GST-1 §2
MARKUP, TRADE_COST = 0.01, 0.0005                           # GST-1 §3: a year, on the position; of the amount traded
BARS = 300                                                  # daily candles: a year and two months
BILL_KIND, BILL_COLUMN = "daily_treasury_bill_rates", "4 WEEKS COUPON EQUIVALENT"
MAX_AGE, MAX_RATE = 7, 20.0                                 # a bill rate: days old when the month starts; percent
MAX_MOVE = 0.20                                             # a daily move past this is a bad price, not a market
PT = ZoneInfo("America/Los_Angeles")
DUE, CLOSE, LABOR_DAY_CLOSE, RESULT_DUE = (4, 0), (14, 0), (9, 0), (14, 5)           # PT
ACCOUNT = 10_000                                            # the page's example account


class NotReady(Exception):
    """A source failed, or has not published what the rule needs yet. The message is for a person; what
    follows " [" in it is the technical reason, kept in the file and the log and left off the page."""


# ── months and the days gold trades ──────────────────────────────────────────

def step(month, k):
    n = month[0] * 12 + month[1] - 1 + k
    return n // 12, n % 12 + 1


def say_day(day):
    return f"{day:%a} {day.day} {day:%b %Y}"


def key(month):
    return f"{month[0]}-{month[1]:02d}"


def say(month):
    return f"{date(*month, 1):%B %Y}"


def _easter(year):
    """Easter Sunday (the standard Gregorian calculation)."""
    a, b, c = year % 19, year // 100, year % 100
    h = (19 * a + b - b // 4 - (b - (b + 8) // 25 + 1) // 3 + 15) % 30
    k = (32 + 2 * (b % 4) + 2 * (c // 4) - h - c % 4) % 7
    m = h + k - 7 * ((a + 11 * h + 22 * k) // 451) + 114
    return date(year, m // 31, m % 31 + 1)


def gold_trades(day):
    """Should gold have a daily close on this day? The shared calendar, less two days it calls open that
    had no gold close in 2022-2026: Good Friday, and the Monday after a New Year's Day on a Sunday."""
    if (day.month, day.day, day.weekday()) == (1, 2, 0):
        return False
    return market_basics.is_trading_day(day) and day != _easter(day.year) - timedelta(days=2)


def first_day(month):
    day = date(*month, 1)
    while not gold_trades(day):
        day += timedelta(days=1)
    return day


def last_day(month):
    day = date(*step(month, 1), 1) - timedelta(days=1)
    while not gold_trades(day):
        day -= timedelta(days=1)
    return day


def _on_first_day(month, clock):
    day = first_day(month)
    return datetime(day.year, day.month, day.day, *clock, tzinfo=PT)


def due_at(month):
    return _on_first_day(month, DUE)


def entry_close(month):
    """When the price the month is entered at exists: 2:00 PM PT on its first day of trading. Gold stops
    early on Labor Day, as early as the 9 AM hour PT (seen 2021-2026), so there it is 9:00 AM."""
    labor_day = month[1] == 9 and first_day(month).weekday() == 0
    return _on_first_day(month, LABOR_DAY_CLOSE if labor_day else CLOSE)


def result_due(month):
    return _on_first_day(step(month, 1), RESULT_DUE)


# ── the two sources ──────────────────────────────────────────────────────────
# Imported inside, so the Sunday heartbeat can use this file without pandas or requests.

def gold_closes():
    """[(day it closed, close)], oldest first: the last 300 completed daily candles."""
    import oanda_feed
    df = oanda_feed.get_daily_bars("XAU_USD", count=BARS)
    if df is None:
        raise NotReady(f"gold's prices could not be read [{oanda_feed.last_error() or 'no reason given'}]")
    return sorted(((t.to_pydatetime() + timedelta(hours=24)).astimezone(PT).date(), float(c)) for t, c in df["Close"].items())


def bill_rates(month):
    """[(day, 4-week Treasury bill rate in percent, or None)], newest first, for the year before `month`."""
    from desks import sources
    ends = [date(*m, 1) - timedelta(days=1) for m in (step(month, -LOOK_BACK), month)]
    try:
        tables = [sources.treasury_rates(BILL_KIND, BILL_COLUMN, y) for y in range(ends[0].year, ends[1].year + 1)]
    except sources.SourceError as e:
        raise NotReady(f"the Treasury bill rates could not be read [{e}]") from e
    return sorted((r for t in tables for r in t), key=lambda r: r[0], reverse=True)


# ── the rule (GST-1 §2) ──────────────────────────────────────────────────────

def bill_return(rates, month):
    """What Treasury bills pay over `month`, from the last rate published before it starts."""
    start, end = date(*month, 1), date(*step(month, 1), 1)
    day, rate = next(((d, r) for d, r in rates if d < start and r is not None), (None, None))
    if day is None or (start - day).days > MAX_AGE:
        raise NotReady(f"no Treasury bill rate from the week before {say(month)}")
    if not 0 <= rate <= MAX_RATE:
        raise NotReady(f"the Treasury bill rate for {say_day(day)} ({rate}%) cannot be right")
    return rate / 100 * (end - start).days / 365


def _sound(closes, i):
    """The price at `i`, refused when it is not a price or is too far from the day before's."""
    (day, price), before = closes[i], closes[max(i - 1, 0)][1]
    if not (price > 0 and before > 0 and abs(price / before - 1) <= MAX_MOVE):
        raise NotReady(f"gold's price around {say_day(day)} ({price:,.2f}) cannot be right")
    return price


def decide(closes, rates, month):
    """The rule's line for `month`. Reads nothing dated after the month before it."""
    past = [(d, p) for d, p in closes if d < date(*month, 1)]
    ends = []                                       # where the old month's last close and the one a year before are
    for m in (step(month, -1), step(month, -1 - LOOK_BACK)):
        i = max((k for k, (d, _) in enumerate(past) if (d.year, d.month) == m), default=None)
        if i is None or past[i][0] < last_day(m):
            raise NotReady(f"gold's close for {say_day(last_day(m))} is not in the prices yet")
        ends.append(i)
    last, ago = (past[i][0] for i in ends)
    last_price, ago_price = (_sound(past, i) for i in ends)
    bills = math.prod(1 + bill_return(rates, step(month, -k)) for k in range(1, LOOK_BACK + 1)) - 1
    beat = last_price / ago_price - 1 - bills
    if beat == 0:
        raise NotReady("gold and Treasury bills tied exactly, so the rule has no side")
    p = [_sound(past, i) for i in range(len(past) - VOL_DAYS - 1, len(past))]
    vol = statistics.stdev(math.log(b / a) for a, b in zip(p, p[1:])) * 252 ** 0.5
    return {"last_close_date": last.isoformat(), "last_close": f"{last_price:.3f}",
            "year_ago_date": ago.isoformat(), "year_ago_close": f"{ago_price:.3f}",
            "bill_12m": f"{bills:.6f}", "bill_month": f"{bill_return(rates, month):.6f}",
            "side": LONG if beat > 0 else SHORT, "size": f"{min(CAP, RISK / vol):.4f}", "yearly_vol": f"{vol:.4f}"}


def result(closes, book, month):
    """What `month` came to, as a share of the account, above Treasury bills and after costs (GST-1 §3).
    Beside a month that does not count, the rule is taken to have held nothing. Only the first day's own
    close will do: the day after's is another trade, and an earlier one existed before the line did."""
    after, at = step(month, 1), {d: i for i, (d, _) in enumerate(closes)}
    ends = [first_day(month), first_day(after)]
    for day in ends:
        if day not in at:
            raise NotReady(f"gold's close for {say_day(day)}, needed for {say(month)}'s result, is not in the prices yet")
    entry, leave = (_sound(closes, at[day]) for day in ends)
    counts = [m in book and book[m]["status"] == OK for m in (step(month, -1), month, after)]
    row, bill = book[month], float(book[month]["bill_month"])

    def held(m, always_long):
        return float(book[m]["size"]) * (1 if always_long or book[m]["side"] == LONG else -1)

    def paid(always_long):
        pos, before = held(month, always_long), held(step(month, -1), always_long) if counts[0] else 0.0
        traded = abs(pos - before) + (0.0 if counts[2] else abs(pos))
        return pos * (leave / entry - 1 - bill) - abs(pos) * MARKUP / 12 - TRADE_COST * traded

    rule = paid(False)
    interest = float(row["size"]) * bill if row["side"] == SHORT else 0.0
    return {"entry_date": ends[0].isoformat(), "entry": f"{entry:.3f}", "exit_date": ends[1].isoformat(), "exit": f"{leave:.3f}",
            "rule": f"{rule:.6f}", "rule_no_interest": f"{rule - interest:.6f}", "always_long": f"{paid(True):.6f}"}


# ── the two files ────────────────────────────────────────────────────────────

def read(path):
    """{month: row}."""
    if not os.path.exists(path):
        return {}
    with open(path, newline="", encoding="utf-8") as f:
        return {tuple(int(v) for v in r["month"].split("-")): r for r in csv.DictReader(f)}


def read_results(path):
    """As read(); a row whose figures cannot be read is an error, never a quiet gap in the totals."""
    done = read(path)
    for r in done.values():
        [float(r[c]) for c in RESULT_FIELDS[-3:]]
    return done


def _cut_short(path):
    """Does the file lack its last line's end? A row added to it would be glued to that line."""
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        return False
    with open(path, "rb") as f:
        return not f.read().endswith(b"\n")


def _append(path, fields, month, row, when):
    """Adds the month's row unless it already has one. Never changes a row."""
    with ledger_io.locked(path):
        if _cut_short(path):
            with open(path, newline="", encoding="utf-8") as f:
                kept = list(csv.DictReader(f))
            ledger_io.atomic_write_rows(path, fields, kept)
        if month not in read(path):
            stamp = when.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            ledger_io.append_row(path, fields, {**dict.fromkeys(fields, ""), **row, "id": ID, "month": key(month), "written_at": stamp})


def _this_month(now):
    day = now.astimezone(PT)
    return day.year, day.month


def line_owed(now, first=FIRST, record=RECORD):
    """Looks at the record alone, so a damaged results file can never cost a month its line."""
    month = _this_month(now)
    return month >= first and now >= due_at(month) and month not in read(record)


def results_owed(now, record=RECORD, results=RESULTS):
    """The finished months that count and have no result yet."""
    done = read_results(results)
    return [m for m, r in sorted(read(record).items()) if r["status"] == OK and m not in done and now >= result_due(m)]


def _start_text(first):
    return f"The trend record has not started. Its first line is due {to_display(due_at(first))}."


def is_due(now, first=FIRST, record=RECORD, results=RESULTS):
    line, waiting = line_owed(now, first, record), results_owed(now, record, results)
    if line or waiting:
        return True, "due: " + ", ".join((["this month's line"] if line else []) + [f"{say(m)}'s result" for m in waiting])
    return False, _start_text(first) if now < due_at(first) else "nothing is due"


def run_once(clock, first=FIRST, record=RECORD, results=RESULTS, page=PAGE, out=print):
    """Writes what is owed, then the page. `clock` gives the time; it is read again just before a line is
    written, so a slow fetch cannot pass a late line off as on time."""
    now = clock()
    if now < due_at(first):
        out(_start_text(first))
        return NOT_STARTED
    month, trouble = _this_month(now), []

    def closes():
        try:
            return gold_closes()
        except NotReady as e:
            trouble.append(str(e))
            return []

    line, px = line_owed(now, first, record), []
    if line:
        px = closes()
        try:
            if trouble:
                raise NotReady(trouble.pop())
            row, when = decide(px, bill_rates(month), month), clock()
            row["status"] = OK if when < entry_close(month) else LATE
        except NotReady as e:
            row, when = {"status": NO_DATA, "note": str(e)}, clock()
            trouble.append(str(e))
        if row["status"] != NO_DATA or when >= entry_close(month):
            _append(record, RECORD_FIELDS, month, row, when)
    waiting = results_owed(now, record, results)
    if waiting and not line:
        px = closes()
    for m in waiting if px else []:
        try:
            _append(results, RESULT_FIELDS, m, result(px, read(record), m), clock())
        except NotReady as e:
            trouble.append(str(e))
    text = render(now, first, read(record), read_results(results), trouble)
    try:
        os.makedirs(os.path.dirname(page), exist_ok=True)
        with open(page, "w", encoding="utf-8") as f:
            f.write(text)
    except OSError as e:                            # the lines are the evidence; the page is a copy
        out(f"page not written: {e}")
    out(text)
    if line_owed(now, first, record) or results_owed(now, record, results):
        out("Still to do: " + "; ".join(trouble))
        return WAITING
    return RAN if line or waiting else ALREADY


# ── the page ─────────────────────────────────────────────────────────────────

def _money(share):
    """A result on the example account: up $31."""
    return f"{'up' if share >= 0 else 'down'} ${abs(share) * ACCOUNT:,.0f}"


def _plain(reason):
    """A reason as the page says it: without the technical part."""
    said = reason.split(" [")[0]
    return said[:1].upper() + said[1:]


def _why_not(row):
    """Why a month does not count; empty when it does."""
    return {OK: "", LATE: "written late", NO_DATA: "the figures could not be read"}.get(row["status"], "the line in the file is damaged")


def _side_lines(now, month, row, trouble):
    if row is None and now < due_at(month):
        return [f"This month's side: due {to_display(due_at(month), style='day_date')}."]
    if row is None:
        return [f"This month's side: not written yet. {' '.join(_plain(t) + '.' for t in trouble)}",
                f"  It tries again every 5 minutes until {to_display(entry_close(month), style='time')}. After that the month does not count."]
    if row["status"] not in (OK, LATE):
        return [f"This month's side: none. {_plain(row['note'] or _why_not(row))}.", "  This month does not count."]
    last, ago, size = float(row["last_close"]), float(row["year_ago_close"]), float(row["size"])
    better = row["side"] == LONG
    lines = [f"This month's side: {row['side'].upper()}",
             f"  Gold ended {date(*step(month, -1), 1):%B} at ${last:,.0f}. A year earlier it was ${ago:,.0f}, "
             f"so it {'rose' if last >= ago else 'fell'} {abs(last / ago - 1):.1%}.",
             f"  Treasury bills paid about {float(row['bill_12m']):.1%} over the same year. "
             f"Gold did {'better' if better else 'worse'}, so the rule is {row['side']}.",
             f"Size: {size:.2f} of the account. On ${ACCOUNT:,} that is about ${size * ACCOUNT:,.0f} of gold."]
    if row["status"] == LATE:
        lines.append(f"  Written late ({to_display(row['written_at'])}), after the month's first price. This month does not count.")
    return lines


def _last_month(month, first, book, done):
    before = step(month, -1)
    if before < first:
        return f"Last month: not counted. The record starts in {say(first)}."
    if before in done:
        r = done[before]
        return (f"Last month ({say(before)}): the rule was {book[before]['side']}, and gold went from ${float(r['entry']):,.0f} to "
                f"${float(r['exit']):,.0f}.\n  On ${ACCOUNT:,} the rule was {_money(float(r['rule']))}, after costs and beyond what Treasury bills paid.")
    if before in book and book[before]["status"] == OK:
        return f"Last month ({say(before)}): the result comes after {to_display(entry_close(month), style='day_date')}, when the month's last price is known."
    return f"Last month ({say(before)}): not counted."


def progress(n):
    said = f"So far: {n} month{'' if n == 1 else 's'} finished. "
    if n < 20:
        return said + "Too few to mean anything before 20."
    if n < 30:
        return said + "At 20 there is one check for failure, done once. Nothing else is judged yet."
    if n < 60:
        return said + "At 30 there is a look, no decision. The decision is at 60."
    return said + "That is 60 or more: time to decide whether to keep the rule, retire it or carry on."


def _not_counted(month, first, book):
    out, m = [], first
    while m <= month:
        why = _why_not(book[m]) if m in book else "nothing was written"
        if why and (m in book or m < month):
            out.append(f"  {say(m)}: {why}")
        m = step(m, 1)
    return ["", "Not counted:", *out] if out else []


def render(now, first, book, done, trouble):
    month = _this_month(now)
    lines = [f"GOLD'S SLOW TREND: {say(month)}", "",
             *_side_lines(now, month, book.get(month), trouble), "",
             _last_month(month, first, book, done), "", progress(len(done))]
    if done:
        lines.append(f"Added up on ${ACCOUNT:,}, after costs, beyond what Treasury bills paid:")
        lines += [f"  {name}: {_money(sum(float(r[column]) for r in done.values()))}" for name, column in
                  (("The rule", "rule"), ("The rule, if shorts are paid no interest", "rule_no_interest"), ("Always long, same size", "always_long"))]
    lines += [*_not_counted(month, first, book), "", "This is a record of a rule, not a recommendation. It does not say where to enter."]
    return "\n".join(lines) + "\n"


# ── the Sunday heartbeat ─────────────────────────────────────────────────────

def heartbeat_lines(now, first=FIRST, record=RECORD, results=RESULTS, installed=True, stopped=False):
    """SHORTFALL is the word the heartbeat treats as NEEDS ATTENTION. A LATE or NO DATA line cannot be
    put right, so it alarms on the first Sunday after it was written only."""
    if stopped:
        return ["trend record: stopped (launchd job disabled); no lines expected"]
    if now < due_at(first):
        return [f"trend record: {'not started' if installed else 'not installed'}; the first line is due {to_display(due_at(first))}"]
    if not installed:
        return ["trend record: SHORTFALL — not installed, so no line is being written"]
    month = _this_month(now)
    if now < due_at(month):
        month = step(month, -1)
    book, done = read(record), read_results(results)
    if month not in book:
        if now < entry_close(month):
            return [f"trend record: {say(month)} not written yet; it is tried until {to_display(entry_close(month), style='time')}"]
        lines = [f"trend record: SHORTFALL — nothing was written for {say(month)}"]
    elif book[month]["status"] == OK:
        lines = [f"trend record: {say(month)} written, OK; {len(done)} month{'' if len(done) == 1 else 's'} finished"]
    else:
        status, stamp = book[month]["status"], book[month]["written_at"]
        lasting = status not in (LATE, NO_DATA)     # a damaged line: it can be looked at, so it keeps alarming
        fresh = lasting or now - datetime.fromisoformat(stamp.replace("Z", "+00:00")) < timedelta(days=7)
        lines = [f"trend record: {'SHORTFALL — ' if fresh else ''}{say(month)} is {'DAMAGED' if lasting else status} and does not count"]
    late = [m for m in results_owed(now, record, results) if now - result_due(m) > timedelta(days=1)]
    return lines + [f"trend record: SHORTFALL — no result was written for {say(m)}" for m in late]
