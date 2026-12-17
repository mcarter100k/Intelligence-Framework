"""gold_slow_trend_data.py — daily US dollar gold for 1975-2005, and Treasury bill rates, for the slow-trend test.

For GST-1 (docs/specs/gold_slow_trend_spec.md §4). Writes only to a folder outside the project and
refuses to overwrite a file.

usage:
  python3 gold_slow_trend_data.py fetch <dir>    downloads into <dir>/source, dropping gold after 2005 as it arrives
  python3 gold_slow_trend_data.py london <dir>   London's two daily fixes for 1975-2005, one page a year, into <dir>/source
  python3 gold_slow_trend_data.py build <dir>    makes <dir>/gold_usd_1975_2005.csv from <dir>/source

Sources: The Perth Mint's daily gold prices (US dollars from June 1991, Australian dollars from 1975),
the Federal Reserve Board's daily Australian dollar rates, the one-month Treasury bill return in
Kenneth French's data library, and London's fixes as republished by SD Bullion, used only to find bad
prices. Prints counts, dates and hashes, never a gold return.
"""
import csv
import hashlib
import io
import os
import re
import sys
import time
import urllib.request
import zipfile
from datetime import date, datetime, timedelta

END = date(2005, 12, 31)                       # nothing later is kept: the source file runs into the sealed years
PERTH = ("https://www.perthmint.com/globalassets/assets/metal-prices---csvs/historical-metals-page/"
         "csvs-archived-data-1968-2015/historic-daily-gold-prices-1975-2015.csv")
FED = "https://www.federalreserve.gov/releases/h10/hist/dat{}_al.htm"
FRENCH = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/F-F_Research_Data_Factors_CSV.zip"
LONDON = "https://sdbullion.com/gold-prices-{}"
BILL_SPANS = ((197501, 201312), (202104, 202610))
USD_AVG, AUD_AVG = (13, 14), (15, 16)          # the file's "average" bid and ask columns
JUMP = 0.05                                    # a same-day rate this far from the last one is used (a devaluation)
BAD, AGREE = 0.03, 0.01                        # a rate this far from both neighbours, when they agree, is an error
STALE = 5                                      # days back a rate may come from
OUTSIDE = 0.03                                 # a price this far outside London's range is an error


def perth_day(text):
    """The date in a Perth Mint row ('5/01/75'), or None for a heading."""
    try:
        d = datetime.strptime(text.strip().strip('"'), "%d/%m/%y").date()
    except ValueError:
        return None
    return d.replace(year=d.year - 100) if d.year > 2030 else d


def cut(lines, end=END):
    """Only the rows dated up to `end`. Headings are dropped with everything else undated."""
    for line in lines:
        d = perth_day(line.split(",")[0])
        if d is not None and d <= end:
            yield line


def fed_rates(text):
    """{day: US dollars per Australian dollar} from one Federal Reserve history page."""
    text = re.sub(r"</?abbr[^>]*>|&nbsp;", "", text, flags=re.I)
    out = {}
    for day, rate in re.findall(r"(\d{1,2}-[A-Za-z]{3}-\d{2})\s*</t[hd]>\s*<td[^>]*>\s*([\d.]+)", text):
        d = datetime.strptime(day, "%d-%b-%y").date()
        d = d.replace(year=d.year - 100) if d.year > 2030 else d
        if d <= END:
            out[d] = float(rate)
    return out


def clean_rates(fx):
    """(rates without one-day errors, the days dropped): over 3% from both neighbours, which agree within 1%."""
    days = sorted(fx)
    bad = [b for a, b, c in zip(days, days[1:], days[2:])
           if abs(fx[c] / fx[a] - 1) < AGREE and min(abs(fx[b] / fx[a] - 1), abs(fx[b] / fx[c] - 1)) > BAD]
    return {d: v for d, v in fx.items() if d not in bad}, bad


def rate_for(fx, day):
    """The last rate before `day` (New York sets its rate after Perth's day), unless that day's own
    rate is over 5% away: then the currency was revalued and that day's rate is the right one."""
    last = next((fx[day - timedelta(k)] for k in range(1, STALE + 1) if day - timedelta(k) in fx), None)
    own = fx.get(day)
    if last and own and abs(own / last - 1) > JUMP:
        return own
    return last


def number(cell):
    try:
        return float(cell.replace(",", ""))
    except ValueError:
        return None


def prices(lines, fx):
    """[(day, US dollar price, 'USD' or 'AUD')] for weekdays: the middle of the average bid and ask."""
    out = []
    for r in csv.reader(lines):
        d = perth_day(r[0]) if r else None
        if d is None or d.weekday() > 4:
            continue
        if d > END:
            raise SystemExit(f"a gold row dated {d}: the source was not cut at {END}; refusing")
        usd, aud = ([number(r[i]) for i in cols] for cols in (USD_AVG, AUD_AVG))
        if all(usd):
            out.append((d, sum(usd) / 2, "USD"))
        elif all(aud) and rate_for(fx, d):
            out.append((d, sum(aud) / 2 * rate_for(fx, d), "AUD"))
    return sorted(out)


