"""desk_rules_history_data.py — saves the extra history the desk-rules test needs: futures positions and recent prices.

For DRH-1 (docs/specs/desk_rules_history_spec.md §3). Writes only to a folder
outside the project and refuses to overwrite a file.

usage:
  python3 desk_rules_history_data.py cftc <out_dir>     no account needed
  python3 desk_rules_history_data.py recent <out_dir>   OANDA credentials in the environment
  python3 desk_rules_history_data.py yields <out_dir>   no account needed

cftc     the CFTC's gold reports, futures only, for 2006-2013 and 2021 on, each with the day it
         was published. Requested by date, so no report from the sealed years is downloaded.
recent   gold's 15-minute bars and daily bars of gold and the three dollar pairs since
         1 May 2026 (stage 2b needs 13 weeks of daily bars before 10 Sep 2026).
yields   the Treasury's own 10-year real rates for 2026 (stage 2b), and a comparison of its 2008
         and 2023 tables with the saved Federal Reserve series the test reads.

Prints counts, dates and hashes only, never a price statistic.
"""
import csv
import json
import os
import sys
import urllib.parse
import urllib.request
from datetime import date, datetime, timedelta, timezone

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "shared_tools"))
import study_paths  # noqa: E402  puts every study folder on the import path
import gold_fetch_guard as G  # noqa: E402  the sealed-block guards and the OANDA client

sys.path.insert(0, study_paths.PROJECT_ROOT)
from desks import sources  # noqa: E402  the live desks' own readers

UTC = timezone.utc
BLOCK = (date(2013, 12, 31), date(2021, 4, 26))          # sealed years and the buffer day before them
WINDOWS = {"study": (date(2006, 1, 1), date(2013, 12, 30)),
           "used": (date(2021, 4, 27), date(2026, 12, 16))}
RECENT_FROM = datetime(2026, 5, 1, tzinfo=UTC)
PAIRS = ("XAU_USD", "USD_JPY", "EUR_USD", "AUD_USD")

# Rows the CFTC's table gained on or after this day carry their true publication
# time; earlier rows were loaded in bulk on 1 Aug 2022.
TRUE_TIMES_FROM = date(2022, 8, 26)
# The October 2013 shutdown (CFTC release 6745-13): the first late report came out on 25 Oct,
# two more "during the week of October 28" and at least two more "during the week of
# November 4". The Friday of each week is used, the latest day the schedule allows.
SHUTDOWN_2013 = {date(2013, 10, 1): date(2013, 10, 25), date(2013, 10, 8): date(2013, 11, 1),
                 date(2013, 10, 15): date(2013, 11, 1), date(2013, 10, 22): date(2013, 11, 8),
                 date(2013, 10, 29): date(2013, 11, 8)}

# Monday 1 and Tuesday 2 Jan 2007 were both closed days (the second a day of mourning), which would
# leave two days to publish. No record of the true day was found, so the next Monday is used.
CAUTIOUS = {date(2007, 1, 3): date(2007, 1, 8)}


def blocked(d):
    return BLOCK[0] <= d <= BLOCK[1]


def _nth(year, month, weekday, n):
    first = date(year, month, 1)
    return first + timedelta(days=(weekday - first.weekday()) % 7 + 7 * (n - 1))


def _observed(d):
    return d - timedelta(days=1) if d.weekday() == 5 else d + timedelta(days=1) if d.weekday() == 6 else d


def holidays(year):
    """US federal holidays that can fall on a Wednesday, Thursday or Friday, and the
    Monday ones that can push a Monday release to Tuesday."""
    out = {_observed(date(year, 1, 1)), _observed(date(year + 1, 1, 1)), _observed(date(year, 7, 4)),
           _observed(date(year, 11, 11)), _observed(date(year, 12, 25)), _nth(year, 11, 3, 4),
           _nth(year, 1, 0, 3), _nth(year, 2, 0, 3), _nth(year, 9, 0, 1), _nth(year, 10, 0, 2)}
    if year >= 2021:
        out.add(_observed(date(year, 6, 19)))
    last_may = date(year, 5, 31)
    out.add(last_may - timedelta(days=last_may.weekday()))
    return out


def usual_publication(report_date):
    """The Friday of the report's week; the next Monday when a federal holiday falls on that
    Wednesday, Thursday or Friday; the Tuesday when that Monday is a holiday too."""
    friday = report_date + timedelta(days=4 - report_date.weekday())
    off = holidays(friday.year)
    if not any(friday - timedelta(days=k) in off for k in (0, 1, 2)):
        return friday
    monday = friday + timedelta(days=3)
    return monday + timedelta(days=1) if monday in holidays(monday.year) else monday


def publication(report_date, created_at):
    """(day published, how it is known)."""
    if report_date in SHUTDOWN_2013:
        return SHUTDOWN_2013[report_date], "shutdown schedule"
    if report_date in CAUTIOUS:
        return CAUTIOUS[report_date], "cautious"
    created = datetime.fromisoformat(created_at.replace("Z", "+00:00")).astimezone(G.NY).date()
    if created >= TRUE_TIMES_FROM:
        return created, "table"
    return usual_publication(report_date), "usual day"


def cftc_rows(text, lo, hi):
    """[(report date, long, short, open interest, published, how)], oldest first; refuses a
    report outside [lo, hi] or inside the sealed block."""
    weeks = {w.report_date: w for w in sources.parse_cftc(text)}
    raw = json.loads(text)
    if len(weeks) != len(raw):
        raise SystemExit("two CFTC reports share a date; nothing written")
    rows = []
    for r in raw:
        d = date.fromisoformat(r["report_date_as_yyyy_mm_dd"][:10])
        if blocked(d) or not lo <= d <= hi:
            raise SystemExit(f"the CFTC returned a report dated {d}, outside {lo}..{hi}; nothing written")
        pub, how = publication(d, r[":created_at"])
        if pub <= d:
            raise SystemExit(f"report {d} would be published on {pub}; nothing written")
        w = weeks[d]
        rows.append((d, w.long, w.short, w.open_interest, pub, how))
    return sorted(rows)


