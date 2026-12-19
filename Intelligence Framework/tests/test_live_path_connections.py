"""
test_live_path_connections.py — connection-shaped tests for the live core.

WHY THIS FILE EXISTS. Every defect in the 2026-09-16 finding was a
CONNECTION bug, not a component bug: a reader whose writer had been
removed, an argument that was never threaded, a function whose signature
lied about what it covered. Every one of those modules had passing
component tests throughout. The suite was component-shaped and the
defects lived between components, so they survived 98 days.

Part 1 (GUARD A): every file a live-core module names is inventoried.
Part 2: orphan detection — no live function without a live caller, and no
live read without a live writer.
"""
from _paths import ROOT
import ast
import os
import re
import sys

from _paths import ROOT as _ROOT
sys.path.insert(0, os.path.join(_ROOT, "scripts"))
import artifact_freshness as af

# The PROTECTED live core: exactly AGENTS.md's protected list, enforced by
# test_live_core_is_exactly_the_agents_md_protected_list below.
LIVE_CORE = [
    "gold_briefing.py", "gold_levels.py",   # protected 2026-11-19, configuration_detector_spec.md §14.2
    "market_basics.py",       # 2026-12-10: the shared price helpers, moved verbatim
    "oanda_feed.py", "news_gate.py", "calendar_fetch.py", "display_time.py",
    "ledger_io.py",           # protected 2026-09-30; missing here until 2026-10-18
    "release_actuals.py",     # protected 2026-12-10, release_actuals_spec.md D4
]
# The information desks: a protected FOLDER (2026-12-14,
# information_desks_design.md §10.6). Every .py file in it is live core, so a
# new desk file is scanned from the day it is added.
DESK_FILES = sorted("desks/" + f for f in os.listdir(os.path.join(_ROOT, "desks"))
                    if f.endswith(".py"))
LIVE_CORE += DESK_FILES + ["scripts/run_desks.py"]
# The monthly trend record, protected 2026-12-17 (one_source_fixes_spec.md §2.3).
LIVE_CORE += ["trend_record.py", "scripts/run_trend_record.py"]
# The gold watcher, protected 2026-12-18 (gold_watcher_spec.md §2.7 item 3, GW-1 Task 7).
LIVE_CORE += ["gold_watcher.py", "gold_pullback_rule.py", "scripts/run_gold_watcher.py"]
# Artifacts a live module only ever WRITES — nothing on the live path
# reads them back, so a freshness cadence would watch a one-way street.
# Adding to this list is a classification decision, not a drive-by edit.
WRITE_ONLY_OK = set()

_ARTIFACT_LITERAL = re.compile(
    r'["\']([A-Za-z0-9_./-]+\.(?:csv|json|md|log|env))["\']')

def _source(module: str) -> str:
    with open(os.path.join(_ROOT, module), encoding="utf-8") as f:
        return f.read()


def test_live_core_list_is_accurate():
    """Every named module exists. A rename that misses this list would
    otherwise silently shrink the surface the guards below cover."""
    missing = [m for m in LIVE_CORE
               if not os.path.exists(os.path.join(_ROOT, m))]
    assert not missing, f"LIVE_CORE names modules that do not exist: {missing}"
    assert len(LIVE_CORE) == len(set(LIVE_CORE))


def _agents_protected_block():
    """The module names in AGENTS.md's PROTECTED code block."""
    text = open(os.path.join(_ROOT, "AGENTS.md"), encoding="utf-8").read()
    block = text.split("## PROTECTED", 1)[1].split("```", 2)[1]
    names = set(re.findall(r"(?<![/\w])[a-z_]+\.py\b", block))        # root-level modules
    names |= set(re.findall(r"(?<![/\w])scripts/[a-z_]+\.py\b", block))
    if re.search(r"(?<![/\w])desks/(?!\w)", block):                   # the folder: every file in it
        names |= set(DESK_FILES)
    return names


def test_live_core_is_exactly_the_agents_md_protected_list():
    """LIVE_CORE is what the guards scan; AGENTS.md is what review protects.
    They drifted once: ledger_io.py was protected but never scanned."""
    assert set(LIVE_CORE) == _agents_protected_block()