def london_fixes(text, year):
    """{day: (morning, afternoon)} from one year's page; a day with one fix has None for the other."""
    cells = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "|", text[text.rfind("<table"):]))
    out = {}
    for day, rest in re.findall(r"([A-Z][a-z]+ \d{1,2}, \d{4})([^A-Z]*)", cells):
        try:
            d = datetime.strptime(day, "%B %d, %Y").date()
        except ValueError:
            continue
        if d.year != year or d > END:
            raise SystemExit(f"a fix dated {d} on the page for {year}; refusing")
        fixes = [float(v.replace(",", "")) for v in re.findall(r"\$\s*([\d,]+\.?\d*)", rest)]
        if fixes:
            out[d] = (fixes[0], fixes[1] if len(fixes) > 1 else None)
    return out


def far_from_london(day, price, fixes):
    """True when the price is over 3% above the highest or below the lowest of London's fixes that day
    and the London day before it. Perth's day is mostly over before London's begins, so both are read.
    The rule looks at one price, never at what came next."""
    near = [fixes[day - timedelta(k)] for k in range(8) if day - timedelta(k) in fixes][:2]
    v = [x for pair in near for x in pair if x]
    return bool(v) and (price > max(v) * (1 + OUTSIDE) or price < min(v) / (1 + OUTSIDE))


def bills(text):
    """[(yyyymm, percent)] for the months the test uses."""
    out = []
    for line in text.splitlines():
        c = [x.strip() for x in line.split(",")]
        if re.fullmatch(r"\d{6}", c[0]) and len(c) >= 5 and any(a <= int(c[0]) <= b for a, b in BILL_SPANS):
            out.append((c[0], c[4]))
    return out


def save(path, text):
    with open(path, "x") as fh:
        fh.write(text)
    print(f"{hashlib.sha256(text.encode()).hexdigest()}  {path}")


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (Macintosh) research"}), timeout=60)


def fetch(folder):
    src = os.path.join(folder, "source")
    os.makedirs(src, exist_ok=True)
    with get(PERTH) as r:
        save(os.path.join(src, "perth_mint_gold_daily_to_2005.csv"), "".join(cut(io.TextIOWrapper(r, "utf-8-sig", "replace"))))
    rates = {}
    for part in ("89", "96", "00"):
        with get(FED.format(part)) as r:
            rates.update(fed_rates(r.read().decode("latin1")))
    save(os.path.join(src, "fed_aud_1971_2005.csv"), "date,usd_per_aud\n" + "".join(f"{d},{v}\n" for d, v in sorted(rates.items())))
    with get(FRENCH) as r:
        z = zipfile.ZipFile(io.BytesIO(r.read()))
    save(os.path.join(src, "tbill_monthly.csv"), "month,percent\n" + "".join(f"{m},{v}\n" for m, v in bills(z.read(z.namelist()[0]).decode("latin1"))))


def london(folder):
    out = {}
    for year in range(1975, END.year + 1):
        with get(LONDON.format(year)) as r:
            out.update(london_fixes(r.read().decode("utf-8", "replace"), year))
        time.sleep(1)
    print(f"{len(out)} London days, {min(out)} to {max(out)}")
    save(os.path.join(folder, "source", "london_fixes_1975_2005.csv"),
         "date,morning,afternoon\n" + "".join(f"{d},{a},{b or ''}\n" for d, (a, b) in sorted(out.items())))


def build(folder):
    src = os.path.join(folder, "source")
    with open(os.path.join(src, "fed_aud_1971_2005.csv")) as fh:
        fx, bad = clean_rates({date.fromisoformat(r["date"]): float(r["usd_per_aud"]) for r in csv.DictReader(fh)})
    with open(os.path.join(src, "perth_mint_gold_daily_to_2005.csv")) as fh:
        rows = prices(fh, fx)
    with open(os.path.join(src, "london_fixes_1975_2005.csv")) as fh:
        fixes = {date.fromisoformat(r["date"]): (float(r["morning"]), number(r["afternoon"])) for r in csv.DictReader(fh)}
    wrong = [d for d, p, _ in rows if far_from_london(d, p, fixes)]
    rows = [r for r in rows if r[0] not in wrong]
    print(f"prices dropped, over 3% outside London's range: {len(wrong)}: {', '.join(map(str, wrong)) or 'none'}")
    print(f"{len(rows)} priced weekdays, {rows[0][0]} to {rows[-1][0]}; {sum(r[2] == 'AUD' for r in rows)} converted; "
          f"exchange rates dropped as errors: {', '.join(map(str, bad)) or 'none'}")
    used = [d for d, _, c in rows if c == "AUD" and d in fx and rate_for(fx, d) == fx[d] and
            next((fx[d - timedelta(k)] for k in range(1, STALE + 1) if d - timedelta(k) in fx), None) != fx[d]]
    print("same-day rate used (revaluation):", ", ".join(map(str, used)) or "none")
    save(os.path.join(folder, "gold_usd_1975_2005.csv"), "date,price,from\n" + "".join(f"{d},{p:.4f},{c}\n" for d, p, c in rows))


def main(argv):
    if len(argv) == 3 and argv[1] in ("fetch", "london", "build"):
        {"fetch": fetch, "london": london, "build": build}[argv[1]](argv[2])
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main(sys.argv)
