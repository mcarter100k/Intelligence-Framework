"""
test_run_count.py — scripts/run_count.py, the launchd helpers the gold
BRIEFING checks share. (Its run counting for the GBP brief and grader jobs
was removed with them on 2026-12-10.)
"""
import os
import sys

from _paths import ROOT as _ROOT
sys.path.insert(0, os.path.join(_ROOT, "scripts"))
import run_count  # noqa: E402


def test_tz_offsets_cover_both_pacific_abbreviations():
    assert run_count.TZ_OFFSETS["PDT"] == -7 and run_count.TZ_OFFSETS["PST"] == -8


def test_parse_disabled_reads_launchctl_output():
    text = ('disabled services = {\n\t\t"com.quis.intelligence.heartbeat" => enabled\n'
            '\t\t"com.quis.intelligence.outcomes" => disabled\n'
            '\t\t"com.other.job" => true\n\t\t"com.x.y" => false\n}')
    assert run_count.parse_disabled(text) == {"com.quis.intelligence.outcomes", "com.other.job"}


def test_env_override_replaces_the_launchd_lookup(monkeypatch):
    monkeypatch.setenv("INTEL_LAUNCHD_DISABLED", "a.b, c.d")
    assert run_count.disabled_labels() == {"a.b", "c.d"}
    monkeypatch.setenv("INTEL_LAUNCHD_DISABLED", "")
    assert run_count.disabled_labels() == set()