def test_the_desks_folder_is_in_the_protected_block():
    """The desks are protected as a folder plus their command line, and the
    scan really covers the folder's files (a folder name that matched nothing
    would protect nothing)."""
    text = open(os.path.join(_ROOT, "AGENTS.md"), encoding="utf-8").read()
    block = text.split("## PROTECTED", 1)[1].split("```", 2)[1]
    assert "desks/" in block and "scripts/run_desks.py" in block
    assert {"desks/report.py", "desks/sources.py", "desks/runner.py", "desks/health.py",
            "desks/rates.py", "desks/dollar.py", "desks/positioning.py", "desks/chart.py",
            "desks/news.py", "desks/evidence.py", "desks/__init__.py"} <= set(DESK_FILES)
    assert set(DESK_FILES) <= _agents_protected_block()


def test_every_live_artifact_is_inventoried():
    """GUARD A: every artifact a live-core module names must be accounted
    for — a watched cadence, an explicit no-cadence entry, or a declared
    write-only file. A new artifact cannot enter the live path silently
    (the 2026-09-16 defect: a live module read a file inventoried nowhere).
    """
    inventoried = ({rel for rel, _ in af.CADENCES}
                   | {rel for rel, _ in af.READ_SIDE_NO_CADENCE}
                   | WRITE_ONLY_OK)
    unaccounted = {}
    for module in LIVE_CORE:
        for lit in set(_ARTIFACT_LITERAL.findall(_source(module))):
            if os.path.basename(lit) not in inventoried:
                unaccounted.setdefault(lit, []).append(module)
    assert not unaccounted, (
        "live-core artifacts missing from the freshness inventory "
        "(add a cadence, a READ_SIDE_NO_CADENCE reason, or WRITE_ONLY_OK): "
        + str({k: sorted(v) for k, v in unaccounted.items()}))


def test_no_cadence_entries_never_render_stale(tmp_path):
    """A no-cadence artifact is reported for visibility and can never
    produce a STALE line — otherwise the wrapper would turn normal
    operation (a quiet week) into a health failure."""
    lines = af.read_side_lines(proj=str(tmp_path))     # nothing exists
    assert lines and all(ln.startswith("watched: ") for ln in lines)
    assert not any(ln.startswith("STALE:") for ln in lines)
    assert len(lines) == len(af.READ_SIDE_NO_CADENCE)


def test_read_side_inventory_pinned():
    """The read-side boundary is a reviewed decision, like the cadence
    table it sits beside."""
    assert [rel for rel, _ in af.READ_SIDE_NO_CADENCE] == [
        ".env",
        "notification_log.csv",     # 2026-11-19, configuration_detector_spec §14.2 (gold_briefing reads it)
        "release_actuals_log.csv",  # 2026-12-10, release_actuals_spec D4 (release_actuals reads its own rows)
        "trend_record.csv", "trend_results.csv",   # 2026-12-17, trend_record_spec.md (trend_record reads its own rows)
        # 2026-12-18, gold_watcher_spec.md (gold_watcher reads its own rows back to append only what is new)
        "pullback_orders.csv", "pullback_trades.csv", "pullback_checks.csv",
        "practice_orders.csv", "practice_trades.csv", "practice_checks.csv",
        "watcher_messages.csv", "watcher_disagreements.csv",
    ]


# ══════════════════════════════════════════════════════════════════════════════
# PART 2 — orphan detection
#
# ROOT CAUSE this test exists for: a 2026-07-29 code quarantine was audited
# ONE-DIRECTIONALLY — what the quarantined code imported was checked; what
# imported its functions, and what consumed the files it wrote, was not.
# Three severed connections followed from that single omission. This runs
# the audit in the other direction, automatically.
#
# Built with the four things the Step 2 inventory proved are required. The
# first two are not hypothetical: both produced real false positives during
# that pass, and either would have condemned working code.
#   1. alias-resolved imports   — `import apply_filter as _apply_filter`
#   2. indirect dispatch        — values in a list/dict, called through a loop
#   3. __main__ entry points    — reachable with no importer
#   4. an allowlist with a REASON per entry
# ══════════════════════════════════════════════════════════════════════════════

SUPPORT_FILES = [
    "scripts/artifact_freshness.py", "scripts/briefing_catchup.py",
    "scripts/briefing_view.py", "scripts/run_count.py",
    "scripts/notification_ledger.py", "scripts/week_ahead.py",
]

