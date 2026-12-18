"""
test_ledger_headers.py — header-vs-schema check (team-directed 2026-09-16).

FOURTH MEMBER of the divergence-without-detection family: a connection
between a module and its own file on disk. In 2026-09 a ledger sat TWO
columns behind its writer's schema and
nothing noticed, because nothing compared the ledger's header against the
schema of the module that writes it.

A drifted header is not cosmetic. csv.DictReader keys rows by the ON-DISK
header, so a column the writer believes exists reads back as None for every
historical row, and a reader that assumes the code's schema gets silent
KeyErrors or silent blanks in a tally.

Each logger below owns exactly one ledger. Where the ledger does not exist
yet the check is skipped, not failed — a fresh checkout has no ledgers, and
a guard that fails on a clean clone is a guard someone disables.
"""
from _paths import ROOT
import csv
import importlib
import os
import sys

import pytest

from _paths import ROOT as _ROOT


def _schema(module_name, attr):
    if os.path.join(_ROOT, "scripts") not in sys.path:
        sys.path.insert(0, os.path.join(_ROOT, "scripts"))   # notification_ledger
    mod = importlib.import_module(module_name)       # desks.report is in a package
    return list(getattr(mod, attr))


# (ledger filename, module, attribute holding the schema)
LEDGERS = [
    # docs/specs/notification_ledger_spec.md; the writer lives in scripts/
    ("notification_log.csv",          "notification_ledger",      "FIELDS"),
    # docs/specs/release_actuals_spec.md
    ("release_actuals_log.csv",       "release_actuals",          "FIELDS"),
    # docs/specs/information_desks_design.md
    ("desk_reports.csv",              "desks.report",             "FIELDS"),
    # docs/specs/trend_record_spec.md
    ("trend_record.csv",              "trend_record",             "RECORD_FIELDS"),
    ("trend_results.csv",             "trend_record",             "RESULT_FIELDS"),
    # docs/specs/gold_watcher_spec.md §2.1 (GPF-6 pullback_record_spec.md §2.4); practice files share the schemas
    ("pullback_orders.csv",           "gold_watcher",             "ORDER_FIELDS"),
    ("pullback_trades.csv",           "gold_watcher",             "TRADE_FIELDS"),
    ("pullback_checks.csv",           "gold_watcher",             "CHECK_FIELDS"),
    ("practice_orders.csv",           "gold_watcher",             "ORDER_FIELDS"),
    ("practice_trades.csv",           "gold_watcher",             "TRADE_FIELDS"),
    ("practice_checks.csv",           "gold_watcher",             "CHECK_FIELDS"),
    # docs/specs/gold_watcher_spec.md §2.4 and §2.9 item 5: the watcher's own message log
    ("watcher_messages.csv",          "gold_watcher",             "MESSAGE_FIELDS"),
    # gold_watcher_spec.md §2.1 (GPF-6 §2.3): a revised candle against a written row, logged once (GW-1 Task 7)
    ("watcher_disagreements.csv",     "gold_watcher",             "DISAGREE_FIELDS"),
]


def header_drift(path, expected):
    """The header check itself. None when the file's header equals the
    writer's schema, else a human-readable description of the drift.
    Returns None for a missing or empty file: nothing to compare."""
    if not os.path.exists(path):
        return None
    with open(path, newline="", encoding="utf-8") as f:
        header = next(csv.reader(f), None)
    if header is None or header == expected:
        return None
    return (
        f"{os.path.basename(path)} has drifted from the writer's schema.\n"
        f"  on disk : {header}\n"
        f"  in code : {expected}\n"
        f"  missing from file: {[c for c in expected if c not in header]}\n"
        f"  extra in file    : {[c for c in header if c not in expected]}\n"
        "A drifted header reads back as None for the missing columns on "
        "every historical row. Run the module's additive migration — never "
        "hand-edit the ledger.")


@pytest.mark.parametrize("ledger,module,attr", LEDGERS,
                         ids=[l[0] for l in LEDGERS])
def test_on_disk_header_matches_the_writing_modules_schema(ledger, module,
                                                           attr):
    path = os.path.join(_ROOT, ledger)
    if not os.path.exists(path) or os.path.getsize(path) == 0:
        pytest.skip(f"{ledger} not present or empty — nothing to compare")
    drift = header_drift(path, _schema(module, attr))
    assert drift is None, drift


def test_every_ledger_in_the_repo_is_covered():
    """A new ledger must not be able to appear unwatched. If this fails,
    add the ledger to LEDGERS with the module that writes it — or, if it is
    not a ledger, say so here."""
    not_ledgers = {
        "calendar.csv",     # fetched feed, schema owned by calendar_fetch
    }
    covered = {l[0] for l in LEDGERS} | not_ledgers
    on_disk = {f for f in os.listdir(_ROOT)
               if f.endswith(".csv") and not f.startswith("test")}
    uncovered = on_disk - covered
    assert not uncovered, (
        f"ledger(s) with no header check: {sorted(uncovered)}")


def test_the_check_fires_on_a_drifted_header(tmp_path):
    """The guard must be shown to fire. The real historical case (2026-09-16)
    was a ledger missing two columns its writer had; that ledger is gone
    (2026-12-10), so the same shape is planted in the
    notification ledger's schema. It calls the SAME header_drift() the live
    check uses (the first version rebuilt the comparison inline and passed
    even if the real check was broken, 2026-09-29 audit)."""
    expected = _schema("notification_ledger", "FIELDS")
    dropped = expected[-2:]
    p = tmp_path / "notification_log.csv"
    with open(p, "w", newline="") as f:
        csv.writer(f).writerow(expected[:-2])
    drift = header_drift(str(p), expected)
    assert drift is not None, "the check did not fire on a known drift"
    assert all(c in drift for c in dropped)

    with open(p, "w", newline="") as f:          # and stays quiet when fixed
        csv.writer(f).writerow(expected)
    assert header_drift(str(p), expected) is None


def test_the_notification_writer_creates_its_ledger_with_its_own_schema(tmp_path):
    """M30 on a file the writer itself created: header == FIELDS."""
    import shutil
    shutil.copy(os.path.join(_ROOT, "ledger_io.py"), tmp_path)
    import notification_ledger as nl
    nl.append(str(tmp_path), "BRIEFING", "", "", "x")
    assert header_drift(str(tmp_path / nl.FILE), nl.FIELDS) is None
    with open(tmp_path / nl.FILE) as f:
        assert next(csv.reader(f)) == nl.FIELDS
