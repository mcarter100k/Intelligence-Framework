# Gold Weekly: design (short)

**Approved by the owner, Sun 20 Dec 2026** ("yes that sounds right, start with
tonight's page"), on the design Claude proposed in chat that evening.

## Intent

The owner, Sun 20 Dec 2026: two pages a week on gold. A deep outlook each
Sunday before the open, and a debrief after the week's close. Together they
make the owner "more precise", getting "into the market at the right time"
and knowing "how to exit". Entries should come where "we're hardly losing",
every trade at least 1 to 3 risk to reward, with fibs on the 4-hour, daily and
30-minute and the −0.27 extension for targets. Selective: a few quality setups,
not a trade a day. The goal is $100–300 a week on average, varying week to week.

## Goals

- One place, one link: a "Gold Weekly" book.
- Sunday outlook and Friday debrief (after Thursday's close when Friday is a
  holiday), every week from W52 (week of Mon 21 Dec 2026).
- Debriefs measure precision: how far price went against each entry before it
  worked (against the stop), and how much the move gave after the exit.

## Non-goals

- No automation. Each page is made in a session when the owner asks ("Sunday
  outlook", "Friday debrief"). The prices and the OANDA key live on the Mac.
- No change to any protected file, ledger or frozen rule.
- No real-money sizing advice beyond the dollar arithmetic. AGENTS.md: no
  real-money trade before a code circuit breaker.

## Anti-goals

- A page that dresses judgement up as a tested edge. Every setup says
  "tested" (with its finding) or "judgement".
- A past page that changes after its week. Old pages are frozen; a
  correction is a dated line added to the page, never a rewrite.
- Comparing the owner's goals to other traders (owner, 20 Dec).

## Approaches

1. **One multi-page artifact (chosen).** `index.html` lists the weeks, newest
   first; each outlook or debrief is a page under `weeks/`. One link to keep.
   Published from files with `publish_files` (patch mode adds a page and
   leaves the others untouched).
2. Two separate artifacts a week, plus an index artifact linking them. More
   links, and nothing ties them together except the index. Not chosen.
3. A Claude Doc per week. Editable, but the rest of the gold pages are web
   pages, and the owner asked for artifacts. Not chosen.

The artifact service has no folders, so the book is the folder.

## Where things live

- `gold_weekly/README.md`: what the folder is, and the week list with links.
- `gold_weekly/<YYYY>-W<NN>-outlook.md` and `-debrief.md`: the written record,
  committed before or with the page.
- `gold_weekly/site/index.html` and `gold_weekly/site/weeks/<same name>.html`:
  the pages, published as one artifact.

## Each Sunday outlook carries

1. Last week's one lesson.
2. Top-down direction, monthly to 30-minute, from `markup_swings.py` run
   through `reality_run.py`.
3. Fib maps on the daily, 4-hour and 30-minute legs. Stops and targets follow
   `markups/gold_trade_log.md`: stop past the next fib by 0.05 of the daily
   range; target 0.02 of the daily range before the −0.27 extension; R after a
   $0.50 spread. Only setups of 3 to 1 or better are offered.
4. What cancels the plan.
5. The week's high-impact US news in 12-hour PT.
6. Sizes 0.01–0.03 lot in dollars (1 lot = 100 oz, the broker's contract size
   to be confirmed by the owner).

## Each debrief carries

What gold did; each setup (did it fill, what happened); each logged trade;
entry precision; exit; dollars against the $100–300 goal; one lesson and at
most one rule change for next week (`markups/README.md` §1).

## Left to the builder

Look and layout. Gold has its own colours.
