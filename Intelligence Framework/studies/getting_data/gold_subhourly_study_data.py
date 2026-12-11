"""Gold 5- and 30-minute mid candles for the 2006-2013 STUDY span, for GPF-2
(docs/specs/gold_pullback_tf_spec.md, prerequisite P1). Outcome-free: it
fetches, hashes and checks candles; it computes no trade. The 15-minute file
came from gold_15_minute_study_data.py (GPF-1).

usage:
  python3 -I gold_subhourly_study_data.py fetch <out_dir> <M5|M30>       (needs OANDA credentials)
  python3 -I gold_subhourly_study_data.py verify <out_dir> <archive_dir>

fetch pulls through gold_fetch_guard.guard in windows under OANDA's
5,000-candle cap (M5 3 days, M30 7 days), from the archive's first STUDY hour
(2006-03-20 00:00Z) to the start of the sealed block (2013-12-30 22:00Z). The
guard refuses any window that touches the sealed block, and a returned candle
inside it aborts the run. Files go outside the repo; data_hashes.json gains
one entry per file.

verify re-hashes every recorded file, aggregates each hour's sub-bars and
compares them with the archive's STUDY H1 bar: share of fully covered hours
within $0.05 (the GLS-1 §7.1 bar, 99%) and every larger disagreement.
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
START = datetime(2006, 3, 20, 0, 0, tzinfo=UTC)
END = G.BLOCK_START                                      # 2013-12-30 22:00Z
PER_HOUR = {"M5": 12, "M30": 2}
WINDOW = {"M5": timedelta(days=3), "M30": timedelta(days=7)}
H1_PIN = "eabec6652e055540b256aa743971a1a5aa5cbb459e94b4887da6f28b8e02a4be"
TOL, BAR = 0.05, 0.99


def sha(path):
    with open(path, "rb") as fh:
        return hashlib.sha256(fh.read()).hexdigest()


def name(gran):
    return f"XAU_USD_{gran}_STUDY.csv"


def pull(cl, gran):
    rows, lo = {}, START
    while lo < END:
        hi = min(lo + WINDOW[gran], END)
        G.guard(lo, hi)
        st, p = cl.candles("XAU_USD", {"granularity": gran, "price": "M", "from": P.iso(lo), "to": P.iso(hi)})
        if st != 200:
            raise RuntimeError(f"{gran} {lo}: HTTP {st} {p}")
        cs = p.get("candles", [])
        if len(cs) >= 5000:
            raise RuntimeError(f"{gran} {lo}: window hit the 5,000-candle cap")
        for c in cs:
            t = P.parse(c["time"])
            if G.BLOCK_START <= t < G.BLOCK_END:
                raise G.Blocked(f"API returned blocked candle {t}; aborting")
            if not c.get("complete", True) or not START <= t < END:
                continue
            rows[t] = tuple(float(c["mid"][k]) for k in "ohlc")
        lo = hi
    return rows


def fetch(out_dir, gran):
    if gran not in PER_HOUR:
        raise SystemExit(f"granularity {gran} not one of {sorted(PER_HOUR)}")
    if os.path.abspath(out_dir).startswith(study_paths.PROJECT_ROOT + os.sep):
        raise SystemExit("refused: out_dir must be outside the repo")
    os.makedirs(out_dir, exist_ok=True)
    cl = P.Client(dict(os.environ))
    rows = pull(cl, gran)
    path = os.path.join(out_dir, name(gran))
    with open(path, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["time_utc", "o", "h", "l", "c"])
        for t in sorted(rows):
            w.writerow([t.isoformat(), *rows[t]])
    hp = os.path.join(out_dir, "data_hashes.json")
    hashes = json.load(open(hp)) if os.path.exists(hp) else {}
    hashes[name(gran)] = sha(path)
    with open(hp, "w") as fh:
        json.dump(hashes, fh, indent=1)
    print(f"{gran} mid: {len(rows)} bars, {min(rows).isoformat()} -> {max(rows).isoformat()}; "
          f"sha256 {hashes[name(gran)]}; requests {cl.requests}")


def load(path):
    out = {}
    with open(path) as fh:
        for r in csv.DictReader(fh):
            out[datetime.fromisoformat(r["time_utc"])] = tuple(float(r[k]) for k in "ohlc")
    return out


def compare(sub, h1, k):
    """(fully covered hours, hours within TOL, [(hour, |d|) beyond TOL])."""
    hours = defaultdict(list)
    for t, v in sub.items():
        hours[t.replace(minute=0)].append((t, v))
    full, within, bad = 0, 0, []
    for hr, v in sorted(h1.items()):
        bars = sorted(hours.get(hr, []))
        if len(bars) != k:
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
    for nm, h in hashes.items():
        got = sha(os.path.join(out_dir, nm))
        if got != h:
            raise SystemExit(f"{nm}: sha256 {got} != recorded {h}")
    arch_path = os.path.join(archive_dir, "XAU_USD_H1.csv")
    if sha(arch_path) != H1_PIN:
        raise SystemExit("archive H1 is not the pinned file")
    h1 = {}
    for r in csv.DictReader(open(arch_path)):
        if r["span"] == "STUDY":
            h1[datetime.fromisoformat(r["time_utc"])] = tuple(float(r[k]) for k in "ohlc")
    ok_all = True
    for gran, k in PER_HOUR.items():
        if name(gran) not in hashes:
            continue
        sub = load(os.path.join(out_dir, name(gran)))
        full, within, bad = compare(sub, h1, k)
        share = within / full if full else 0.0
        ok = share >= BAR
        ok_all &= ok
        print(f"{gran}: bars {len(sub)}; archive STUDY H1 hours {len(h1)}; fully covered {full} "
              f"({100 * full / len(h1):.2f}%); within ${TOL:.2f}: {within} ({100 * share:.3f}%) -> "
              f"{'PASS' if ok else 'FAIL'}; larger: {len(bad)}")
        hours = {t.replace(minute=0) for t in sub}
        print(f"  archive hours with any {gran} bar: {sum(hr in hours for hr in h1)} of {len(h1)}")
        for hr, d in sorted(bad, key=lambda x: -x[1])[:8]:
            print(f"   {hr.isoformat()} |d| ${d:.3f}")
    print("VERIFY " + ("PASS" if ok_all else "FAIL"))


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        fetch(sys.argv[2], sys.argv[3])
    else:
        verify(sys.argv[2], sys.argv[3])
