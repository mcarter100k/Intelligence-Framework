"""The studies map (studies/README.md) says its finding numbers are the ones
foundation/research_findings.md uses and that its verdicts are copied from
there in short. These tests hold it to that: every number it cites is a row on
record, and a short verdict keeps every status word and every qualifier the
record's verdict carries, so the map never states the evidence more strongly
than the record does (AGENTS.md rule 3)."""
import os
import re

from _paths import ROOT

MAP = os.path.join(ROOT, "studies", "README.md")
RECORD = os.path.join(ROOT, "foundation", "research_findings.md")
STATUS_WORDS = ("REFUTED", "INCONCLUSIVE", "INSUFFICIENT", "SUPPORTED", "DESCRIPTIVE",
                "UNINFORMATIVE", "SUPERSEDED")
# Phrases in a record verdict that limit it; a short verdict must keep them.
QUALIFIERS = ("qualified", "once direction and size are allowed for")


def _cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _record_verdicts():
    out = {}
    for line in open(RECORD, encoding="utf-8"):
        m = re.match(r"\|\s*(R\d+)\s*\|", line)
        if m:
            out[m.group(1)] = _cells(line)[-2]
    return out


def _map_rows():
    rows = []
    for line in open(MAP, encoding="utf-8"):
        m = re.match(r"\|\s*(R\d+)\b", line)
        if m:
            rows.append((m.group(1), _cells(line)[-1]))
    return rows


def test_every_finding_number_the_map_cites_is_on_record():
    on_record = _record_verdicts()
    cited = sorted(set(re.findall(r"\bR\d+\b", open(MAP, encoding="utf-8").read())),
                   key=lambda r: int(r[1:]))
    assert [r for r in cited if r not in on_record] == []


def test_map_verdicts_keep_the_records_status_words_and_qualifiers():
    record = _record_verdicts()
    rows = _map_rows()
    assert len(rows) >= 15
    missing = []
    for number, short in rows:
        full = record[number]
        needed = [w for w in STATUS_WORDS if re.search(r"\b%s\b" % w, full)]
        needed += [q for q in QUALIFIERS if q in full.lower()]
        missing += [(number, w) for w in needed if w.lower() not in short.lower()]
    assert missing == []
