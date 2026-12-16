# The Information Desks Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Six desks that each write one row every weekday morning to a new append-only ledger, four of them with a lean from a frozen rule, plus a plain-English page of the day's reports.

**Architecture:** A new top-level package `desks/`. Each desk module has a `fetch(now)` that gets its data and a pure `report(data, now)` that returns the row; fetching lives behind `desks/sources.py`. `desks/runner.py` runs all six, writes the rows through `ledger_io`, and renders the page; `scripts/run_desks.py` is its command line; a fifth launchd job starts it every 5 minutes and it runs once a day.

**Tech Stack:** Python 3.9+ standard library, `requests` (already a dependency), `pandas` only through `oanda_feed`; pytest; `/bin/bash` 3.2 for the wrapper.

**Spec:** `docs/specs/information_desks_design.md` (APPROVED 2026-12-14). The spec is the authority; where this plan and the spec disagree, the spec wins and the difference is recorded as a ruling.

## Global Constraints

- Work only in the worktree `/Users/quis/wt-information-desks/Intelligence Framework`, branch `feat/information-desks`. Never touch `/Users/quis/Intelligence Framework` (the live checkout).
- The git root is `/Users/quis`. `git add` each file by name; never `git add -A` or `git add .`. After staging, `git diff --cached --name-only` must list only paths under `Intelligence Framework/`.
- Every commit message ends with `Co-Authored-By: Claude Fable 5.2 <noreply@anthropic.com>`.
- Full suite before every commit: `PYTHONDONTWRITEBYTECODE=1 "/Users/quis/Intelligence Framework/venv/bin/python" -m pytest -q -p no:cacheprovider` (about 2 minutes; do not edit project files while it runs). Baseline on this branch: 1,043 passed, 2 skipped.
- No protected module is edited: `gold_briefing.py`, `gold_levels.py`, `market_basics.py`, `oanda_feed.py`, `calendar_fetch.py`, `news_gate.py`, `display_time.py`, `ledger_io.py`, `release_actuals.py`. `conftest.py` is not edited.
- `desks/` imports only the standard library, `requests`, `oanda_feed`, `market_basics`, `ledger_io` and `display_time`. Never anything under `studies/`. `scripts/run_desks.py` may also import `run_count`.
- The ledger is `desk_reports.csv`, written by relative path, only through `ledger_io.append_row` under `ledger_io.locked`. No bare `open(..., "w"/"a")` on it anywhere.
- Unit tests make no network call. Real-network tests are marked `@pytest.mark.integration`.
- Real-data runs go only through `scripts/reality_run.py`. Never read gold's sealed span 2014-01-01 → 2021-04-26: no OANDA request asks for more than 80 daily bars, the Treasury year is the current or the previous year, the CFTC request asks for 2 reports.
- Outside requests carry `User-Agent: Mozilla/5.0` (as `release_actuals.py` does) and nothing about the owner.
- Everything the owner reads (the page, each row's `facts` and `reason`) passes `tests/_plain_english.py` (`BANNED` and `BANNED_RAW`), uses 12-hour PT times through `display_time.to_display`, and shows no rule id and no instrument code.
- The frozen rule ids are `RATES_v1`, `DOLLAR_v1`, `POSITIONING_v1`, `CHART_v1`, `NEWS_FACTS_v1`, `EVIDENCE_FACTS_v1`. Thresholds, verbatim from the spec: 0.05 points over 5 published days; 0.5% over 5 daily closes; 1.0 point week over week; the close 65 daily bars earlier. Stale limits in calendar days: rates 4, positioning 10, dollar 4, chart 4; stale means strictly more than the limit.
- No notification is sent by anything in this build.
- TDD: every test is written and watched to fail before the code that passes it.

## Details this plan pins (the spec left them to the builder)

1. **Rounding.** Each rule compares the figure as the owner reads it: the change rounded to 2 decimal places, then compared with the threshold. So 2.85 → 2.80 is exactly −0.05 and leans up.
2. **"Today"** is the PT calendar date of the run. The run is due from 3:35 AM to 2:00 PM PT on a day gold is open (`market_basics._market_status`).
3. **Network not reachable:** the wrapper does not run the desks and tries again at the next 5-minute slot. A day with no network all morning has no rows and shows as a missed day in the heartbeat. (Reason: a run seconds into a wake would spend the day's one run on six NO DATA rows.)
4. **Branch guard:** the wrapper checks the branch itself and quietly does not run off `main`, logging one line a day. It does not call `live_guard`, so it never sends a second notification on a morning the briefing already sent one.
5. **News desk statuses:** NO DATA when `calendar.csv` cannot be read; STALE when the calendar's newest event is more than 7 days before the run; a missing or empty release ledger is OK and is said in words.
6. **Evidence desk status:** NO DATA when gold's daily candles cannot be read (the volatility third is then unknown); the reminders are still shown.
7. **Evidence, releases with no measured window:** R57 measured the jobs report, CPI and the Fed decision only. Any other high-impact release due within 24 hours is listed with the words "no stand-aside window was measured for this release".
8. **Freshness cadence** for `desk_reports.csv`: 120 hours (Thursday 3:35 AM to Monday 2:00 PM PT across a Friday closure is 106 hours).
9. **Runner location:** the runner's logic is in `desks/runner.py`; `scripts/run_desks.py` only parses the command line.
10. **`desks` joins the plain-description test** (`tests/test_plain_file_descriptions.py` FOLDERS).
11. **Fixtures:** the two Treasury replies were saved 2026-12-12; the CFTC reply was saved 2026-12-14 (three reports, newest 8 Dec). All three are already in `tests/fixtures/desks/`.

## Review Focus

Each line has a test in the task named.

1. A source answers HTTP 200 with something that is not the table (an error page, an empty body). Expected: NO DATA with a note saying the reply could not be read, never a lean. (Task 2)
2. OANDA returns fewer daily bars than the rule needs (40 instead of 66). Expected: NO DATA "not enough history", never a comparison against the wrong bar. (Tasks 4, 6)
3. Two runs overlap (a 5-minute slot and a run by hand). Expected: six rows that day, not twelve. (Task 10)
4. A row already in the ledger has an unreadable time. Expected: the due check and the page still work; that row counts as "not today". (Task 1)
5. A run late in the PT day (5:00 PM PT is the next day in UTC) followed by the next morning's run. Expected: both days get their rows; "today" is the PT date. (Task 1)

---

## File map

| File | Responsibility |
|---|---|
| `desks/__init__.py` | Package marker with a one-line description |
| `desks/report.py` | `DeskReport`, statuses, leans, the row format, ledger read/write, once-a-day check, the page |
| `desks/sources.py` | The Treasury and CFTC fetchers and parsers; OANDA candles through `oanda_feed`; `SourceError` |
| `desks/rates.py`, `dollar.py`, `positioning.py`, `chart.py` | One frozen lean rule each |
| `desks/news.py`, `evidence.py` | Facts only |
| `desks/runner.py` | Due check, running all six, writing, heartbeat lines |
| `scripts/run_desks.py` | Command line: `due`, `run`, `report` |
| `scripts/scheduled_desks.sh` | launchd wrapper |
| `scripts/launchd/com.quis.intelligence.desks.plist` | The schedule |
| `tests/test_desks_*.py` | One test file per module above |

---

### Task 1: The row, the ledger and the once-a-day check

**Files:**
- Create: `desks/__init__.py`, `desks/report.py`, `tests/test_desks_report.py`
- Modify: `.gitignore` (add `desk_reports.csv`), `scripts/backup_ledgers.py` (`EVIDENCE`), `tests/test_safe_writes.py:67`, `tests/test_ledger_headers.py` (`LEDGERS`, `_schema`)

**Interfaces — Produces:**

```python
FIELDS = ["run_time_utc", "desk", "rule_id", "status", "lean", "facts",
          "reason", "data_as_of", "source", "gold_price", "note"]
LEDGER = "desk_reports.csv"                      # relative: lands in the cwd
PAGE = os.path.join("logs", "desks", "latest.txt")
OK, STALE, NO_DATA = "OK", "STALE", "NO DATA"
UP, DOWN, NO_VIEW = "up", "down", "no view"
DESKS = ("rates", "dollar", "positioning", "chart", "news", "evidence")
LEAN_DESKS = ("rates", "dollar", "positioning", "chart")
PT = ZoneInfo("America/Los_Angeles")

@dataclass(frozen=True)
class DeskReport:
    desk: str; rule_id: str; status: str; lean: str
    facts: str; reason: str; data_as_of: str; source: str; note: str = ""
    # __post_init__ raises ValueError when: status not in the three; lean set
    # while status != OK; lean set on a fact desk; lean not in ("", up, down,
    # no view); a lean desk with status OK and lean "".

def no_data(desk: str, rule_id: str, source: str, note: str) -> DeskReport
def is_stale(data_as_of: date, today: date, limit_days: int) -> bool   # (today - data_as_of).days > limit_days
def pt_date(now: datetime) -> date
def to_row(report: DeskReport, run_time: datetime, gold_price: Optional[float]) -> Dict[str, str]
def read_ledger(path: str = LEDGER) -> List[Dict[str, str]]            # [] when the file is missing
def rows_for(rows: List[Dict[str, str]], day: date) -> List[Dict[str, str]]  # rows whose run_time_utc is that PT date
def write_reports(reports: List[DeskReport], run_time: datetime,
                  gold_price: Optional[float], path: str = LEDGER) -> bool
```

`write_reports` holds `ledger_io.locked(path)` from its read to its last append, returns `False` and writes nothing when `rows_for(read_ledger(path), pt_date(run_time))` is not empty, else appends one row per report with `ledger_io.append_row` and returns `True`. `run_time_utc` is written as `2026-12-14T11:36:02Z`; `gold_price` as `"3726.25"` or `""`.

- [ ] **Step 1: Write the failing tests** in `tests/test_desks_report.py`:

```python
T = datetime(2026, 12, 14, 11, 36, 2, tzinfo=timezone.utc)      # Mon 3:36 AM PT

def _ok(desk="rates", lean=R.UP):
    return R.DeskReport(desk, "RATES_v1", R.OK, lean, "facts.", "reason.", "2026-12-11", "US Treasury")

def test_fields_are_the_specs_eleven_columns():
    assert R.FIELDS == ["run_time_utc", "desk", "rule_id", "status", "lean", "facts",
                        "reason", "data_as_of", "source", "gold_price", "note"]

@pytest.mark.parametrize("status", [R.STALE, R.NO_DATA])
def test_a_lean_is_refused_unless_the_status_is_ok(status):
    with pytest.raises(ValueError):
        R.DeskReport("rates", "RATES_v1", status, R.NO_VIEW, "f", "r", "", "s")

def test_a_fact_desk_cannot_carry_a_lean():
    with pytest.raises(ValueError):
        R.DeskReport("news", "NEWS_FACTS_v1", R.OK, R.UP, "f", "r", "", "s")

def test_an_ok_lean_desk_must_say_up_down_or_no_view():
    with pytest.raises(ValueError):
        R.DeskReport("rates", "RATES_v1", R.OK, "", "f", "r", "", "s")

def test_stale_is_strictly_more_than_the_limit():
    assert R.is_stale(date(2026, 12, 10), date(2026, 12, 14), 4) is False
    assert R.is_stale(date(2026, 12, 9), date(2026, 12, 14), 4) is True

def test_rows_are_written_once_per_pt_day(tmp_path):
    p = str(tmp_path / R.LEDGER)
    assert R.write_reports([_ok()], T, 3726.25, p) is True
    assert R.write_reports([_ok()], T + timedelta(hours=2), 3730.0, p) is False
    rows = R.read_ledger(p)
    assert len(rows) == 1 and rows[0]["gold_price"] == "3726.25"
    assert rows[0]["run_time_utc"] == "2026-12-14T11:36:02Z"

def test_today_is_the_pt_date_not_the_utc_date(tmp_path):          # Review Focus 5
    p = str(tmp_path / R.LEDGER)
    late = datetime(2026, 12, 15, 1, 0, tzinfo=timezone.utc)        # Mon 5:00 PM PT
    nxt = datetime(2026, 12, 15, 11, 35, tzinfo=timezone.utc)       # Tue 3:35 AM PT
    assert R.write_reports([_ok()], late, None, p) is True
    assert R.write_reports([_ok()], nxt, None, p) is True
    assert len(R.rows_for(R.read_ledger(p), date(2026, 12, 14))) == 1

def test_a_row_with_an_unreadable_time_counts_as_not_today(tmp_path):  # Review Focus 4
    rows = [dict.fromkeys(R.FIELDS, "") | {"run_time_utc": "garbage"}]
    assert R.rows_for(rows, date(2026, 12, 14)) == []

def test_the_header_on_disk_is_fields(tmp_path):
    p = str(tmp_path / R.LEDGER); R.write_reports([_ok()], T, None, p)
    assert next(csv.reader(open(p))) == R.FIELDS

def test_the_writer_uses_ledger_io_only():
    src = open(os.path.join(ROOT, "desks", "report.py")).read()
    assert "append_row" in src and "locked(" in src
    assert not re.search(r"open\([^)]*[\"'][wa]\+?[\"']", src.split("def write_page")[0])
```

- [ ] **Step 2: Run** `pytest tests/test_desks_report.py -q`. Expected: fails at import, `No module named 'desks'`.
- [ ] **Step 3: Implement** `desks/__init__.py` (docstring only: "The information desks: six sources of gold information, one row each per weekday.") and `desks/report.py` to the interface above.
- [ ] **Step 4: Run** the same command. Expected: all pass.
- [ ] **Step 5: Add the ledger to the pinned lists, red first.** In `tests/test_safe_writes.py:67` change the expected list to `["notification_log.csv", "release_actuals_log.csv", "desk_reports.csv"]`; in `tests/test_ledger_headers.py` add `("desk_reports.csv", "desks.report", "FIELDS")` to `LEDGERS` and make `_schema` use `importlib.import_module(module_name)`. Run both files: `test_safe_writes` fails on the list. Then add `"desk_reports.csv",   # desks/report.py (information_desks_design.md)` to `EVIDENCE` in `scripts/backup_ledgers.py` and `desk_reports.csv` to `.gitignore` after `release_actuals_log.csv`. Run both files again: pass (the header test for the new ledger skips: no file).
- [ ] **Step 6: Full suite, then commit** `desks/__init__.py desks/report.py tests/test_desks_report.py .gitignore scripts/backup_ledgers.py tests/test_safe_writes.py tests/test_ledger_headers.py` as "Information desks: the row format and the ledger writer".

### Task 2: The sources

**Files:**
- Create: `desks/sources.py`, `tests/test_desks_sources.py`, `tests/fixtures/desks/treasury_real_with_gaps.csv`
- Already present: `tests/fixtures/desks/treasury_real_2026.csv`, `treasury_nominal_2026.csv`, `cftc_gold.json`

**Interfaces — Produces:**

```python
class SourceError(Exception): ...
TIMEOUT_S = 20
TREASURY_REAL = "daily_treasury_real_yield_curve"
TREASURY_NOMINAL = "daily_treasury_yield_curve"
CFTC_URL = "https://publicreporting.cftc.gov/resource/72hh-3qpy.json"
CFTC_PARAMS = {"cftc_contract_market_code": "088691",
               "$order": "report_date_as_yyyy_mm_dd DESC", "$limit": "2"}

def treasury_url(kind: str, year: int) -> str
    # https://home.treasury.gov/resource-center/data-chart-center/interest-rates/
    # daily-treasury-rates.csv/{year}/all?type={kind}&field_tdr_date_value={year}&page&_format=csv
def parse_treasury(text: str, column: str) -> List[Tuple[date, Optional[float]]]   # newest first
def treasury_rates(kind: str, column: str, year: int) -> List[Tuple[date, Optional[float]]]

@dataclass(frozen=True)
class Week:
    report_date: date; long: int; short: int; open_interest: int
def parse_cftc(text: str) -> List[Week]                                             # newest first
def cftc_gold() -> List[Week]

@dataclass(frozen=True)
class Bar:
    closed: date        # the PT date the bar closed: (open time + 24 h) in PT
    high: float; low: float; close: float
def daily_bars(pair: str, count: int) -> List[Bar]      # oldest first; count <= 80 or ValueError
def gold_price_now() -> Optional[float]                 # last completed 15-minute close, None on failure
```

Rules: a cell that is empty or `N/A` parses to `None`; a reply without a `Date` column or without the asked column raises `SourceError("… reply could not be read …")`; a CFTC row is read from `report_date_as_yyyy_mm_dd`, `m_money_positions_long_all`, `m_money_positions_short_all`, `open_interest_all` (strings in the reply), is refused unless `futonly_or_combined == "FutOnly"`, and a missing field raises `SourceError` naming it. Fetches use `requests.get(url, timeout=TIMEOUT_S, headers={"User-Agent": "Mozilla/5.0"})`, one attempt, and turn any `requests` error or non-200 into `SourceError`. `daily_bars` calls `oanda_feed.get_daily_bars(pair, count=count)` and raises `SourceError(oanda_feed.last_error() or "no reason given")` on `None`.

- [ ] **Step 1: Make the gaps fixture:** copy `treasury_real_2026.csv` to `treasury_real_with_gaps.csv` and, in the copy only, set the 10-year cell of `12/11/2026` to `N/A` and of `12/04/2026` to empty. This file is hand-edited and its name says so.
- [ ] **Step 2: Write the failing tests:**

```python
def test_treasury_real_reply_is_parsed_newest_first():
    rows = S.parse_treasury(_fx("treasury_real_2026.csv"), "10 YR")
    assert rows[0] == (date(2026, 12, 11), 2.79) and rows[5] == (date(2026, 12, 4), 2.90)
    assert rows[-1] == (date(2026, 1, 2), 1.94) and len(rows) == 237

def test_treasury_two_year_is_read_from_the_nominal_table():
    assert S.parse_treasury(_fx("treasury_nominal_2026.csv"), "2 Yr")[0] == (date(2026, 12, 11), 4.74)

def test_missing_values_parse_to_none():
    rows = dict(S.parse_treasury(_fx("treasury_real_with_gaps.csv"), "10 YR"))
    assert rows[date(2026, 12, 11)] is None and rows[date(2026, 12, 4)] is None
    assert rows[date(2026, 12, 10)] == 2.80

@pytest.mark.parametrize("text", ["", "<html><body>Access denied</body></html>", "Date,\"5 YR\"\n12/11/2026,2.64\n"])
def test_a_reply_that_is_not_the_table_is_refused(text):            # Review Focus 1
    with pytest.raises(S.SourceError, match="could not be read"):
        S.parse_treasury(text, "10 YR")

def test_cftc_reply_is_parsed_newest_first():
    w = S.parse_cftc(_fx("cftc_gold.json"))
    assert w[0] == S.Week(date(2026, 12, 8), 124338, 25487, 352525)
    assert w[1] == S.Week(date(2026, 12, 1), 120824, 28530, 349733)

def test_cftc_reply_missing_a_field_names_it():
    bad = json.dumps([{"report_date_as_yyyy_mm_dd": "2026-12-08T00:00:00.000", "futonly_or_combined": "FutOnly"}])
    with pytest.raises(S.SourceError, match="m_money_positions_long_all"):
        S.parse_cftc(bad)

def test_cftc_combined_report_is_refused():
    rows = json.loads(_fx("cftc_gold.json")); rows[0]["futonly_or_combined"] = "Combined"
    with pytest.raises(S.SourceError):
        S.parse_cftc(json.dumps(rows))

@pytest.mark.parametrize("text", ["", "[]", "<html>", '{"error": true}'])
def test_a_cftc_reply_that_is_not_the_list_is_refused(text):        # Review Focus 1
    with pytest.raises(S.SourceError, match="could not be read"):
        S.parse_cftc(text)

def test_a_daily_bar_is_dated_by_its_pt_close(monkeypatch):
    # opens Thu 10 Dec 22:00 UTC (5 PM New York), closes Fri 11 Dec 2 PM PT
    df = pd.DataFrame({"Open": [1.0], "High": [3.0], "Low": [0.5], "Close": [2.0], "Volume": [1]},
                      index=pd.DatetimeIndex([pd.Timestamp("2026-12-10T22:00:00Z")], name="Datetime"))
    monkeypatch.setattr(oanda_feed, "get_daily_bars", lambda pair, count: df)
    assert S.daily_bars("XAU_USD", 70) == [S.Bar(date(2026, 12, 11), 3.0, 0.5, 2.0)]

def test_a_failed_candle_read_carries_the_feeds_reason(monkeypatch):
    monkeypatch.setattr(oanda_feed, "get_daily_bars", lambda pair, count: None)
    monkeypatch.setattr(oanda_feed, "last_error", lambda: "request timed out (D XAU_USD, 3 attempts)")
    with pytest.raises(S.SourceError, match="request timed out"):
        S.daily_bars("XAU_USD", 70)

def test_no_request_can_reach_far_back():
    with pytest.raises(ValueError):
        S.daily_bars("XAU_USD", 81)
    assert S.CFTC_PARAMS["$limit"] == "2"

def test_fetch_errors_become_source_errors(monkeypatch):
    def boom(*a, **k): raise requests.ConnectionError("down")
    monkeypatch.setattr(requests, "get", boom)
    with pytest.raises(S.SourceError):
        S.cftc_gold()
    with pytest.raises(S.SourceError):
        S.treasury_rates(S.TREASURY_REAL, "10 YR", 2026)

def test_requests_carry_a_generic_client_name_and_a_20_second_limit(monkeypatch):
    seen = {}
    class Reply:
        status_code = 200; text = _fx("cftc_gold.json")
        def raise_for_status(self): pass
    def fake(url, **k): seen.update(k, url=url); return Reply()
    monkeypatch.setattr(requests, "get", fake)
    S.cftc_gold()
    assert seen["timeout"] == 20 and seen["headers"] == {"User-Agent": "Mozilla/5.0"}
    assert seen["params"] == S.CFTC_PARAMS

@pytest.mark.integration
def test_live_treasury_answers(): ...   # treasury_rates(TREASURY_REAL, "10 YR", this year): at least one valued row
@pytest.mark.integration
def test_live_cftc_answers(): ...       # cftc_gold(): two Weeks, newest first, open_interest > 0
@pytest.mark.integration
def test_live_oanda_daily_bars_answer(): ...   # daily_bars("XAU_USD", 70): 66 or more Bars
```

- [ ] **Step 3: Run** `pytest tests/test_desks_sources.py -q`. Expected: fails, `cannot import name 'sources'`.
- [ ] **Step 4: Implement** `desks/sources.py` to the interface.
- [ ] **Step 5: Run** the file again. Expected: all pass, three deselected.
- [ ] **Step 6: Full suite, then commit** `desks/sources.py tests/test_desks_sources.py tests/fixtures/desks/treasury_real_with_gaps.csv` as "Information desks: the three sources and their parsers".

### Task 3: The rates desk

**Files:** Create `desks/rates.py`, `tests/test_desks_rates.py`

**Interfaces:**
- Consumes: `sources.treasury_rates`, `sources.TREASURY_REAL`, `sources.TREASURY_NOMINAL`, `report.DeskReport`, `no_data`, `is_stale`, `pt_date`.
- Produces: `DESK = "rates"`, `RULE_ID = "RATES_v1"`, `SOURCE = "US Treasury daily rate tables"`, `STALE_DAYS = 4`, `THRESHOLD = 0.05`, `LOOK_BACK = 5`,
  `fetch(now) -> {"real": [(date, Optional[float])], "two_year": [(date, Optional[float])]}`,
  `report(data, now) -> DeskReport`.

`fetch`: the current PT year's real table; if it holds fewer than 6 valued rows, the previous year's rows are added. The 2-year table is fetched inside its own `try`; a failure leaves `two_year` empty and the lean unaffected. `report`: valued rows newest first; fewer than 6 → NO DATA, note "fewer than six published days of history"; `change = round(newest − sixth, 2)`; stale check on the newest valued date; `change <= -0.05` → up, `>= 0.05` → down, else no view.

- [ ] **Step 1: Write the failing tests:**

```python
NOW = datetime(2026, 12, 14, 11, 36, tzinfo=timezone.utc)

def _data(values, start=date(2026, 12, 11), two_year=4.74):
    """values newest first, one per day going back (weekends ignored: only order matters)."""
    days = [start - timedelta(days=i) for i in range(len(values))]
    return {"real": list(zip(days, values)), "two_year": [(start, two_year)] if two_year else []}

@pytest.mark.parametrize("newest,sixth,lean", [
    (2.80, 2.85, R.UP),        # exactly 0.05 lower
    (2.81, 2.85, R.NO_VIEW),   # 0.04 lower
    (2.85, 2.80, R.DOWN),      # exactly 0.05 higher
    (2.84, 2.80, R.NO_VIEW),
    (2.80, 2.80, R.NO_VIEW),
])
def test_the_rule_and_its_boundary(newest, sixth, lean):
    rep = rates.report(_data([newest, 9, 9, 9, 9, sixth]), NOW)
    assert (rep.status, rep.lean, rep.rule_id) == (R.OK, lean, "RATES_v1")

def test_the_real_saved_reply():
    rows = S.parse_treasury(_fx("treasury_real_2026.csv"), "10 YR")
    rep = rates.report({"real": rows, "two_year": S.parse_treasury(_fx("treasury_nominal_2026.csv"), "2 Yr")}, NOW)
    assert rep.lean == R.UP and rep.data_as_of == "2026-12-11"
    assert "2.79" in rep.facts and "2.90" in rep.facts and "0.11" in rep.facts and "4.74" in rep.facts

def test_missing_values_are_skipped_at_both_ends():
    rows = S.parse_treasury(_fx("treasury_real_with_gaps.csv"), "10 YR")
    rep = rates.report({"real": rows, "two_year": []}, NOW)
    # valued rows: 12/10 2.80, 12/09, 12/08, 12/07, 12/03 2.95, 12/02 2.91 -> 2.80 vs 2.91
    assert rep.data_as_of == "2026-12-10" and "2.91" in rep.facts and rep.lean == R.UP

def test_short_history_is_no_data_not_no_view():
    rep = rates.report(_data([2.8, 2.8, 2.8, 2.8, 2.8]), NOW)
    assert (rep.status, rep.lean) == (R.NO_DATA, "") and "six" in rep.note

def test_old_figures_are_stale_with_no_lean():
    rep = rates.report(_data([2.0, 9, 9, 9, 9, 2.9], start=date(2026, 12, 9)), NOW)   # 5 days old
    assert (rep.status, rep.lean) == (R.STALE, "")
    assert rates.report(_data([2.0, 9, 9, 9, 9, 2.9], start=date(2026, 12, 10)), NOW).status == R.OK

def test_a_missing_two_year_rate_does_not_cost_the_lean():
    rep = rates.report(_data([2.80, 9, 9, 9, 9, 2.90], two_year=None), NOW)
    assert rep.lean == R.UP and "not available" in rep.facts

def test_fetch_adds_last_years_table_when_this_year_is_short(monkeypatch):
    asked = []
    def fake(kind, column, year):
        asked.append((kind, year))
        return [(date(year, 1, 5), 1.9)] if kind == S.TREASURY_REAL else []
    monkeypatch.setattr(S, "treasury_rates", fake)
    data = rates.fetch(datetime(2027, 1, 6, 12, tzinfo=timezone.utc))
    assert (S.TREASURY_REAL, 2027) in asked and (S.TREASURY_REAL, 2026) in asked
    assert len(data["real"]) == 2

def test_the_words_are_plain():
    rep = rates.report(_data([2.80, 9, 9, 9, 9, 2.90]), NOW)
    for text in (rep.facts, rep.reason):
        assert not BANNED.search(text) and not BANNED_RAW.search(text) and "RATES" not in text
```

- [ ] **Step 2: Run** `pytest tests/test_desks_rates.py -q`. Expected: fails at import.
- [ ] **Step 3: Implement** `desks/rates.py`.
- [ ] **Step 4: Run** again. Expected: all pass.
- [ ] **Step 5: Full suite, commit** both files as "Information desks: the rates desk (RATES_v1)".

### Task 4: The dollar desk

**Files:** Create `desks/dollar.py`, `tests/test_desks_dollar.py`

**Interfaces:**
- Consumes: `sources.daily_bars`, `sources.Bar`.
- Produces: `DESK = "dollar"`, `RULE_ID = "DOLLAR_v1"`, `SOURCE = "OANDA daily candles for three dollar pairs"`, `STALE_DAYS = 4`, `THRESHOLD = 0.5`, `LOOK_BACK = 5`, `PAIRS = (("USD_JPY", +1, "the yen"), ("EUR_USD", -1, "the euro"), ("AUD_USD", -1, "the Australian dollar"))`,
  `fetch(now) -> {pair: [Bar]}` (10 bars each), `report(data, now) -> DeskReport`.

`report`: each pair needs 6 bars or the status is NO DATA, note "not enough history"; per pair `sign × (close[-1] / close[-6] − 1) × 100`; `basket = round(mean of the three, 2)`; `basket <= -0.5` → up; `>= 0.5` → down; `data_as_of` is the oldest of the three newest close dates and the stale check uses it.

- [ ] **Step 1: Write the failing tests:**

```python
def _bars(first, last, n=6, end=date(2026, 12, 11)):
    closes = [first] * (n - 1) + [last]
    return [S.Bar(end - timedelta(days=n - 1 - i), c, c, c) for i, c in enumerate(closes)]

def _data(jpy=0.0, eur=0.0, aud=0.0):
    """Each argument is that pair's own % change over the 5 closes."""
    return {"USD_JPY": _bars(100, 100 * (1 + jpy / 100)),
            "EUR_USD": _bars(1.0, 1.0 * (1 + eur / 100)),
            "AUD_USD": _bars(1.0, 1.0 * (1 + aud / 100))}

@pytest.mark.parametrize("jpy,eur,aud,lean", [
    (1.5, 0.0, 0.0, R.DOWN),      # basket +0.50: dollar stronger
    (1.47, 0.0, 0.0, R.NO_VIEW),  # +0.49
    (-1.5, 0.0, 0.0, R.UP),       # -0.50
    (0.0, 1.5, 0.0, R.UP),        # the euro up 1.5% is the dollar down 0.5
    (0.0, 0.0, -1.5, R.DOWN),     # the Australian dollar down is the dollar up
    (0.6, 0.6, 0.6, R.NO_VIEW),   # +0.6 - 0.6 - 0.6 = -0.2
])
def test_the_rule_its_signs_and_its_boundary(jpy, eur, aud, lean):
    rep = dollar.report(_data(jpy, eur, aud), NOW)
    assert (rep.status, rep.lean, rep.rule_id) == (R.OK, lean, "DOLLAR_v1")

def test_too_few_bars_is_no_data():                                 # Review Focus 2
    d = _data(); d["EUR_USD"] = d["EUR_USD"][-5:]
    rep = dollar.report(d, NOW)
    assert (rep.status, rep.lean) == (R.NO_DATA, "") and "history" in rep.note

def test_the_look_back_is_five_closes_not_the_first_bar_given():
    d = {p: _bars(1.0, 1.0, n=10) for p in ("USD_JPY", "EUR_USD", "AUD_USD")}
    d["USD_JPY"][0] = S.Bar(d["USD_JPY"][0].closed, 50, 50, 50)     # far older bar must not matter
    assert dollar.report(d, NOW).lean == R.NO_VIEW

def test_stale_uses_the_oldest_of_the_three_dates():
    d = _data(1.5); d["AUD_USD"] = _bars(1.0, 1.0, end=date(2026, 12, 9))
    assert dollar.report(d, NOW).status == R.STALE

def test_the_words_are_plain_and_name_no_instrument():
    rep = dollar.report(_data(1.5), NOW)
    for text in (rep.facts, rep.reason):
        assert not BANNED_RAW.search(text) and "USD" not in text and "the yen" in rep.facts
def test_fetch_asks_for_ten_bars_of_each_pair(monkeypatch): ...     # spy on S.daily_bars: three calls, count == 10
```

- [ ] **Step 2: Run** `pytest tests/test_desks_dollar.py -q`. Expected: fails at import.
- [ ] **Step 3: Implement** `desks/dollar.py`.
- [ ] **Step 4: Run** again: all pass. **Step 5:** full suite, commit both files as "Information desks: the dollar desk (DOLLAR_v1)".

### Task 5: The positioning desk

**Files:** Create `desks/positioning.py`, `tests/test_desks_positioning.py`

**Interfaces:**
- Consumes: `sources.cftc_gold`, `sources.Week`.
- Produces: `DESK = "positioning"`, `RULE_ID = "POSITIONING_v1"`, `SOURCE = "CFTC Disaggregated report, futures only, COMEX gold"`, `STALE_DAYS = 10`, `THRESHOLD = 1.0`, `fetch(now) -> [Week]`, `report(weeks, now) -> DeskReport`.

`report`: needs 2 weeks, newest first, or NO DATA; `share = (long − short) / open_interest × 100` (an `open_interest` of 0 is NO DATA); `change = round(share_new − share_old, 2)`; `>= 1.0` → up; `<= -1.0` → down; `data_as_of` is the newest report date.

- [ ] **Step 1: Write the failing tests:**

```python
def _weeks(new_share, old_share, newest=date(2026, 12, 8)):
    w = lambda d, s: S.Week(d, round(1000 * s) + 20000, 20000, 100000)   # share == s exactly
    return [w(newest, new_share), w(newest - timedelta(days=7), old_share)]

@pytest.mark.parametrize("new,old,lean", [
    (28.0, 27.0, R.UP), (27.99, 27.0, R.NO_VIEW),
    (27.0, 28.0, R.DOWN), (27.01, 28.0, R.NO_VIEW), (27.0, 27.0, R.NO_VIEW)])
def test_the_rule_and_its_boundary(new, old, lean):
    rep = positioning.report(_weeks(new, old), NOW)
    assert (rep.status, rep.lean, rep.rule_id) == (R.OK, lean, "POSITIONING_v1")

def test_the_real_saved_reply():
    rep = positioning.report(S.parse_cftc(_fx("cftc_gold.json")), NOW)
    # 8 Dec: (124338 - 25487) / 352525 = 28.04%; 1 Dec: (120824 - 28530) / 349733 = 26.39%
    assert rep.lean == R.UP and rep.data_as_of == "2026-12-08"
    assert "28.04" in rep.facts and "26.39" in rep.facts and "1.65" in rep.facts

def test_one_report_is_no_data():
    assert positioning.report(_weeks(28, 27)[:1], NOW).status == R.NO_DATA
def test_zero_open_interest_is_no_data():
    w = [S.Week(date(2026, 12, 8), 1, 1, 0), S.Week(date(2026, 12, 1), 1, 1, 100)]
    assert positioning.report(w, NOW).status == R.NO_DATA
def test_ten_days_old_is_ok_and_eleven_is_stale():
    assert positioning.report(_weeks(28, 27, newest=date(2026, 12, 4)), NOW).status == R.OK
    rep = positioning.report(_weeks(28, 27, newest=date(2026, 12, 3)), NOW)
    assert (rep.status, rep.lean) == (R.STALE, "")
def test_the_words_are_plain(): ...   # facts and reason pass BANNED and BANNED_RAW; no "POSITIONING"
```

- [ ] **Step 2: Run**: fails at import. **Step 3:** implement. **Step 4:** run: pass. **Step 5:** full suite, commit as "Information desks: the positioning desk (POSITIONING_v1)".

### Task 6: The chart desk

**Files:** Create `desks/chart.py`, `tests/test_desks_chart.py`

**Interfaces:** `DESK = "chart"`, `RULE_ID = "CHART_v1"`, `SOURCE = "OANDA daily gold candles"`, `STALE_DAYS = 4`, `LOOK_BACK = 65`, `fetch(now) -> [Bar]` (`daily_bars("XAU_USD", 70)`), `report(bars, now) -> DeskReport`.

`report`: needs 66 bars or NO DATA "not enough history"; compares `bars[-1].close` with `bars[-66].close`: above → up, below → down, equal → no view; `data_as_of = bars[-1].closed`. Facts show both closes as dollars with thousands separators.

- [ ] **Step 1: Write the failing tests:**

```python
def _bars(n, last, back, end=date(2026, 12, 11)):
    closes = [1.0] * n; closes[-1] = last
    if n >= 66: closes[-66] = back
    return [S.Bar(end - timedelta(days=n - 1 - i), c, c, c) for i, c in enumerate(closes)]

@pytest.mark.parametrize("last,back,lean", [
    (3726.25, 3500.0, R.UP), (3500.0, 3726.25, R.DOWN), (3600.0, 3600.0, R.NO_VIEW), (3600.01, 3600.0, R.UP)])
def test_the_rule(last, back, lean):
    rep = chart.report(_bars(70, last, back), NOW)
    assert (rep.status, rep.lean, rep.rule_id) == (R.OK, lean, "CHART_v1")

def test_it_reads_the_bar_65_back_and_no_other():
    bars = _bars(70, 3600.0, 3600.0)
    bars[-65] = S.Bar(bars[-65].closed, 1, 1, 1); bars[-67] = S.Bar(bars[-67].closed, 9999, 9999, 9999)
    assert chart.report(bars, NOW).lean == R.NO_VIEW

@pytest.mark.parametrize("n", [0, 40, 65])
def test_too_few_bars_is_no_data(n):                                # Review Focus 2
    rep = chart.report(_bars(n, 1, 1) if n else [], NOW)
    assert (rep.status, rep.lean) == (R.NO_DATA, "") and "history" in rep.note
def test_sixty_six_bars_is_enough():
    assert chart.report(_bars(66, 2.0, 1.0), NOW).lean == R.UP
def test_a_monday_after_a_friday_closure_is_ok_and_one_day_more_is_stale():
    assert chart.report(_bars(70, 2, 1, end=date(2026, 12, 10)), NOW).status == R.OK
    assert chart.report(_bars(70, 2, 1, end=date(2026, 12, 9)), NOW).status == R.STALE
def test_the_words_are_plain_and_show_dollars():
    rep = chart.report(_bars(70, 3726.25, 3500.0), NOW)
    assert "$3,726.25" in rep.facts and "$3,500.00" in rep.facts and "XAU" not in rep.facts
    assert not BANNED_RAW.search(rep.facts + rep.reason)
```

- [ ] **Step 2: Run**: fails at import. **Step 3:** implement. **Step 4:** run: pass. **Step 5:** full suite, commit as "Information desks: the chart desk (CHART_v1)".

### Task 7: The news desk

**Files:** Create `desks/news.py`, `tests/test_desks_news.py`

**Interfaces:** `DESK = "news"`, `RULE_ID = "NEWS_FACTS_v1"`, `SOURCE = "release_actuals_log.csv and calendar.csv"`, `CALENDAR = "calendar.csv"`, `RELEASES = "release_actuals_log.csv"`, `STALE_DAYS = 7`,
`fetch(now) -> {"calendar": Optional[List[Dict]], "calendar_problem": str, "releases": Optional[List[Dict]]}` (both read by relative path, read only; `releases` is `None` when the file does not exist),
`report(data, now) -> DeskReport`, `next_briefing(now) -> datetime` (3:45 AM PT on the next day after today for which `market_basics.is_trading_day` is true).

`report`: the lean is always `""`. Latest release: the ledger rows with `status == "GOT IT"` that share the newest `release_time_utc`; each is shown as the calendar's own event name, the actual, the forecast and the surprise. No such rows: "No release figures are recorded yet." File absent: "The release record does not exist yet, so no figures can be shown." (AGENTS rule 9: the two are different sentences.) Due: calendar rows with `now < time <= next_briefing(now)`, each with its 12-hour PT time; none: "No high-impact US release is due before the next briefing." Calendar times, and the ledger's `release_time_utc`, are naive UTC `YYYY-MM-DD HH:MM`. Statuses as pinned in item 5 above.

- [ ] **Step 1: Write the failing tests:**

```python
CAL = [{"time": "2026-12-14 13:30", "currency": "USD", "event": "Core PPI m/m", "forecast": "0.2%", "previous": "0.3%", "impact": "High"},
       {"time": "2026-12-15 13:30", "currency": "USD", "event": "Retail Sales m/m", "forecast": "0.4%", "previous": "0.1%", "impact": "High"}]
REL = [{"release_time_utc": "2026-12-10 13:30", "event": "Core CPI m/m", "status": "GOT IT", "actual": "0.3%", "forecast": "0.2%", "surprise": "+0.1"},
       {"release_time_utc": "2026-12-10 13:30", "event": "CPI y/y", "status": "GOT IT", "actual": "2.9%", "forecast": "2.9%", "surprise": "0.0"},
       {"release_time_utc": "2026-12-04 13:30", "event": "Unemployment Rate", "status": "GOT IT", "actual": "4.4%", "forecast": "4.4%", "surprise": "0.0"},
       {"release_time_utc": "2026-12-11 13:30", "event": "Some Other", "status": "NOT COVERED", "actual": "", "forecast": "", "surprise": ""}]
MON = datetime(2026, 12, 14, 11, 36, tzinfo=timezone.utc)

def test_it_never_gives_a_lean():
    rep = news.report({"calendar": CAL, "calendar_problem": "", "releases": REL}, MON)
    assert (rep.status, rep.lean, rep.rule_id) == (R.OK, "", "NEWS_FACTS_v1")
def test_the_latest_release_is_the_newest_one_that_got_its_figures():
    f = news.report({"calendar": CAL, "calendar_problem": "", "releases": REL}, MON).facts
    assert "Core CPI m/m" in f and "0.3%" in f and "+0.1" in f and "CPI y/y" in f
    assert "Unemployment Rate" not in f and "Some Other" not in f
def test_due_means_before_the_next_briefing():
    f = news.report({"calendar": CAL, "calendar_problem": "", "releases": REL}, MON).facts
    assert "Core PPI m/m" in f and "5:30 AM PT" in f      # today, Mon 5:30 AM PT
    assert "Retail Sales" not in f                         # Tue 5:30 AM PT is after Tue's 3:45 AM briefing
def test_next_briefing_skips_the_weekend_and_closed_days():
    fri = datetime(2026, 12, 18, 11, 36, tzinfo=timezone.utc)
    assert news.next_briefing(fri) == datetime(2026, 12, 21, 3, 45, tzinfo=R.PT)
    assert news.next_briefing(datetime(2026, 12, 24, 11, 36, tzinfo=timezone.utc)) == datetime(2026, 12, 28, 3, 45, tzinfo=R.PT)
def test_an_empty_record_and_a_missing_record_read_differently():
    a = news.report({"calendar": CAL, "calendar_problem": "", "releases": []}, MON)
    b = news.report({"calendar": CAL, "calendar_problem": "", "releases": None}, MON)
    assert a.status == b.status == R.OK and a.facts != b.facts and "does not exist yet" in b.facts
def test_an_unreadable_calendar_is_no_data():
    rep = news.report({"calendar": None, "calendar_problem": "file not found", "releases": REL}, MON)
    assert rep.status == R.NO_DATA and "file not found" in rep.note
def test_a_calendar_a_week_out_of_date_is_stale():
    old = [dict(CAL[0], time="2026-12-06 13:30")]
    assert news.report({"calendar": old, "calendar_problem": "", "releases": REL}, MON).status == R.STALE
def test_fetch_reads_both_files_from_the_working_folder_and_writes_nothing(tmp_path): ...
    # write the two CSVs into tmp_path (the test's cwd); fetch returns their rows; both files' bytes unchanged
def test_fetch_with_no_files_reports_instead_of_raising(tmp_path): ...
    # calendar None with a problem sentence; releases None
def test_the_words_are_plain(): ...   # facts and reason pass BANNED and BANNED_RAW
```

- [ ] **Step 2: Run**: fails at import. **Step 3:** implement. **Step 4:** run: pass. **Step 5:** full suite, commit as "Information desks: the news desk (facts only)".

### Task 8: The evidence desk

**Files:** Create `desks/evidence.py`, `tests/test_desks_evidence.py`

**Interfaces:** `DESK = "evidence"`, `RULE_ID = "EVIDENCE_FACTS_v1"`, `SOURCE = "foundation/research_findings.md, calendar.csv and OANDA daily gold candles"`, `THIRD_CUTS = (1.206, 1.480)`, `WINDOW_HOURS = 24`,
`MEASURED = {event name: "data" | "fed"}` for the eight names in `release_actuals.EVENTS` (the seven CPI and jobs names → `"data"`, `"Federal Funds Rate"` → `"fed"`),
`REMINDERS: Tuple[Tuple[str, str, Tuple[str, ...]], ...]` — (finding number, sentence, phrases copied verbatim from that finding's row),
`fetch(now) -> {"calendar": Optional[List[Dict]], "calendar_problem": str, "bars": Optional[List[Bar]], "bars_problem": str}` (20 daily gold bars; a `SourceError` becomes `bars=None` with its text),
`volatility_third(bars) -> Tuple[str, float]` (the mean of the last 14 true ranges as a percent of the last close, rounded to 3 decimal places; below 1.206 "low", up to and including 1.480 "middle", above "high"; needs 15 bars),
`report(data, now) -> DeskReport`.

The sentences (wording may be tightened, the figures may not change):
- Release due, 8:30 data: "… is due at <time>. Measured stand-aside window: from the release to about 35 minutes after (R57)."
- Release due, Fed decision: "… Measured stand-aside window: from 5 minutes before to at least 175 minutes after (R57)."
- Release due, not measured: "… No stand-aside window was measured for this release."
- None due: "No high-impact US release is due in the next 24 hours." Calendar unreadable: "The calendar could not be read, so releases due are unknown."
- Reminders, one each for R49, R58, R53–R55 and R56, taken from the spec §4.1 table.

- [ ] **Step 1: Write the failing tests.** Helpers: `_cal(time, event)` is one calendar row; `_data(cal=[], bars=_flat_bars(1000.0, 13.0), bars_problem="")` builds the input (`cal=None` means unreadable); `_flat_bars(close, day_range)` is 20 bars ending Fri 11 Dec with `high = close + day_range / 2`, `low = close - day_range / 2`, so every true range equals `day_range`; `NOW` is Mon 14 Dec 2026 11:36 UTC.

```python
def _row(number):
    text = open(os.path.join(ROOT, "foundation", "research_findings.md"), encoding="utf-8").read()
    return next(l for l in text.splitlines() if l.startswith(f"| {number} |"))

def test_every_reminder_is_pinned_to_its_findings_row():
    numbers = [n for n, _, _ in evidence.REMINDERS]
    assert numbers == ["R49", "R58", "R53", "R56"]          # R53's sentence names R53–R55
    for number, sentence, phrases in evidence.REMINDERS:
        assert number in sentence and phrases, number
        for p in phrases:
            assert p in _row(number), (number, p)
    assert "REFUTED" in dict((n, p) for n, _, p in evidence.REMINDERS)["R49"]

def test_the_release_window_figures_are_the_records():
    assert "+35 min" in _row("R57") and "+175" in _row("R57") and "No direction carry-on" in _row("R57")
    rep = evidence.report(_data(cal=[_cal("2026-12-14 13:30", "CPI m/m")]), NOW)
    assert "35 minutes" in rep.facts and "(R57)" in rep.facts and "5:30 AM PT" in rep.facts
    fed = evidence.report(_data(cal=[_cal("2026-12-14 19:00", "Federal Funds Rate")]), NOW)
    assert "5 minutes before" in fed.facts and "175 minutes" in fed.facts

def test_measured_names_are_exactly_the_covered_releases():
    import release_actuals
    assert set(evidence.MEASURED) == set(release_actuals.EVENTS)
    assert {k for k, v in evidence.MEASURED.items() if v == "fed"} == {"Federal Funds Rate"}

def test_an_unmeasured_release_says_so():
    rep = evidence.report(_data(cal=[_cal("2026-12-14 13:30", "Core PPI m/m")]), NOW)
    assert "Core PPI m/m" in rep.facts and "No stand-aside window was measured" in rep.facts
def test_the_window_is_twenty_four_hours():
    assert "No high-impact US release is due" in evidence.report(_data(cal=[_cal("2026-12-15 11:37", "CPI m/m")]), NOW).facts
    assert "CPI m/m" in evidence.report(_data(cal=[_cal("2026-12-15 11:36", "CPI m/m")]), NOW).facts
def test_an_unreadable_calendar_is_said_in_words_not_as_none_due():
    rep = evidence.report(_data(cal=None), NOW)
    assert "could not be read" in rep.facts and "No high-impact" not in rep.facts

def test_the_cut_points_are_r50s():
    import gold_briefing
    assert evidence.THIRD_CUTS == gold_briefing.TERCILE_CUTS == (1.206, 1.480)
@pytest.mark.parametrize("range_pct,third", [(1.205, "low"), (1.206, "middle"), (1.480, "middle"), (1.481, "high")])
def test_the_volatility_third_and_its_boundaries(range_pct, third):
    assert evidence.volatility_third(_flat_bars(close=1000.0, day_range=range_pct * 10))[0] == third
def test_no_candles_is_no_data_and_the_reminders_still_show():
    rep = evidence.report(_data(bars=None, bars_problem="request timed out"), NOW)
    assert rep.status == R.NO_DATA and "request timed out" in rep.note and "(R49)" in rep.facts
def test_it_never_gives_a_lean_or_a_direction_word():
    rep = evidence.report(_data(), NOW)
    assert rep.lean == "" and rep.rule_id == "EVIDENCE_FACTS_v1"
    assert not re.search(r"\b(buy|sell|long|short)\b", rep.facts, re.I)
    assert not BANNED.search(rep.facts) and not BANNED_RAW.search(rep.facts)
```

- [ ] **Step 2: Run**: fails at import. **Step 3:** implement, copying each reminder's figures from its finding's row. **Step 4:** run: pass. **Step 5:** full suite, commit as "Information desks: the evidence desk (facts only)".

### Task 9: The page

**Files:** Modify `desks/report.py`, `tests/test_desks_report.py`

**Interfaces — Produces:**

```python
NAMES = {"rates": "RATES", "dollar": "DOLLAR", "positioning": "POSITIONING",
         "chart": "CHART", "news": "NEWS", "evidence": "EVIDENCE"}
CLOSING = ("These leans are untested rule outputs, one from each desk. They are not a "
           "recommendation, and nothing has validated them.")
def render_page(rows: List[Dict[str, str]]) -> str      # rows: one day's ledger rows
def write_page(text: str, path: str = PAGE) -> None     # makes the folder; plain open is fine here: the page is not a ledger
```

What the owner sees:

```
GOLD INFORMATION DESKS — Mon 14 Dec 2026 3:36 AM PT
Gold when this was written: $3,726.25

RATES — lean: up
  The 10-year real rate was 2.79% on Fri 11 Dec, 0.11 lower than five published days earlier (2.90%). The 2-year rate was 4.74%.
  Why: the real rate fell 0.05 or more.

POSITIONING — NO DATA: this desk could not read its source today.
  request timed out

CHART — STALE: the newest figure is too old to use (Tue 8 Dec).

NEWS — facts only
  ...

These leans are untested rule outputs, one from each desk. They are not a recommendation, and nothing has validated them.
```

The header time is the rows' `run_time_utc` through `to_display`. An empty `gold_price` reads "Gold's price could not be read when this was written." Desks appear in `DESKS` order; a desk with no row that day reads "<NAME> — no report today."

- [ ] **Step 1: Write the failing tests** (append):

```python
def _rows(**override):
    reps = [R.DeskReport("rates", "RATES_v1", R.OK, R.UP, "Rates facts.", "Rates reason.", "2026-12-11", "s"),
            R.DeskReport("dollar", "DOLLAR_v1", R.OK, R.NO_VIEW, "Dollar facts.", "Dollar reason.", "2026-12-11", "s"),
            R.no_data("positioning", "POSITIONING_v1", "s", "request timed out"),
            R.DeskReport("chart", "CHART_v1", R.STALE, "", "Chart facts.", "", "2026-12-08", "s"),
            R.DeskReport("news", "NEWS_FACTS_v1", R.OK, "", "News facts.", "", "2026-12-10", "s"),
            R.DeskReport("evidence", "EVIDENCE_FACTS_v1", R.OK, "", "Evidence facts.", "", "2026-12-11", "s")]
    return [R.to_row(r, T, override.get("price", 3726.25)) for r in reps]

def test_the_page_passes_the_plain_english_floor():
    page = R.render_page(_rows())
    assert not BANNED.search(page) and not BANNED_RAW.search(page)
    for hidden in ("RATES_v1", "DOLLAR_v1", "POSITIONING_v1", "CHART_v1", "FACTS", "XAU", "USD"):
        assert hidden not in page
def test_the_page_shows_the_run_time_in_twelve_hour_pt_and_the_price():
    page = R.render_page(_rows())
    assert "3:36 AM PT" in page and "$3,726.25" in page
def test_a_failed_desk_reads_as_failed_and_never_as_no_view():
    page = R.render_page(_rows())
    block = page.split("POSITIONING")[1].split("CHART")[0]
    assert "NO DATA" in block and "request timed out" in block and "no view" not in block and "lean" not in block
    stale = page.split("CHART")[1].split("NEWS")[0]
    assert "STALE" in stale and "lean" not in stale
def test_no_view_is_shown_only_for_a_desk_that_looked():
    assert "DOLLAR — lean: no view" in R.render_page(_rows())
def test_fact_desks_say_facts_only_and_the_page_ends_with_the_warning():
    page = R.render_page(_rows())
    assert "NEWS — facts only" in page and page.rstrip().endswith(R.CLOSING)
def test_a_missing_price_is_said_in_words():
    assert "could not be read" in R.render_page(_rows(price=None))
def test_a_desk_with_no_row_is_named():
    assert "EVIDENCE — no report today" in R.render_page(_rows()[:5])
def test_write_page_makes_its_folder(tmp_path):
    p = tmp_path / "logs" / "desks" / "latest.txt"; R.write_page("x\n", str(p)); assert p.read_text() == "x\n"
```

- [ ] **Step 2: Run** `pytest tests/test_desks_report.py -q`: the new tests fail, `no attribute 'render_page'`. **Step 3:** implement. **Step 4:** run: all pass. **Step 5:** full suite, commit as "Information desks: the plain-English page".

### Task 10: The runner and its command line

**Files:** Create `desks/runner.py`, `scripts/run_desks.py`, `tests/test_desks_runner.py`

**Interfaces:**
- Consumes: every desk module's `DESK`, `RULE_ID`, `SOURCE`, `fetch`, `report`; `report.write_reports`, `rows_for`, `read_ledger`, `render_page`, `write_page`; `sources.gold_price_now`; `market_basics._market_status`.
- Produces:

```python
DESK_MODULES = (rates, dollar, positioning, chart, news, evidence)
DUE, CUTOFF = (3, 35), (14, 0)                # PT
RAN, CLOSED, ALREADY = 0, 3, 4                # run_once's return codes
def is_due(now: datetime, ledger: str = LEDGER) -> Tuple[bool, str]
def collect(now: datetime) -> List[DeskReport]
def run_once(now: datetime, ledger: str = LEDGER, page: str = PAGE, out=print) -> int
```

`collect` calls each module's `fetch` then `report` inside one `try`; any exception becomes `no_data(mod.DESK, mod.RULE_ID, mod.SOURCE, f"{type(e).__name__}: {e}")`. It always returns six reports in `DESKS` order. Gold is **open for the desks** when `market_basics._market_status(_now=now)["open"]` is true and `market_basics.is_trading_day(pt_date(now))` is true (so a run by hand on a Sunday evening, when the market has reopened, writes nothing: the ledger holds weekday sets only). `is_due`: false with a reason when gold is not open for the desks, outside 3:35 AM–2:00 PM PT, or today already has rows. `run_once`: gold not open for the desks → prints "Gold's market is closed: no desk reports today." and returns 3, writing nothing; today already has rows → prints the page from those rows, returns 4; otherwise `collect`, `gold_price_now()` (an exception counts as `None`), `write_reports` (a `False` here means another run wrote first: print the page from the ledger, return 4), then the page is written and printed, return 0. A failure writing the page prints "page not written: …" and still returns 0: the rows are the evidence.

`scripts/run_desks.py` (first docstring line: "run_desks.py — runs the six information desks once and writes the day's reports."): commands `due` (exit 0 due, 10 not due, printing the reason) and `run` (exit code from `run_once`); Task 12 adds `report`. `INTEL_NOW` (ISO 8601 with an offset) sets the clock for the wrapper tests only. It puts the project root on `sys.path` the way `scripts/briefing_catchup.py` does.

- [ ] **Step 1: Write the failing tests** (every test patches each module's `fetch`; none reaches the network):

```python
MON = datetime(2026, 12, 14, 11, 36, tzinfo=timezone.utc)          # 3:36 AM PT, gold open

def _stub(monkeypatch, failing=()):
    for mod in runner.DESK_MODULES:
        if mod.DESK in failing:
            monkeypatch.setattr(mod, "fetch", lambda now: (_ for _ in ()).throw(RuntimeError("boom")))
        else:
            monkeypatch.setattr(mod, "fetch", lambda now: "data")
            lean = R.UP if mod.DESK in R.LEAN_DESKS else ""
            monkeypatch.setattr(mod, "report", lambda d, now, m=mod, l=lean:
                                R.DeskReport(m.DESK, m.RULE_ID, R.OK, l, "Facts.", "Why.", "2026-12-11", m.SOURCE))
    monkeypatch.setattr(S, "gold_price_now", lambda: 3726.25)

def test_a_run_writes_six_rows_in_desk_order(tmp_path, monkeypatch):
    _stub(monkeypatch); out = []
    assert runner.run_once(MON, out=out.append) == runner.RAN
    rows = R.read_ledger()
    assert [r["desk"] for r in rows] == list(R.DESKS)
    assert {r["run_time_utc"] for r in rows} == {"2026-12-14T11:36:00Z"} and {r["gold_price"] for r in rows} == {"3726.25"}
    assert (tmp_path / "logs" / "desks" / "latest.txt").read_text().strip() == "\n".join(out).strip()

def test_one_desk_raising_still_yields_six_rows(monkeypatch):
    _stub(monkeypatch, failing=("dollar",)); runner.run_once(MON, out=lambda s: None)
    rows = {r["desk"]: r for r in R.read_ledger()}
    assert len(rows) == 6 and rows["dollar"]["status"] == R.NO_DATA and rows["dollar"]["lean"] == ""
    assert "boom" in rows["dollar"]["note"] and rows["rates"]["status"] == R.OK

def test_a_second_run_the_same_day_prints_the_page_and_writes_nothing(monkeypatch):
    _stub(monkeypatch); runner.run_once(MON, out=lambda s: None)
    out = []
    assert runner.run_once(MON + timedelta(hours=3), out=out.append) == runner.ALREADY
    assert len(R.read_ledger()) == 6 and "3:36 AM PT" in "\n".join(out)

def test_two_overlapping_runs_leave_six_rows(monkeypatch):          # Review Focus 3
    _stub(monkeypatch)
    real = runner.collect
    def racing(now):                       # another run writes while this one is fetching
        reports = real(now); R.write_reports(reports, now, 1.0); return reports
    monkeypatch.setattr(runner, "collect", racing)
    assert runner.run_once(MON, out=lambda s: None) == runner.ALREADY
    assert len(R.read_ledger()) == 6

def test_nothing_is_written_when_gold_is_closed(tmp_path, monkeypatch):
    _stub(monkeypatch)
    sat = datetime(2026, 12, 12, 11, 36, tzinfo=timezone.utc)
    assert runner.run_once(sat, out=lambda s: None) == runner.CLOSED
    assert not os.path.exists(R.LEDGER) and not (tmp_path / "logs").exists()

def test_a_sunday_evening_run_writes_nothing_though_the_market_has_reopened(monkeypatch):
    _stub(monkeypatch)
    sun = datetime(2026, 12, 14, 2, 0, tzinfo=timezone.utc)          # Sun 13 Dec 6:00 PM PT
    assert runner.run_once(sun, out=lambda s: None) == runner.CLOSED and not os.path.exists(R.LEDGER)

def test_a_price_that_cannot_be_read_leaves_the_column_empty(monkeypatch):
    _stub(monkeypatch); monkeypatch.setattr(S, "gold_price_now", lambda: None)
    runner.run_once(MON, out=lambda s: None)
    assert {r["gold_price"] for r in R.read_ledger()} == {""}

@pytest.mark.parametrize("when,due", [
    ("2026-12-14T03:34:00-08:00", False), ("2026-12-14T03:35:00-08:00", True),
    ("2026-12-14T13:59:00-08:00", True), ("2026-12-14T14:00:00-08:00", False),
    ("2026-12-12T05:00:00-08:00", False),           # Saturday
    ("2026-12-25T05:00:00-08:00", False)])          # a closed weekday
def test_the_due_window(when, due):
    assert runner.is_due(datetime.fromisoformat(when))[0] is due
def test_not_due_once_today_has_rows(monkeypatch):
    _stub(monkeypatch); runner.run_once(MON, out=lambda s: None)
    assert runner.is_due(MON + timedelta(minutes=5)) == (False, "already ran today")
    assert runner.is_due(MON + timedelta(days=1))[0] is True

def test_the_desks_never_import_a_study_or_the_briefing():
    for f in glob.glob(os.path.join(ROOT, "desks", "*.py")) + [os.path.join(ROOT, "scripts", "run_desks.py")]:
        src = open(f).read()
        assert not re.search(r"^\s*(from|import)\s+(studies|study_paths|gold_briefing|gold_levels)\b", src, re.M), f
def test_no_desk_file_writes_a_ledger_by_hand():
    for f in glob.glob(os.path.join(ROOT, "desks", "*.py")):
        if os.path.basename(f) != "report.py":
            assert not re.search(r"open\([^)]*[\"'][wa]\+?[\"']", open(f).read()), f
def test_the_command_line_exit_codes(tmp_path): ...
    # subprocess: python scripts/run_desks.py due with INTEL_NOW=2026-12-14T03:34:00-08:00 -> exit 10;
    # with 03:35 -> exit 0; `run` with INTEL_NOW on Saturday -> exit 3 and no desk_reports.csv in cwd.
    # (cwd is tmp_path; PYTHONPATH is the project; none of the three reaches a source.)
```

- [ ] **Step 2: Run** `pytest tests/test_desks_runner.py -q`: fails at import. **Step 3:** implement both files. **Step 4:** run: pass. **Step 5:** full suite (`tests/test_plain_file_descriptions.py` now covers `scripts/run_desks.py`), commit the three files as "Information desks: the runner and its command line".

### Task 11: The schedule

**Files:**
- Create: `scripts/scheduled_desks.sh`, `scripts/launchd/com.quis.intelligence.desks.plist`, `tests/test_desks_wrapper.py`
- Modify: `scripts/launchd/uninstall.sh` (add `com.quis.intelligence.desks`), `scripts/launchd/install.sh` (the closing schedule sentence names the desks: "desks check every 5 minutes and run once a day from 3:35 AM PT")

**The wrapper, in order** (bash 3.2; always exits 0; sources neither `notify.sh` nor `live_guard.sh`):
1. `PROJ="${INTEL_PROJ:-/Users/quis/Intelligence Framework}"`, `cd`, activate the venv, `mkdir -p logs`, load `.env` unless `INTEL_NO_ENV_FILE` is set — the same lines as `scripts/scheduled_release_actuals.sh`.
2. `LOG="logs/desks_$(date +%F).log"`.
3. `python3 scripts/run_desks.py due`; exit 10 → `exit 0` with nothing written. Any exit other than 0 or 10 → log "due check failed (exit N); running anyway" and go on.
4. Branch: if `git -C "$PROJ" rev-parse --is-inside-work-tree` succeeds and the branch is not `main`, log `desks not run: the live checkout is not on main` once a day (skip the line if the log already has it) and `exit 0`. Not a git checkout: go on (a test copy).
5. Network: unless `INTEL_NET_WAIT` is `0`, `python3 scripts/briefing_catchup.py wait-net --seconds "${INTEL_NET_WAIT:-120}"`; a non-zero exit → log its line plus "desks not run: will try again at the next slot" and `exit 0`.
6. `OUT="$(python3 scripts/run_desks.py run 2>&1)"`, then append `===== desks <date '+%Y-%m-%d %H:%M:%S %Z'> =====`, the output and `exit <RC>` to the log.

**The plist** copies `com.quis.intelligence.briefing.plist` with the label `com.quis.intelligence.desks`, the script `scripts/scheduled_desks.sh`, the same twelve 5-minute `StartCalendarInterval` slots, `TZ` `America/Los_Angeles`, `logs/launchd_desks.out` / `.err`, and `RunAtLoad` true.

- [ ] **Step 1: Write the failing tests** in `tests/test_desks_wrapper.py`, built like `tests/test_release_actuals_wrapper.py` (`_project` copies `scripts/` without `launchd`, writes a stub over `scripts/run_desks.py`, makes a git repo on `main`, and puts a recording `osascript` stub first on `PATH`; `_run` sets `INTEL_PROJ`, `INTEL_NO_ENV_FILE=1`, `INTEL_NET_WAIT=0`):

```python
STUB = """
import os, sys
ctl = lambda n, d="": open(n).read().strip() if os.path.exists(n) else d
if sys.argv[1] == "due":
    sys.exit(int(ctl("stub_due_rc", "10")))
open("stub_runs", "a").write("run\\n")
print("GOLD INFORMATION DESKS — stub page")
sys.exit(int(ctl("stub_run_rc", "0")))
"""
def test_not_due_writes_nothing_and_runs_nothing(tmp_path):
    # default stub_due_rc 10: no stub_runs file, logs/ holds no desks_*.log
def test_a_due_run_is_logged_with_its_page_and_exit(tmp_path):
    # stub_due_rc 0: stub_runs has one line; the log has "===== desks ", "stub page" and "exit 0"
def test_the_wrapper_never_notifies(tmp_path):
    # after a due run and after a failing run (stub_run_rc 1): notifications.txt absent or empty
def test_off_main_the_desks_do_not_run_and_say_so_once(tmp_path):
    # git checkout -b other; two wrapper runs with stub_due_rc 0: no stub_runs;
    # the log holds exactly one "desks not run: the live checkout is not on main" line; no notification
def test_a_broken_due_check_runs_anyway(tmp_path):
    # stub_due_rc 1: stub_runs has one line and the log says "due check failed (exit 1); running anyway"
def test_no_network_means_no_run_and_a_logged_retry(tmp_path):
    # INTEL_NET_WAIT=1 with scripts/briefing_catchup.py replaced by a stub exiting 1:
    # no stub_runs; the log has "will try again at the next slot"
def test_the_plist_starts_the_wrapper_every_five_minutes():
    # plistlib: label, ProgramArguments == ["/bin/bash", ".../scripts/scheduled_desks.sh"],
    # 12 slots with minutes 0, 5, ..., 55, TZ America/Los_Angeles
```

- [ ] **Step 2: Run** `pytest tests/test_desks_wrapper.py tests/test_shell_syntax.py -q`: the new file fails (no wrapper, no plist).
- [ ] **Step 3: Write** the wrapper and the plist. Run again: `test_every_launchd_plist_is_uninstallable` now fails, "uninstall.sh omits: ['com.quis.intelligence.desks']".
- [ ] **Step 4: Edit** `uninstall.sh` and `install.sh`. Run again: all pass, including `bash -n` on the new wrapper.
- [ ] **Step 5: Full suite, commit** the five files as "Information desks: the scheduled job (not installed until merge)".

### Task 12: Health

**Files:** Modify `desks/runner.py`, `scripts/run_desks.py` (`report`), `scripts/artifact_freshness.py` (`CADENCES`, the docstring's cadence basis), `scripts/weekly_heartbeat.sh`, `tests/test_desks_runner.py`, `tests/test_artifact_freshness.py`

**Interfaces — Produces:**

```python
# desks/runner.py
LOOKBACK_DAYS = 7
def heartbeat_lines(now: datetime, ledger: str = LEDGER,
                    installed: bool = True, stopped: bool = False) -> List[str]
# scripts/run_desks.py
LABEL = "com.quis.intelligence.desks"
def heartbeat(now: Optional[datetime] = None) -> List[str]     # never raises
```

`run_desks.heartbeat` looks up whether the job is installed (`<LABEL>.plist` in `run_count.agents_dir()`) and stopped (`LABEL in run_count.disabled_labels()`), calls `runner.heartbeat_lines`, and turns any exception into `["desks: DESK CHECK UNAVAILABLE (<error>)"]`. The `report` command prints its lines. (`run_count` lives in `scripts/`, so the lookups stay out of `desks/`.)

`runner.heartbeat_lines`: not installed → `["desks (last 7d): not installed; no runs expected"]`; stopped → `["desks (last 7d): stopped (launchd job disabled); no runs expected"]`. Otherwise the days judged are the trading days (`market_basics.is_trading_day`) among the 7 PT days before today, from the first desk row on. Line 1 lists each day: "all six OK", or the desks that were NO DATA or STALE, or "no run". A desk has **failed** a day when it has no row, or its row is NO DATA or STALE. For every desk that failed on 2 or more judged days, one line `desks: SHORTFALL — <desk> failed on N of M days (no run a, no data b, stale c)`; if all six fail on the same days, one line for "all six desks". No record at all while installed: `desks: SHORTFALL — no desk report has ever been written`.

Heartbeat wiring: in `weekly_heartbeat.sh`'s Python block (which already has `scripts` on its path), after the freshness check, `import run_desks; lines.extend(run_desks.heartbeat())` inside its own `try`, whose `except` appends `desks: DESK CHECK UNAVAILABLE (…)`. Add `|DESK CHECK UNAVAILABLE` to `ATTN` (`SHORTFALL` is already there).

- [ ] **Step 1: Write the failing tests** (append to `tests/test_desks_runner.py`; `_week(plan)` writes rows with `R.write_reports` for Mon 7 – Fri 11 Dec from a `{day: {desk: status}}` plan; `SUN` is Sun 13 Dec 2026 12:30 PM PT; each test calls `runner.heartbeat_lines(SUN)`):

```python
def test_a_clean_week_has_no_shortfall():            # five days, all OK -> one line, no "SHORTFALL"
def test_one_bad_day_is_shown_but_is_not_a_shortfall():   # positioning NO DATA on Tue only
def test_a_desk_failing_on_two_days_is_a_shortfall():
    # positioning NO DATA Tue, STALE Thu -> "SHORTFALL — positioning failed on 2 of 5 days (no run 0, no data 1, stale 1)"
def test_a_missed_day_counts_against_every_desk():   # no rows Wed and Thu -> one "all six desks" SHORTFALL line naming both days
def test_no_view_is_not_a_failure():                 # every lean "no view" all week -> no SHORTFALL
def test_days_before_the_first_record_are_not_judged():   # first rows on Thu -> Mon-Wed not counted
def test_closed_days_are_not_judged():               # a week holding Fri 25 Dec: four days judged
def test_not_installed_expects_nothing():            # installed=False -> "not installed; no runs expected", no SHORTFALL
def test_a_stopped_job_expects_nothing():            # stopped=True
def test_installed_with_no_record_is_a_shortfall():
def test_a_broken_check_reads_unavailable_not_healthy(monkeypatch):
    # runner.heartbeat_lines patched to raise -> run_desks.heartbeat() == ["desks: DESK CHECK UNAVAILABLE (...)"]
def test_the_heartbeat_script_reads_the_desk_lines():
    src = open(os.path.join(ROOT, "scripts", "weekly_heartbeat.sh")).read()
    assert "run_desks.heartbeat()" in src and "DESK CHECK UNAVAILABLE" in src.split("ATTN=")[1].splitlines()[0]
```

and in `tests/test_artifact_freshness.py` change the pinned table to `[("calendar.csv", 192), ("desk_reports.csv", 120)]` with an old → new comment dated 2026-12-14.

- [ ] **Step 2: Run** both files: the new tests fail. **Step 3:** implement `heartbeat_lines`, `heartbeat`, the `report` command, the cadence and the heartbeat edit. **Step 4:** run both files plus `tests/test_live_path_connections.py tests/test_wrapper_behavior.py tests/test_shell_syntax.py`: all pass. If a heartbeat test in `test_wrapper_behavior.py` builds a project copy without `desks/` or `market_basics.py`, the new block's `except` line makes it read NEEDS ATTENTION: copy what is missing into that test's project and say so in the commit.
- [ ] **Step 5: Full suite, commit** as "Information desks: freshness cadence and the weekly health lines".

### Task 13: Protection and the documents

**Files:** Modify `AGENTS.md`, `tests/test_live_path_connections.py`, `tests/test_plain_file_descriptions.py` (FOLDERS gains `"desks"`), `README.md`, `scripts/README.md`, `docs/capability_inventory.md`

- [ ] **Step 1: The protection test, red first.** In `tests/test_live_path_connections.py`: add `DESK_FILES = sorted("desks/" + f for f in os.listdir(os.path.join(_ROOT, "desks")) if f.endswith(".py"))`; extend `LIVE_CORE` with `DESK_FILES + ["scripts/run_desks.py"]`; make `_agents_protected_block()` return the root-level names (a `.py` name not preceded by `/`), plus `DESK_FILES` when the block names `desks/`, plus every `scripts/<name>.py` the block names. Add `test_the_desks_folder_is_in_the_protected_block` (the block contains `desks/` and `scripts/run_desks.py`). Run the file: the two list tests fail because AGENTS.md does not name the folder yet.
- [ ] **Step 2: Edit AGENTS.md.** (a) Add to the PROTECTED code block one line: `desks/                   scripts/run_desks.py`. (b) In the History paragraph: "`desks/` and `scripts/run_desks.py` added 2026-12-14 per docs/specs/information_desks_design.md §10.6: the six information desks and their frozen lean rules. A lean rule is never edited; a change is a new rule id." (c) Data ledgers sentence: add `desk_reports.csv`. (d) Live entry points: "launchd runs five jobs" and a `desks` bullet (`scripts/scheduled_desks.sh` → `scripts/run_desks.py`, once each weekday morning from 3:35 AM PT, 5-minute catch-up slots, no notification). (e) FREE ZONE: no change.
- [ ] **Step 3: Run** `pytest tests/test_live_path_connections.py -q`. Expected: the list tests pass. `test_no_unallowlisted_function_orphans` and the two artifact tests now scan the desks: fix any orphan by wiring it or making it private (a leading underscore), never by allowlisting a function nothing calls; every artifact literal must already be inventoried (`desk_reports.csv` by its cadence, `calendar.csv`, `release_actuals_log.csv`).
- [ ] **Step 4: Plain descriptions.** Add `"desks"` to FOLDERS in `tests/test_plain_file_descriptions.py`; run it; give any desk file whose first docstring line fails a plain five-word description.
- [ ] **Step 5: The other documents.** `README.md`: the folder table gains `desks/`, the module list gains the desks and the ledger. `scripts/README.md`: entries for `run_desks.py` and `scheduled_desks.sh`, and `desk_reports.csv` in the backup line. `docs/capability_inventory.md`, "What moves gold": real rates, dollar and positioning become "HAVE (2026-12-14), a daily desk report with an untested lean rule; not graded yet"; Fed expectations and buying stay MISSING; add a row "The information desks" pointing to the design.
- [ ] **Step 6: Full suite, commit** the six files as "Information desks: protected list, live entry points and the documents".

### Task 14: Verification and the record

**Files:** Modify `validation_log.md` (append only)

- [ ] **Step 1: Mutation checks.** For each row: stage everything, apply the exact one-line swap, confirm `git diff --numstat` shows 1 added 1 deleted for that file, run the named test file with `PYTHONDONTWRITEBYTECODE=1`, confirm at least one test fails, restore with `git checkout -- <file>`, clear every `__pycache__`, re-run: pass. A mutant that survives is a missing test: write it, red then green, and repeat.

| # | File | Swap | Must fail |
|---|---|---|---|
| M1 | `desks/rates.py` | threshold 0.05 → 0.06 | `test_desks_rates.py` |
| M2 | `desks/rates.py` | up and down exchanged | `test_desks_rates.py` |
| M3 | `desks/rates.py` | look-back 5 → 4 | `test_desks_rates.py` |
| M4 | `desks/dollar.py` | threshold 0.5 → 0.51 | `test_desks_dollar.py` |
| M5 | `desks/dollar.py` | the euro's sign −1 → +1 | `test_desks_dollar.py` |
| M6 | `desks/dollar.py` | up and down exchanged | `test_desks_dollar.py` |
| M7 | `desks/positioning.py` | threshold 1.0 → 1.01 | `test_desks_positioning.py` |
| M8 | `desks/positioning.py` | long − short → long + short | `test_desks_positioning.py` |
| M9 | `desks/chart.py` | look-back 65 → 64 | `test_desks_chart.py` |
| M10 | `desks/chart.py` | up and down exchanged | `test_desks_chart.py` |
| M11 | `desks/report.py` | `is_stale`: `>` → `>=` | `test_desks_report.py` |
| M12 | `desks/report.py` | remove the once-a-day refusal in `write_reports` | `test_desks_report.py` |
| M13 | `desks/report.py` | remove the "lean only on OK" check | `test_desks_report.py` |
| M14 | `desks/runner.py` | remove the per-desk `try` in `collect` | `test_desks_runner.py` |
| M15 | `desks/evidence.py` | cut point 1.206 → 1.200 | `test_desks_evidence.py` |
| M16 | `scripts/scheduled_desks.sh` | remove the branch check | `test_desks_wrapper.py` |

- [ ] **Step 2: The three live-source tests.** `pytest -m integration tests/test_desks_sources.py -q` with the `.env` credentials exported for that command only. Expected: 3 passed. Record the output.
- [ ] **Step 3: Gate 2.** From a temp directory: `"/Users/quis/Intelligence Framework/venv/bin/python" "/Users/quis/Intelligence Framework/scripts/reality_run.py" script scripts/run_desks.py run --code "/Users/quis/wt-information-desks/Intelligence Framework"`. Read the output, not the exit code. Expected: the page with six desk blocks carrying real figures; the kept temp directory's `desk_reports.csv` has a header and six rows; "project files: UNCHANGED (verified by hash)". On a weekend the run prints the market-closed line and writes nothing: then run it on the next trading day, and until then the build is not verified. Check the page's rates and positioning figures by hand against the sources' own pages.
- [ ] **Step 4: Positive control for "unchanged".** Run the same command a second time in the same hour and confirm the first run's temp ledger had six rows while the project's own folder still has no `desk_reports.csv` (`ls` plus the tool's hash line).
- [ ] **Step 5: Full suite**; record the summary line.
- [ ] **Step 6: Append to `validation_log.md`** a dated entry: what was built, the suite count, the mutation table's results, the Gate 2 page, every ruling made during the build, and under PENDING LIVE CONFIRMATION: "the first scheduled desks run after install writes six rows before that morning's briefing" and "the Sunday heartbeat shows the desks line". Label each claim VERIFIED / OBSERVED / INFERRED / PENDING.
- [ ] **Step 7: Full suite again** (the log changed), commit `validation_log.md` as "validation_log: the information desks build recorded".
- [ ] **Step 8: Independent review** of the whole branch (`git diff main...HEAD`), then the report to the owner: files touched, diffstat, tests, the REALITY GATE section with the real page, rulings, and what waits for the owner: merge, push, and running `scripts/launchd/install.sh` on the live checkout after merge (the job does not exist until then).

---

## After merge (owner's go-ahead needed for each)

1. Merge to `main` with `--no-ff`, run the full suite on `main` before pushing (a worktree lacks the live checkout's gitignored files).
2. Push `main`.
3. Run `scripts/launchd/install.sh` to load the fifth job. Until this is done nothing runs, and the Sunday heartbeat reads "desks: not installed; no runs expected" while the freshness check reads `STALE: desk_reports.csv — MISSING`. Install on the day of merge.
4. Rebuild the skills (`foundation/build_skill.sh`) only if `foundation/` changed. This plan does not change it.
