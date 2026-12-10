# SPEC: news_gate.py, the calendar coverage rule

> **Rewritten 2026-12-10 (owner ruling: the repo is gold only).** Until that
> date this file was the review record of the pre-news stand-down gate for
> the old two-pair framework (team approved 2026-07-29, commit f10611f). That
> gate and its callers were removed with the rest of that framework; the
> original record is in git history at f10611f. What remains of
> `news_gate.py` is `covered_through`, and this file now carries the rule it
> implements. The rule below comes from the coverage item of
> the 2026-09-30 decision-logic spec (item D5, commit 549d299; that spec was
> deleted on 2026-12-10). It is restated without the gate; the coverage
> rule itself is unchanged.

## The rule: what a weekly calendar covers

- The calendar is ForexFactory's weekly feed, a Sunday-to-Saturday week in
  US Eastern time (`calendar_fetch.py`).
- A calendar covers through **23:59:59 US Eastern on the Saturday on or
  after its newest event** (`news_gate.covered_through`, returning naive UTC).
- When today is past that date, the calendar does not cover today. A reader
  must then say the calendar is out of date, never claim an all-clear it
  cannot see. A last-week file is stale on Monday even though its newest
  event is under 7 days old.

## Who uses it

`calendar_fetch.py` (it drops context rows dated past the feed's own week)
and `scripts/week_ahead.py` (the gold week-ahead plan's calendar coverage).
Tests: `tests/test_news_gate.py`.