def _out(path):
    G._outside_repo(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    if os.path.exists(path):
        raise SystemExit(f"{path} exists; refusing to overwrite")
    return path


def _note_hash(out_dir, name, path):
    p = os.path.join(out_dir, "data_hashes.json")
    d = json.load(open(p)) if os.path.exists(p) else {}
    d[name] = {"sha256": G.sha(path), "saved_utc": datetime.now(UTC).isoformat(timespec="seconds")}
    with open(p, "w") as fh:
        json.dump(d, fh, indent=1)


def cmd_cftc(out_dir):
    for part, (lo, hi) in WINDOWS.items():
        path = _out(os.path.join(out_dir, f"cftc_gold_{part}.csv"))
        q = {"$select": ":created_at," + ",".join(sources.CFTC_FIELDS) + ",futonly_or_combined",
             "$where": f"cftc_contract_market_code='088691' AND futonly_or_combined='FutOnly' AND "
                       f"report_date_as_yyyy_mm_dd between '{lo}' and '{hi}'",
             "$order": "report_date_as_yyyy_mm_dd", "$limit": "5000"}
        req = urllib.request.Request(sources.CFTC_URL + "?" + urllib.parse.urlencode(q), headers=sources.HEADERS)
        with urllib.request.urlopen(req, timeout=60, context=G.P.CTX) as r:
            rows = cftc_rows(r.read().decode("utf-8"), lo, hi)
        with open(path, "x", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["report_date", "long", "short", "open_interest", "published", "published_how"])
            w.writerows(rows)
        _note_hash(out_dir, os.path.basename(path), path)
        how = {}
        for r in rows:
            how[r[5]] = how.get(r[5], 0) + 1
        true = [r for r in rows if r[5] == "table"]
        odd = [str(r[0]) for r in true if usual_publication(r[0]) != r[4]]
        print(f"{part}: {len(rows)} reports, {rows[0][0]} to {rows[-1][0]}; published day known by {how}")
        if true:
            print(f"  the usual-day rule matches the table's true day for {len(true) - len(odd)} of {len(true)}; "
                  f"differs for reports dated {odd}")


def cmd_recent(out_dir):
    cl, now = G.P.Client(dict(os.environ)), datetime.now(UTC).replace(second=0, microsecond=0)
    for pair, gran in [("XAU_USD", "M15")] + [(p, "D") for p in PAIRS]:
        path = _out(os.path.join(out_dir, f"recent_{pair}_{gran}.csv"))
        rows, lo = {}, RECENT_FROM
        while lo < now:
            hi = min(lo + timedelta(days=31), now)
            G.guard_modern_request(lo)
            st, p = cl.candles(pair, {"granularity": gran, "price": "M", "from": G.P.iso(lo), "to": G.P.iso(hi)})
            if st != 200:
                raise SystemExit(f"{pair} {gran}: HTTP {st}; nothing written")
            got = [(G.P.parse(c["time"]), c) for c in p.get("candles", [])]
            G.check_modern_received([t for t, _ in got])
            for t, c in got:
                if c.get("complete", True):
                    rows[t] = tuple(float(c["mid"][k]) for k in "ohlc")
            lo = hi
        G.save(path, rows)
        _note_hash(out_dir, os.path.basename(path), path)
        print(f"{pair} {gran}: {len(rows)} bars, {min(rows):%Y-%m-%d %H:%M}Z to {max(rows):%Y-%m-%d %H:%M}Z")


def cmd_yields(out_dir):
    path = _out(os.path.join(out_dir, "treasury_real_2026.csv"))
    rows = [r for r in sorted(sources.treasury_rates(sources.TREASURY_REAL, "10 YR", 2026)) if r[1] is not None]
    with open(path, "x", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["date", "dfii10"])
        w.writerows(rows)
    _note_hash(out_dir, os.path.basename(path), path)
    print(f"Treasury 2026: {len(rows)} days, {rows[0][0]} to {rows[-1][0]}")
    fred_dir = os.path.join(os.path.dirname(os.path.abspath(out_dir)), "fred")
    for year, part in ((2008, "study"), (2023, "used")):
        with open(os.path.join(fred_dir, f"DFII10_{part}.csv")) as fh:
            fred = {date.fromisoformat(r["date"]): float(r["dfii10"]) for r in csv.DictReader(fh)
                    if r["dfii10"] and r["date"].startswith(str(year))}
        tr = {d: v for d, v in sources.treasury_rates(sources.TREASURY_REAL, "10 YR", year) if v is not None}
        both = sorted(set(fred) & set(tr))
        diff = [str(d) for d in both if abs(fred[d] - tr[d]) > 0.005]
        print(f"{year}: {len(both)} days in both, {len(diff)} differ {diff[:5]}; "
              f"only Treasury {len(set(tr) - set(fred))}, only Federal Reserve {len(set(fred) - set(tr))}")


if __name__ == "__main__":
    a = sys.argv[1:]
    cmds = {"cftc": cmd_cftc, "recent": cmd_recent, "yields": cmd_yields}
    if len(a) == 2 and a[0] in cmds:
        cmds[a[0]](a[1])
    else:
        raise SystemExit(__doc__)
