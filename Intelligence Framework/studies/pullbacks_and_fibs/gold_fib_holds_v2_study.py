"""gold_fib_holds_v2_study.py — GFH-2: GFH-1 re-run on STUDY bars converted by the approved weekend
rule (docs/specs/gold_fib_holds_v2_spec.md). Descriptive; not blind (GFH-1's outcome is known).

usage:
  python3 -I gold_fib_holds_v2_study.py check <archive_dir>
  python3 -I gold_fib_holds_v2_study.py full <archive_dir> <report.md>

check    loads both spans exactly as `full` does and prints bar counts, the weekend rule's drops and
         folds, and whether the converted D/H4/H1 bars equal research_archive_legs. No leg, touch
         or outcome is computed.
full     the one run: refuses unless this spec's sha256 equals SPEC_SHA, the frozen GFH-1 runner is
         byte-identical to the pinned sha, and the report does not exist. Every rule, cell and
         reading comes from the GFH-1 runner unchanged; only the loading differs.

The only change from GFH-1 (spec §2): every STUDY timeframe goes through
history_study_convert.convert with the raw daily bars (Saturday-session candles dropped,
Sunday-session candles folded into the next session) before the span cut. USED has no weekend
candles; it goes through the same code, which leaves it unchanged (checked).
"""
import csv
import hashlib
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "shared_tools"))
import study_paths  # noqa: E402  puts every study folder on the import path
import gold_fib_holds_study as G  # noqa: E402  (the frozen GFH-1 runner, imported unchanged)
import history_study_convert as C  # noqa: E402  (the approved weekend rule)

HERE = os.path.dirname(os.path.abspath(__file__))
SPEC = os.path.join(study_paths.PROJECT_ROOT, "docs", "specs", "gold_fib_holds_v2_spec.md")
SPEC_SHA = "a2acefa074406b226a87568ec3f24b11a190f531808d18b0478922dbae2f7f7c"  # FROZEN rev 0, Wed 9 Dec 2026 (owner: "yes do the corrected fib re-run")
# 2026-12-10 owner ruling (gold only): the GFH-1 runner changed only its spec lock (see there);
# old -> new: 1d3261960a7d8bbc81e25ea3c60e293803500f4b5808921a7d278e438b5b8f79 (as run; git 9e97244) -> 39d3a439c0b4f60d6c0fc3023ef694731b8d46ec295c3dd002be457f7ebbedc6
# 2026-12-10 studies reorganization (owner: "B, go ahead"): the GFH-1 runner moved to
# studies/pullbacks_and_fibs/ and only its spec and event-table path lines changed;
# old -> new: 39d3a439c0b4f60d6c0fc3023ef694731b8d46ec295c3dd002be457f7ebbedc6 -> e217029e1eec7bcee7d7ae57d15133896b8b3fee3c36567a13eab5688240b5cf
GFH1_RUNNER_SHA = "e217029e1eec7bcee7d7ae57d15133896b8b3fee3c36567a13eab5688240b5cf"   # R58's runner
# 2026-12-10 owner ruling (gold only): spec background lines removed, no rule changed;
# old -> new: b8ff2338525ed8c0af9b4a35481b34d299376000e2b57f5d6d7e4b86fc1a6c95 (as frozen and run; git 9e97244) -> 30d1d64d0bdebd4b431b1352063227d270b1a9e3cf832a415aae420570bb7650
GFH1_SPEC_SHA = "30d1d64d0bdebd4b431b1352063227d270b1a9e3cf832a415aae420570bb7650"
INTRADAY = ("H4", "H1", "M15", "M5")


