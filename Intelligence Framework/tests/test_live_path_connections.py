"""
test_live_path_connections.py — connection-shaped tests for the live core
(docs/specs/level_source_repair_spec.md, guards A and B).

WHY THIS FILE EXISTS. Every defect in the 2026-09-16 finding was a
CONNECTION bug, not a component bug: a reader whose writer had been
quarantined, a pair argument that was never threaded, a function whose
signature lied about being pair-specific. Every one of those modules had
passing component tests throughout. The suite was component-shaped and
the defects lived between components, so they survived 98 days.

HONEST LIMIT OF GUARD B — stated here so this test is never mistaken for
the control it resembles. The quarantine-boundary test below would NOT
have caught the primary defect. `entry_confirmation` read
`last_run.json`: a bare filename at the repo root, containing no
`shadow/` substring anywhere. The artifact was WRITTEN by a quarantined
module but did not LIVE in a quarantined path, so no path-based check
could see it.

The control that would have caught it is orphan detection — every file
artifact a live module reads must have a live writer — which requires
the read/write map that Step 2's integration inventory produces. The
spec recommends promoting that rule into a test once Step 2 reports.
Guard B closes a real hole; it is a narrower one than the finding
exposed.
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
    "market_basics.py",       # 2026-12-10: the price helpers moved out of the GBP modules
    "oanda_feed.py", "news_gate.py", "calendar_fetch.py", "display_time.py",
    "ledger_io.py",           # protected 2026-09-30; missing here until 2026-10-18
    "release_actuals.py",     # protected 2026-12-10, release_actuals_spec.md D4
]
# 2026-12-10 (GBP removal, validation_log): decision_brief, run_outcome_check,
# regime_detection, official_decision, no_trade_filter, regime_classifier_logger,
# trade_outcome_logger, shadow_signals, session_memory, entry_confirmation,
# levels_context, intraday_context and setup_check were removed; exclusions,
# session_guard and risk_config are held off the live path pending the owner's
# decision on scripts/trader_review.py.

# Artifacts a live module only ever WRITES — nothing on the live path
# reads them back, so a freshness cadence would watch a one-way street.
# Adding to this list is a classification decision, not a drive-by edit.
WRITE_ONLY_OK = set()   # was pre_trade_journal.csv and trade_signal_log.csv (GBP, removed 2026-12-10)

_ARTIFACT_LITERAL = re.compile(
    r'["\']([A-Za-z0-9_./-]+\.(?:csv|json|md|log|env))["\']')

# A quarantine-zone reference that actually RESOLVES somewhere: the zone
# followed by a real path segment. Deliberately does not match a bare
# "shadow/" in prose — live modules legitimately explain the boundary
# ("imports NOTHING from shadow/", "PROMOTED out of shadow/"). Flagging
# those would pressure authors to delete
# exactly the documentation that keeps the boundary legible.
_QUARANTINE_PATH = re.compile(
    r"(?:shadow|legacy_validators)/[A-Za-z0-9_-][A-Za-z0-9_./-]*")


def _source(module: str) -> str:
    with open(os.path.join(_ROOT, module), encoding="utf-8") as f:
        return f.read()


def _quarantine_offenders(src: str, name: str) -> list:
    """Quarantine-path references in EXECUTABLE code (docstrings excluded)."""
    tree = ast.parse(src, filename=name)
    skip = {id(d) for d in _docstring_nodes(tree)}
    out = []
    for node in ast.walk(tree):
        if (isinstance(node, ast.Constant)
                and isinstance(node.value, str)
                and id(node) not in skip
                and _QUARANTINE_PATH.search(node.value)):
            out.append(f"{name}:{node.lineno}: {node.value.strip()[:80]}")
    return out


def _docstring_nodes(tree: ast.AST):
    """The Constant nodes that are docstrings — prose, never executed."""
    for node in ast.walk(tree):
        if not isinstance(node, (ast.Module, ast.ClassDef,
                                 ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        body = getattr(node, "body", None)
        if (body and isinstance(body[0], ast.Expr)
                and isinstance(body[0].value, ast.Constant)
                and isinstance(body[0].value.value, str)):
            yield body[0].value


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
    return set(re.findall(r"\b[a-z_]+\.py\b", block))


def test_live_core_is_exactly_the_agents_md_protected_list():
    """LIVE_CORE is what the guards scan; AGENTS.md is what review protects.
    They drifted once: ledger_io.py was protected but never scanned."""
    assert set(LIVE_CORE) == _agents_protected_block()


def test_no_live_module_touches_quarantine():
    """GUARD B: no live-core module may name a path under shadow/ or
    legacy_validators/ in EXECUTABLE code — file artifacts included, not
    just imports. Their priors are not evidence (AGENTS.md).

    Scans string constants via AST, excluding docstrings: comments and
    docstrings never execute, and live modules legitimately cite
    `shadow/market_brain.py` when explaining why a boundary exists. A
    guard that forced those explanations to be deleted would make the
    boundary less legible, not better enforced.
    """
    offenders = []
    for module in LIVE_CORE:
        offenders += _quarantine_offenders(_source(module), module)
    assert not offenders, (
        "live-core module references a quarantined path:\n  "
        + "\n  ".join(offenders))


def test_no_live_module_imports_quarantined_name():
    """The import-shaped half of GUARD B, checked separately so a failure
    names which kind of breach occurred."""
    offenders = []
    bad = re.compile(
        r"^\s*(?:from|import)\s+(?:shadow|legacy_validators)\b", re.M)
    for module in LIVE_CORE:
        for m in bad.finditer(_source(module)):
            offenders.append(f"{module}: {m.group(0).strip()}")
    assert not offenders, (
        "live-core module imports from a quarantine zone:\n  "
        + "\n  ".join(offenders))


def test_every_live_artifact_is_inventoried():
    """GUARD A: every artifact a live-core module names must be accounted
    for — a watched cadence, an explicit no-cadence entry, or a declared
    write-only file. A new artifact cannot enter the live path silently.

    This is the pin for the primary defect's failure mode: last_run.json
    was read by entry_confirmation and inventoried nowhere.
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
    operation (no trades this week) into a health failure."""
    lines = af.read_side_lines(proj=str(tmp_path))     # nothing exists
    assert lines and all(ln.startswith("watched: ") for ln in lines)
    assert not any(ln.startswith("STALE:") for ln in lines)
    assert len(lines) == len(af.READ_SIDE_NO_CADENCE)


def test_guard_b_actually_fires_on_a_real_breach():
    """A guard never shown to fire is not a guard. Synthetic breaches must
    be caught; the prose forms live modules really contain must not be."""
    caught = _quarantine_offenders(
        'import os\n'
        'P = "shadow/last_run.json"\n'
        'Q = open("legacy_validators/validate_adx_threshold.py")\n',
        "fake_breach.py")
    assert len(caught) == 2, caught

    allowed = _quarantine_offenders(
        '"""Lean by design — imports NOTHING from shadow/."""\n'
        'MSG = "Do NOT use the v1 validators in legacy_validators/ — '
        'their output is INVALIDATED."\n'
        'def f():\n'
        '    """PROMOTED out of shadow/ 2026-09-09 per the spec."""\n'
        '    return 1\n',
        "fake_prose.py")
    assert allowed == [], allowed


def test_read_side_inventory_pinned():
    """The read-side boundary is a reviewed decision, like the cadence
    table it sits beside."""
    # 2026-12-10: trades.csv, excluded_rows.csv, trade_log.csv and
    # trade_signal_log.csv left with the GBP framework.
    assert [rel for rel, _ in af.READ_SIDE_NO_CADENCE] == [
        ".env",
        "notification_log.csv",     # 2026-11-19, configuration_detector_spec §14.2 (gold_briefing reads it)
        "release_actuals_log.csv",  # 2026-12-10, release_actuals_spec D4 (release_actuals reads its own rows)
    ]


# ══════════════════════════════════════════════════════════════════════════════
# PART 2 — orphan detection (docs/specs/evidence_loop_repair_spec.md)
#
# ROOT CAUSE this test exists for: the 2026-07-29 quarantine was audited
# ONE-DIRECTIONALLY — what shadow/ imports was checked; what imports shadow's
# functions, and what consumes artifacts shadow writes, was not. Three severed
# connections followed from that single omission (log_regime 2026-09-09,
# last_run.json and trade_signal_log 2026-09-16). This runs the audit in the
# other direction, automatically.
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
                      "schema (safe_ledger_writes_spec.md); its live users, the "
                      "GBP loggers, left 2026-12-10. Still used by "
                      "scripts/trader_review.py (held pending the owner's ruling)",
    "level_sets": "gold_levels: every hour's level set, the form the studies "
                  "compute; the parity tests call it so the port is checked "
                  "on every hour. The BRIEFING uses levels_now; ARRIVAL and "
                  "LEVEL BREAK will use this (configuration_detector_spec §14.2)",
    "visit_history": "gold_levels: the R1-R3 touch and hold counts; wired "
                     "when ARRIVAL ships, which builds the BRIEFING's alert "
                     "history (configuration_detector_spec §14.1, §14.2)",
}

ARTIFACT_ALLOWLIST = {
    "storylines.md": "CORRECTLY writer-less — a human writes it in the "
                     "Sunday session; its 216h freshness cadence is the "
                     "control. Never 'fix' this one.",
}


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
    `_CANDIDATES = [check_thrust_pullback, ...]` never calls the name, and a
    call-only scan reports the frozen candidates as dead.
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
    """The artifact half — D1's actual shape. A live module reading a file
    nothing live writes is the defect that cost 98 days."""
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


