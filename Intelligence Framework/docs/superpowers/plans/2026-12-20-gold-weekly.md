# Gold Weekly Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Start the Gold Weekly book with the W52 outlook page.

**Architecture:** Markdown record plus a static two-page HTML site in
`gold_weekly/`, published as one artifact from files. No Python, no live-path
code.

**Tech Stack:** HTML/CSS/vanilla JS; `publish_files`; `scripts/reality_run.py`
for every price read.

**Spec:** `docs/specs/gold_weekly_design.md`

## Global Constraints

- Prices are OANDA mid in US dollars, read through `reality_run.py` (project unchanged by hash).
- Times are 12-hour PT; candles are named by when they started.
- Stop: past the next fib by 0.05 of the daily range. Target: 0.02 of the daily range before −0.27. R after a $0.50 spread. Offer only 3 to 1 or better.
- Plain English; every setup labelled tested (with its finding) or judgement.
- Never read sealed gold data 2014-01-01 to 2021-04-26.
- Suite green in a worktree (never the live checkout) before any commit; owner's yes before merge.

## Review Focus

1. A level on the page that differs from the script output: check each price against `fibs_out.txt` / `swings_sun.txt`.
2. A weekday or time wrong in PT: check against the conversion.
3. The page breaks at 400px wide: tables in scroll wrappers.
4. A setup under 3 to 1 shown as tradeable.
5. Dark theme unreadable.

---

### Task 1: W52 outlook record and pages

**Files:**
- Create: `gold_weekly/README.md`, `gold_weekly/2026-W52-outlook.md`
- Create: `gold_weekly/site/index.html`, `gold_weekly/site/weeks/2026-W52-outlook.html`

- [ ] **Step 1:** Write `2026-W52-outlook.md` from the scratch outputs (swings, fib map, live price) and the W52 plan.
- [ ] **Step 2:** Write the two HTML pages from it; each fib price is copied from the script output.
- [ ] **Step 3:** Check every price on the page against the script output by script (Expected: 0 mismatches).
- [ ] **Step 4:** Publish both files with `publish_files` (new artifact "Gold Weekly"); record the link in README.md.
- [ ] **Step 5:** Run the suite in the worktree (Expected: RC 0, no ALERT) and commit the four files plus the spec and this plan.
