# Gold Weekly

Two pages a week on gold, at the owner's request (Sun 20 Dec 2026): an
**outlook** each Sunday before the open, and a **debrief** after the week's
close (Thursday's close when Friday is a holiday). The aim: more precise entries
and exits every week, every trade at 3 to 1 or better. Design:
`docs/specs/gold_weekly_design.md`.

**The book (one link):** artifact "Gold Weekly",
https://claude.ai/artifact/2cqMTbr8981k94D7C79MsK (slug
0d19f813-1e7b-4898-801d-63f318101236). It's private to the owner unless they
share it.

## How it's kept

- Each page has a written record here (`<year>-W<week>-outlook.md`,
  `-debrief.md`) and a web page in `site/weeks/` with the same name. The book's
  home page is `site/index.html`.
- A new page is added with `publish_files` in patch mode (the other pages stay
  as they are), and its card is added to `site/index.html`.
- A page doesn't change after its week. A correction is a dated line added to it.
- Prices are read through `scripts/reality_run.py`, never from memory.

## Weeks

| Week | Outlook | Debrief |
|---|---|---|
| W52, week of Mon 21 Dec 2026 | [2026-W52-outlook.md](2026-W52-outlook.md) | due after Thu 24 Dec close |
