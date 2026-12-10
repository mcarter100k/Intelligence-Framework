"""The plain-English floor (AGENTS.md rule 4): rendered output a trader
reads never shows internal jargon. These two patterns are the floor's
definition, moved here verbatim on 2026-12-10 from tests/test_brief_display.py
(the GBP brief's display test, removed with the GBP framework). The gold
BRIEFING and the week-ahead plan are checked against them in
test_gold_briefing.py and test_week_ahead.py. Never weaken them to make
something pass; a change needs the owner's explicit authorization,
documented old -> new here and in its spec."""
import re

BANNED = re.compile(r'\bADX\b|HH/HL|LH/LL|\bpivot\b|ATR ratio')

# Raw snake_case tokens (trending_down, stand_down, …) are internal names and
# must never reach rendered prose (regime_log_restore spec item 4b — the
# 2026-09-10 "trending_down" leak).
BANNED_RAW = re.compile(r'\b[A-Za-z]+_[A-Za-z0-9]+\b')
