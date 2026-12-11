"""dollar_and_real_yield_data.py — the two data sets BRK-1 added, which BRK-1b uses (docs/specs/gold_breakout_drivers_v2_spec.md §2;
owner approval Wed 9 Dec 2026: "yes to all three").

usage:
  python3 -I dollar_and_real_yield_data.py eurusd <leg_data_dir>     # OANDA credentials in the environment
  python3 -I dollar_and_real_yield_data.py fred <fred_dir>

eurusd   EUR_USD mid bars at D, H4 and H1 into <leg_data_dir>/{study,modern}/, through the same
         two guarded fetches the other dollar legs and gold were fetched with: the STUDY fetch
         (gold_fetch_guard.fetch: the sealed block is refused before sending and on receipt)
         and the modern fetch (gold_fetch_guard.fetch_modern: nothing before the first USED candle).
         Refuses to overwrite a file. Hashes go to <leg_data_dir>/data_hashes_eur_usd.json.
fred     The public FRED series DFII10 (US 10-year TIPS yield, daily) for the STUDY and USED
         windows only, requested by date so no sealed-block row is ever downloaded. No account,
         no key, nothing personal sent. Writes <fred_dir>/DFII10_{study,used}.csv and hashes.

No price or yield statistic is printed: counts, first and last dates, and hashes only.
"""
import csv
import io
import json
import os
import sys
import urllib.request
from datetime import date, datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "shared_tools"))
import study_paths  # noqa: E402  puts every study folder on the import path
import gold_fetch_guard as G  # noqa: E402  guarded STUDY and modern fetches

UTC = timezone.utc
GRANS = ("D", "H4", "H1")
FRED_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DFII10&cosd={}&coed={}"
FRED_WINDOWS = {"study": (date(2005, 1, 1), date(2013, 12, 31)), "used": (date(2021, 4, 27), date(2026, 9, 9))}
SEALED = (date(2014, 1, 1), date(2021, 4, 26))


def cmd_eurusd(raw_dir):
    G._outside_repo(raw_dir)
    cl = G.P.Client(dict(os.environ))
    now = datetime.now(UTC).replace(second=0, microsecond=0)
    out = {}
    for part in ("study", "modern"):
        out[part] = {}
        for gran in GRANS:
            p = os.path.join(raw_dir, part, f"EUR_USD_{gran}.csv")
            if os.path.exists(p):
                raise SystemExit(f"{p} exists; refusing to overwrite")
            rows = G.fetch(cl, "EUR_USD", gran) if part == "study" else G.fetch_modern(cl, "EUR_USD", gran, now)
            if any(G.in_sealed_block(t) for t in rows):
                raise SystemExit(f"{part} {gran}: a sealed-block candle was received; nothing written")
            G.save(p, rows)
            out[part][f"EUR_USD_{gran}.csv"] = G.sha(p)
            print(f"{part} EUR_USD {gran}: candles {len(rows)}; first {min(rows):%Y-%m-%d %H:%M}Z; "
                  f"last {max(rows):%Y-%m-%d %H:%M}Z")
    with open(os.path.join(raw_dir, "data_hashes_eur_usd.json"), "x") as fh:
        json.dump({"fetched_utc": now.isoformat(), **out}, fh, indent=1)
    print("requests:", cl.requests)


def parse_fred(text, lo, hi):
    """(date, value or None) rows inside [lo, hi]; refuses a sealed-block date; '.' is a holiday."""
    rows = []
    rd = csv.reader(io.StringIO(text))
    head = next(rd)
    if len(head) != 2 or "DFII10" not in head[1]:
        raise SystemExit(f"unexpected FRED header {head}")
    for d, v in rd:
        dd = date.fromisoformat(d)
        if SEALED[0] <= dd <= SEALED[1]:
            raise SystemExit(f"FRED returned a sealed-block date {dd}; nothing written")
        if not lo <= dd <= hi:
            raise SystemExit(f"FRED returned {dd} outside {lo}..{hi}; nothing written")
        rows.append((dd, None if v in (".", "") else float(v)))
    return rows


def cmd_fred(fred_dir):
    G._outside_repo(fred_dir)
    os.makedirs(fred_dir, exist_ok=True)
    out = {}
    for part, (lo, hi) in FRED_WINDOWS.items():
        p = os.path.join(fred_dir, f"DFII10_{part}.csv")
        if os.path.exists(p):
            raise SystemExit(f"{p} exists; refusing to overwrite")
        req = urllib.request.Request(FRED_URL.format(lo, hi), headers={"User-Agent": "research-script"})
        with urllib.request.urlopen(req, timeout=60, context=G.P.CTX) as r:
            text = r.read().decode("utf-8")
        rows = parse_fred(text, lo, hi)
        with open(p, "x", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["date", "dfii10"])
            for d, v in rows:
                w.writerow([d.isoformat(), "" if v is None else v])
        out[f"DFII10_{part}.csv"] = G.sha(p)
        print(f"{part}: rows {len(rows)}, holidays {sum(v is None for _, v in rows)}, "
              f"first {rows[0][0]}, last {rows[-1][0]}")
    with open(os.path.join(fred_dir, "data_hashes.json"), "x") as fh:
        json.dump({"fetched_utc": datetime.now(UTC).isoformat(timespec="seconds"),
                   "source": "FRED DFII10 fredgraph.csv, requested per window", **out}, fh, indent=1)


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["eurusd"] and len(a) == 2:
        cmd_eurusd(a[1])
    elif a[:1] == ["fred"] and len(a) == 2:
        cmd_fred(a[1])
    else:
        raise SystemExit(__doc__)