def sha(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def read_raw(path):
    """{open time (UTC): (o, h, l, c) in milli-dollars}; refuses a sealed bar (GFH-1 §2)."""
    rows = {}
    with open(path) as fh:
        for r in csv.DictReader(fh):
            t = datetime.fromisoformat(r["time_utc"]).astimezone(timezone.utc)
            s = G.session_of(t)
            if G.SEALED[0] <= s <= G.SEALED[1]:
                raise SystemExit(f"bar {t:%Y-%m-%d %H:%M} is in the sealed 2014-2021 block; refusing (spec §2)")
            rows[t] = (G._mills(r["o"]), G._mills(r["h"]), G._mills(r["l"]), G._mills(r["c"]))
    return rows


def cut(rows, span):
    """GFH-1's span rule on converted bars: a bar before the start is refused, bars after the end
    are skipped and counted. Returns (bars, skipped)."""
    bars, skipped = [], 0
    for t in sorted(rows):
        s = G.session_of(t)
        if s > span[1]:
            skipped += 1
            continue
        if s < span[0]:
            raise SystemExit(f"bar {t:%Y-%m-%d %H:%M} before the span {span[0]}")
        bars.append((t,) + rows[t])
    if not bars:
        raise SystemExit("no bars in the span")
    return bars, skipped


def span_data(archive, span_name, span, log=None):
    """GFH-1's span_data with the weekend rule: each intraday timeframe is converted together with
    the raw daily bars; the daily bars come from the first conversion (spec §2)."""
    raw = {tf: read_raw(os.path.join(archive, rel)) for tf, rel in G.FILES[span_name].items()}
    conv = {}
    for tf in INTRADAY:
        d1c, xc, lg = C.convert(raw["D"], raw[tf])
        conv[tf] = xc
        if tf == "H4":
            conv["D"] = d1c
        if log is not None:
            log[tf] = {k: v for k, v in lg.items() if k != "folds"}
    data = {tf: cut(rows, span)[0] for tf, rows in conv.items()}
    data["W"] = G.weekly(data["D"])
    return data


def archive_match(bars, path, span_name):
    """True if bars equal research_archive_legs' rows for that span (milli-dollars)."""
    ref = []
    with open(path) as fh:
        for r in csv.DictReader(fh):
            if r["span"] == span_name:
                ref.append((datetime.fromisoformat(r["time_utc"]).astimezone(timezone.utc),
                            G._mills(r["o"]), G._mills(r["h"]), G._mills(r["l"]), G._mills(r["c"])))
    return bars == ref


def check(archive):
    for span_name, span in (("STUDY", G.STUDY), ("USED", G.USED)):
        log = {}
        data = span_data(archive, span_name, span, log)
        print(f"## {span_name}")
        for tf in G.ORDER:
            print(f"- {tf}: {len(data[tf])} bars")
        for tf in INTRADAY:
            print(f"- weekend rule with {tf}: {log[tf]}")
        for tf in ("D", "H4", "H1"):
            same = archive_match(data[tf], os.path.join(archive, "research_archive_legs", f"XAU_USD_{tf}.csv"), span_name)
            print(f"- {tf} identical to research_archive_legs {span_name}: {same}")


def full(archive, report):
    if os.path.exists(report):
        raise SystemExit(f"{report} exists: GFH-2 runs once; refusing")
    if SPEC_SHA is None or sha(SPEC) != SPEC_SHA:
        raise SystemExit("spec not frozen (SPEC_SHA unset or bytes differ); refusing")
    if sha(G.__file__) != GFH1_RUNNER_SHA or G.SPEC_SHA != GFH1_SPEC_SHA:
        raise SystemExit("the GFH-1 runner is not the frozen one; refusing")
    started = datetime.now(G.PT)
    res, notes = {}, []
    for span_name, span in (("STUDY", G.STUDY), ("USED", G.USED)):
        log = {}
        data = span_data(archive, span_name, span, log)
        same = {tf: archive_match(data[tf], os.path.join(archive, "research_archive_legs", f"XAU_USD_{tf}.csv"),
                                  span_name) for tf in ("D", "H4", "H1")}
        notes.append(f"- {span_name}: weekend rule " + "; ".join(
            f"{tf} {log[tf]}" for tf in INTRADAY) + ". D/H4/H1 identical to research_archive_legs: " + ", ".join(
            f"{tf} {v}" for tf, v in same.items()))
        res[span_name] = G.analyse(data, span, G.load_releases(archive, span_name))
    head = [f"# GFH-2 result (run {started:%a %d %b %Y %I:%M %p} PT)", "",
            f"Spec sha256 {SPEC_SHA}; runner sha256 {sha(os.path.abspath(__file__))}; GFH-1 runner sha256 "
            f"{GFH1_RUNNER_SHA} (unchanged). GFH-1's rules on STUDY bars converted by the approved weekend rule. "
            "**Not blind:** GFH-1's outcome (R58) was known when this was run.", ""] + notes + [""]
    text = "\n".join(G.report_lines(res["STUDY"], res["USED"], head)) + "\n"
    with open(report, "x") as fh:
        fh.write(text)
    print(text)


def main(argv):
    if len(argv) == 3 and argv[1] == "check":
        check(argv[2])
    elif len(argv) == 4 and argv[1] == "full":
        full(argv[2], argv[3])
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv)
