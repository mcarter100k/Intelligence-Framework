"""gold_oanda_client.py — the minimal OANDA v3 candles client the gold data
fetchers use (gold_fetch_guard.py, dollar_and_real_yield_data.py, gold_15_minute_study_data.py and
the gold_subhourly_* fetchers): a retrying GET of instrument candles, the
.env reader, and the RFC3339 time format both ways.

Moved verbatim on 2026-12-10 from the archive-depth probe the STUDY data
was first fetched with. Research only; never imported by the live path.
"""
import json
import ssl
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

try:
    import certifi
    CTX = ssl.create_default_context(cafile=certifi.where())
except ImportError:
    CTX = ssl.create_default_context()


def load_env(path):
    env = {}
    with open(path) as fh:
        for line in fh:
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                env[k.strip()] = v.strip().strip("'\"")
    return env


class Client:
    def __init__(self, env):
        self.key = env["OANDA_API_KEY"]
        host = ("https://api-fxpractice.oanda.com"
                if env.get("OANDA_ENVIRONMENT", "live").lower() == "practice"
                else "https://api-fxtrade.oanda.com")
        self.host = host
        self.requests = 0

    def candles(self, pair, params):
        url = (f"{self.host}/v3/instruments/{pair}/candles?"
               + urllib.parse.urlencode(params))
        req = urllib.request.Request(url, headers={
            "Authorization": f"Bearer {self.key}",
            "Accept-Datetime-Format": "RFC3339"})
        self.requests += 1
        for attempt in range(4):
            try:
                with urllib.request.urlopen(req, timeout=30, context=CTX) as r:
                    return r.status, json.loads(r.read())
            except urllib.error.HTTPError as e:
                body = e.read().decode("utf-8", "replace")[:300]
                if e.code in (429, 500, 502, 503) and attempt < 3:
                    time.sleep(2 * (attempt + 1))
                    continue
                return e.code, {"errorMessage": body}
            except (urllib.error.URLError, TimeoutError):
                if attempt < 3:
                    time.sleep(2 * (attempt + 1))
                    continue
                raise


def iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%S.000000000Z")


def parse(ts):
    return datetime.strptime(ts[:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=timezone.utc)
