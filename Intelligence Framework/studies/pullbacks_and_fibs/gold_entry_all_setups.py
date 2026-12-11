"""gold_entry_all_setups.py — post-hoc side check, learning only, NOT
pre-registered (validation_log 2026-12-08, "GPF-3 RESULT (R55)"). The frozen
GPF-1/2/3 verdicts stand as recorded.

usage:
  python3 -I gold_entry_all_setups.py <legs_archive_dir> <sub_study_dir> <m15_study_dir> <sub_used_dir> <fred_dir>

Why: GPF-1, GPF-2 and GPF-3 pair each signal trade with the waiting order
on the same setup, so a pair exists only when the signal fired. A setup that
falls straight through to the stop gives the waiting order a loss and the
signal no trade, and drops out of the pairs. This walks every setup the
signal's cell watched (its slot free) and compares, per setup, the signal's
R (0 if it did not trade) with the waiting order's R (0 if it did not
enter). It reuses the frozen runners' own code; the "both traded" rows
reproduce each report's paired rows.
"""
import statistics
import sys
import os

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "shared_tools"))
import study_paths  # noqa: E402  puts every study folder on the import path
import gold_structure_entry_study as S  # noqa: E402
T, G, F = S.T, S.G, S.F


def m(x):
    return f"{statistics.fmean(x):+.3f}R" if x else "n/a"


def per_setup(ed, rates, run):
    """run() -> (trades, counts) with G.wait_touch spied to list the watched setups."""
    watched, orig = [], G.wait_touch

    def spy(bars, start, s):
        watched.append(s)
        return orig(bars, start, s)
    G.wait_touch = spy
    try:
        trades, cnt = run()
    finally:
        G.wait_touch = orig
    assert len(watched) == cnt["watched"], (len(watched), cnt["watched"])
    tr = {t["key"]: t["r"] for t in trades}
    both, l_only, s_only, neither, all_d = [], [], [], 0, []
    for s in watched:
        st, lr, _ = T.l_on_setup(ed, s, rates)
        lr = lr if st == "entered" else None
        sr = tr.get((s["side"], s["order_t"]))
        if sr is not None and lr is not None:
            both.append((sr, lr))
        elif lr is not None:
            l_only.append(lr)
        elif sr is not None:
            s_only.append(sr)
        else:
            neither += 1
        if sr is not None or lr is not None:
            all_d.append((sr or 0.0) - (lr or 0.0))
    se = statistics.stdev(all_d) / len(all_d) ** 0.5
    return [f"  both traded {len(both)}: signal {m([a for a, _ in both])}, waiting order {m([b for _, b in both])}",
            f"  waiting order only (signal never fired) {len(l_only)}: waiting order {m(l_only)}, "
            f"stopped {sum(x < 0 for x in l_only)}",
            f"  signal only {len(s_only)}: signal {m(s_only)}; neither {neither}",
            f"  ALL setups where either traded, N {len(all_d)}: mean (signal or 0) - (waiting order or 0) "
            f"{statistics.fmean(all_d):+.3f}R, SE {se:.3f}; totals signal {sum(tr.values()):+.1f}R, "
            f"waiting order {sum(b for _, b in both) + sum(l_only):+.1f}R"]


def main(arch, sub_s, m15_s, sub_u, fred):
    data = T.load_all(arch, {"sub_study": sub_s, "m15_study": m15_s, "sub_used": sub_u})
    rates = F.load_rates(fred)
    try:
        for era in F.ERAS:
            print(f"== {era}")
            for tf in ("M5", "M15", "M30", "H1"):
                T.use_tf(T.minutes_of(tf))
                ed = data[era][tf]
                cells = [(c, lambda c=c: G.run_cell(ed, c, rates, ())) for c in T.SIGNALS]
                if tf in S.TFS:
                    cells.append(("S", lambda: S.run_cell_s(ed, rates, (), controls=False)))
                for name, run in cells:
                    print(f"{era} {tf}-{name}")
                    print("\n".join(per_setup(ed, rates, run)))
    finally:
        T.use_tf(15)


if __name__ == "__main__":
    if len(sys.argv) != 6:
        raise SystemExit(__doc__)
    main(*sys.argv[1:6])