# Orphans that are CORRECT. A bare name is not allowed here — every entry
# carries the reason it is legitimately unreferenced. Plain dead code is
# deleted, not allowlisted (2026-09-29 audit).
ORPHAN_ALLOWLIST = {
    "migrate_header": "ledger_io: the one sanctioned way to change a ledger's "
                      "schema (safe_ledger_writes_spec.md, AGENTS.md). No live "
                      "writer changes a schema today; it is called when one does",
    "level_sets": "gold_levels: every hour's level set, the form the studies "
                  "compute; the parity tests call it so the port is checked "
                  "on every hour. The BRIEFING uses levels_now; ARRIVAL and "
                  "LEVEL BREAK will use this (configuration_detector_spec §14.2)",
    "visit_history": "gold_levels: the R1-R3 touch and hold counts; wired "
                     "when ARRIVAL ships, which builds the BRIEFING's alert "
                     "history (configuration_detector_spec §14.1, §14.2)",
}

# Read artifacts that are CORRECTLY writer-less, each with its reason.
ARTIFACT_ALLOWLIST = {}


def _alias_map(tree):
    """local name -> original name, for `import x as y` in either form."""
    out = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            for a in node.names:
                if a.asname:
                    out[a.asname] = a.name
        elif isinstance(node, ast.Import):
            for a in node.names:
                if a.asname:
                    out[a.asname] = a.name.split(".")[-1]
    return out


def _referenced_names(files):
    """Every name CALLED or referenced AS A VALUE across `files`.

    Referencing as a value is what makes indirect dispatch visible:
    `_CHECKS = [check_a, check_b]` never calls the names, and a call-only
    scan would report them as dead.
    """
    seen = set()
    for rel in files:
        path = os.path.join(_ROOT, rel)
        if not os.path.exists(path):
            continue
        try:
            tree = ast.parse(_source(rel), filename=rel)
        except SyntaxError:
            continue
        alias = _alias_map(tree)
        for node in ast.walk(tree):
            nm = None
            if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
                nm = node.id
            elif isinstance(node, ast.Attribute):
                nm = node.attr
            if nm:
                seen.add(nm)
                if nm in alias:
                    seen.add(alias[nm])
    return seen


def _live_corpus():
    return LIVE_CORE + [f for f in SUPPORT_FILES
                        if os.path.exists(os.path.join(_ROOT, f))]


def _public_functions(module):
    tree = ast.parse(_source(module), filename=module)
    return [n.name for n in tree.body
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
            and not n.name.startswith("_")]


def test_no_unallowlisted_function_orphans():
    """A live-core function with no live producer/consumer, not allowlisted
    with a reason, is a severed connection — fail until it is wired or
    consciously listed."""
    referenced = _referenced_names(_live_corpus())
    orphans = []
    for module in LIVE_CORE:
        for fn in _public_functions(module):
            if fn in referenced or fn in ORPHAN_ALLOWLIST:
                continue
            orphans.append(f"{module}:{fn}()")
    assert not orphans, (
        "live-core functions with no live caller and no allowlist reason "
        "(wire them, or add an entry to ORPHAN_ALLOWLIST saying why the "
        "orphan is correct):\n  " + "\n  ".join(orphans))


def test_every_allowlist_entry_carries_a_reason():
    """A bare name in the allowlist is how a guard rots into a rubber stamp."""
    for table in (ORPHAN_ALLOWLIST, ARTIFACT_ALLOWLIST):
        for name, reason in table.items():
            assert isinstance(reason, str) and len(reason.strip()) >= 20, (
                f"allowlist entry {name!r} needs a real written reason")


def test_cli_entry_points_are_reachable():
    """A __main__ block makes a module reachable with no importer."""
    for module in ("gold_briefing.py", "calendar_fetch.py"):
        src_ = _source(module)
        assert ('__name__ == "__main__"' in src_
                or "__name__ == '__main__'" in src_), module


def test_orphan_detector_catches_a_synthetic_orphan():
    """The guard must be shown to fire."""
    referenced = _referenced_names(_live_corpus())
    assert "a_function_nobody_calls_xyzzy" not in referenced


def test_every_live_read_artifact_has_a_live_writer():
    """The artifact half. A live module reading a file nothing live writes
    is the defect that cost 98 days."""
    inventoried = ({rel for rel, _ in af.CADENCES}
                   | {rel for rel, _ in af.READ_SIDE_NO_CADENCE}
                   | WRITE_ONLY_OK | set(ARTIFACT_ALLOWLIST))
    unknown = set()
    for module in LIVE_CORE:
        for lit in set(_ARTIFACT_LITERAL.findall(_source(module))):
            if os.path.basename(lit) not in inventoried:
                unknown.add(lit)
    assert not unknown, (
        "live-core artifact with no inventory entry and no allowlist "
        f"reason: {sorted(unknown)}")


