"""Gold 15-minute mid candles for the 2006-2013 STUDY span, for GPF-1
(docs/specs/gold_pullback_fib_spec.md, prerequisite P1). Outcome-free: it
fetches, hashes and checks candles; it computes no trade.

usage:
  python3 -I gold_15_minute_study_data.py fetch <out_dir>                (needs OANDA credentials)
  python3 -I gold_15_minute_study_data.py verify <out_dir> <archive_dir>

fetch pulls through gold_fetch_guard.guard in 7-day windows (OANDA's
5,000-candle cap), from the archive's first STUDY hour (2006-03-20 00:00Z) to
the start of the sealed block (2013-12-30 22:00Z). The guard refuses any window
that touches the sealed block, and a returned candle inside it aborts the run.
Files go outside the repo, with data_hashes.json.

verify re-hashes the file, aggregates each hour's four 15-minute bars and
compares them with the archive's STUDY H1 bar: share of fully covered hours
within $0.05 (the GLS-1 §7.1 bar, 99%) and every larger disagreement. Prints
counts and dollar differences only.
"""
import csv
import hashlib
import json
import os
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "shared_tools"))
import study_paths  # noqa: E402  puts every study folder on the import path
import gold_fetch_guard as G  # noqa: E402  guarded windows + sealed block

P = G.P
UTC = timezone.utc
START = datetime(2006, 3, 20, 0, 0, tzinfo=UTC)          # first STUDY H1 row of the archive
END = G.BLOCK_START                                      # 2013-12-30 22:00Z, sealed block start
NAME = "XAU_USD_M15_STUDY.csv"
H1_PIN = "eabec6652e055540b256aa743971a1a5aa5cbb459e94b4887da6f28b8e02a4be"
TOL, BAR = 0.05, 0.99


def sha(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def pull(cl):
    rows, lo = {}, START
    while lo < END:
        hi = min(lo + timedelta(days=7), END)
        G.guard(lo, hi)
        st, p = cl.candles("XAU_USD", {"granularity": "M15", "price": "M", "from": P.iso(lo), "to": P.iso(hi)})
        if st != 200:
            raise RuntimeError(f"M15 {lo}: HTTP {st} {p}")
        for c in p.get("candles", []):
            t = P.parse(c["time"])
            if G.BLOCK_START <= t < G.BLOCK_END:
                raise G.Blocked(f"API returned blocked candle {t}; aborting")
            if not c.get("complete", True) or not START <= t < END:
                continue
            rows[t] = tuple(float(c["mid"][k]) for k in "ohlc")
        lo = hi
    return rows


def fetch(out_dir):
    if os.path.abspath(out_dir).startswith(study_paths.PROJECT_ROOT + os.sep):
        raise SystemExit("refused: out_dir must be outside the repo")
    os.makedirs(out_dir, exist_ok=True)
    cl = P.Client(dict(os.environ))
    rows = pull(cl)
    path = os.path.join(out_dir, NAME)
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["time_utc", "o", "h", "l", "c"])
        for t in sorted(rows):
            w.writerow([t.isoformat(), *rows[t]])
    hashes = {NAME: sha(path)}
    with open(os.path.join(out_dir, "data_hashes.json"), "w") as fh:
        json.dump(hashes, fh, indent=1)
    print(f"M15 mid: {len(rows)} bars, {min(rows).isoformat()} -> {max(rows).isoformat()}; sha256 {hashes[NAME]}")
    print(f"requests {cl.requests}")


def load(path):
    out = {}
    with open(path) as fh:
        for r in csv.DictReader(fh):
            out[datetime.fromisoformat(r["time_utc"])] = tuple(float(r[k]) for k in "ohlc")
    return out


def compare(sub, h1):
    """(fully covered hours, hours within TOL, [(hour, |d|) beyond TOL])."""
    hours = defaultdict(list)
    for t, v in sub.items():
        hours[t.replace(minute=0)].append((t, v))
    full, within, bad = 0, 0, []
    for hr, v in sorted(h1.items()):
        bars = sorted(hours.get(hr, []))
        if len(bars) != 4:
            continue
        full += 1
        agg = (bars[0][1][0], max(b[1][1] for b in bars), min(b[1][2] for b in bars), bars[-1][1][3])
        d = max(abs(x - y) for x, y in zip(agg, v))
        if d <= TOL:
            within += 1
        else:
            bad.append((hr, d))
    return full, within, bad


def verify(out_dir, archive_dir):
    hashes = json.load(open(os.path.join(out_dir, "data_hashes.json")))
    for name, h in hashes.items():
        got = sha(os.path.join(out_dir, name))
        if got != h:
            raise SystemExit(f"{name}: sha256 {got} != recorded {h}")
    arch_path = os.path.join(archive_dir, "XAU_USD_H1.csv")
    if sha(arch_path) != H1_PIN:
        raise SystemExit("archive H1 is not the pinned file")
    h1 = {}
    for r in csv.DictReader(open(arch_path)):
        t = datetime.fromisoformat(r["time_utc"])
        if r["span"] == "STUDY":
            h1[t] = tuple(float(r[k]) for k in "ohlc")
    sub = load(os.path.join(out_dir, NAME))
    full, within, bad = compare(sub, h1)
    share = within / full if full else 0.0
    ok = share >= BAR
    print(f"M15: bars {len(sub)}; archive STUDY H1 hours {len(h1)}; fully covered {full} "
          f"({100 * full / len(h1):.2f}%); within ${TOL:.2f}: {within} ({100 * share:.3f}%) -> "
          f"{'PASS' if ok else 'FAIL'}; larger: {len(bad)}")
    by_year = defaultdict(lambda: [0, 0])
    for hr in h1:
        by_year[hr.year][0] += 1
    hours = {t.replace(minute=0) for t in sub}
    for hr in h1:
        by_year[hr.year][1] += hr in hours
    print("hours with any 15-minute bar, by year: " +
          ", ".join(f"{y} {c}/{n}" for y, (n, c) in sorted(by_year.items())))
    for hr, d in bad[:20]:
        print(f"   {hr.isoformat()} |d| ${d:.3f}")
    if len(bad) > 20:
        print(f"   ... {len(bad) - 20} more")
    print("VERIFY " + ("PASS" if ok else "FAIL"))


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        fetch(sys.argv[2])
    else:
        verify(sys.argv[2], sys.argv[3])
