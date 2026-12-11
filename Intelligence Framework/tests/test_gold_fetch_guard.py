"""Pins studies/shared_tools/gold_fetch_guard.py and studies/shared_tools/gold_oanda_client.py (moved
verbatim 2026-12-10), the guards every gold data fetch passes through
(data_map_spec §3, §11.2, §11.6): the sealed-block edges, the STUDY window
guard, the modern-request and modern-receipt guards, refusal of a data
directory inside the repo, and both fetches end to end on a fake client
(a planted sealed-block or pre-USED candle must abort). No network."""
import os
import sys
from datetime import datetime, timedelta, timezone

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
from _paths import use_studies  # noqa: E402
use_studies()  # every study folder on the import path
import gold_fetch_guard as G  # noqa: E402
import gold_oanda_client as P  # noqa: E402

UTC = timezone.utc


def u(*a):
    return datetime(*a, tzinfo=UTC)


def test_sealed_block_edges():
    assert not G.in_sealed_block(u(2013, 12, 30, 21))
    assert G.in_sealed_block(u(2013, 12, 30, 22))
    assert G.in_sealed_block(u(2021, 4, 26, 20))
    assert not G.in_sealed_block(u(2021, 4, 26, 21))
    assert (G.SEALED_START, G.SEALED_END) == (G.BLOCK_START, G.BLOCK_END)


def test_study_window_guard_keeps_a_day_of_margin():
    G.guard(u(2013, 11, 1), u(2013, 12, 30, 21, 30))
    with pytest.raises(G.Blocked):
        G.guard(u(2013, 12, 1), u(2013, 12, 31))
    with pytest.raises(G.Blocked):
        G.guard(u(2021, 4, 27, 20), u(2021, 5, 1))          # inside the one-day margin
    G.guard(u(2021, 4, 27, 21), u(2021, 5, 1))


def test_modern_request_guard():
    with pytest.raises(G.Refused):
        G.guard_modern_request(u(2021, 4, 26, 21, 0))
    with pytest.raises(G.Refused):
        G.guard_modern_request(u(2019, 1, 1))
    G.guard_modern_request(u(2021, 4, 26, 21, 1))
    G.guard_modern_request(u(2024, 1, 1))


def test_modern_receipt_check():
    G.check_modern_received([u(2021, 4, 26, 21), u(2021, 4, 27, 1)])
    with pytest.raises(G.Refused):
        G.check_modern_received([u(2021, 4, 25, 21), u(2021, 4, 26, 21)])


def test_data_dir_inside_repo_is_refused():
    with pytest.raises(G.Refused, match="outside the repo"):
        G._outside_repo(os.path.join(ROOT, "studies", "archive"))


def test_data_dir_anywhere_in_the_project_is_refused():
    # The guard lives in studies/shared_tools/ since 2026-12-10; "the repo" is
    # still the whole project, not the folder above the guard.
    with pytest.raises(G.Refused, match="outside the repo"):
        G._outside_repo(os.path.join(ROOT, "docs", "data"))


@pytest.mark.parametrize("mod,args", [("gold_15_minute_study_data", ()),
                                      ("gold_subhourly_study_data", ("M5",)),
                                      ("gold_subhourly_used_data", ())])
def test_fetchers_refuse_an_out_dir_in_the_project(mod, args, monkeypatch):
    import importlib
    m = importlib.import_module(mod)

    def no_folder(*a, **k):  # a guard that let the path through must not create it
        raise RuntimeError("guard let a project folder through")
    monkeypatch.setattr(m.os, "makedirs", no_folder)
    with pytest.raises(SystemExit, match="outside the repo"):
        m.fetch(os.path.join(ROOT, "docs", "data"), *args)


def test_time_format_round_trip():
    t = u(2024, 3, 5, 14, 0)
    assert P.iso(t) == "2024-03-05T14:00:00.000000000Z"
    assert P.parse(P.iso(t)) == t


class _FakeClient:
    """Serves one complete mid candle per request at the window start (or a planted time)."""

    def __init__(self, plant=None):
        self.plant, self.requests, self.windows = plant, 0, []

    def candles(self, pair, params):
        self.requests += 1
        lo = datetime.strptime(params["from"][:19], "%Y-%m-%dT%H:%M:%S").replace(tzinfo=UTC)
        self.windows.append(lo)
        t = self.plant if (self.plant and self.requests == 2) else lo + timedelta(hours=1)
        return 200, {"candles": [{"time": P.iso(t), "complete": True,
                                  "mid": {"o": "1.0", "h": "2.0", "l": "0.5", "c": "1.5"}}]}


def test_study_fetch_stays_in_the_study_window_and_aborts_on_a_sealed_candle():
    cl = _FakeClient()
    rows = G.fetch(cl, "XAU_USD", "D")
    assert rows and max(rows) < G.BLOCK_START and min(cl.windows) == G.STUDY_FROM
    assert all(v == (1.0, 2.0, 0.5, 1.5) for v in rows.values())
    with pytest.raises(G.Blocked, match="blocked candle"):
        G.fetch(_FakeClient(plant=u(2017, 6, 7, 12)), "XAU_USD", "D")


def test_modern_fetch_starts_at_the_first_used_candle_and_aborts_on_an_early_one():
    now = u(2021, 7, 1)
    cl = _FakeClient()
    rows = G.fetch_modern(cl, "XAU_USD", "D", now)
    assert cl.windows[0] == G.MODERN_FROM and min(rows) >= G.SEALED_END
    with pytest.raises(G.Refused, match="before the first USED"):
        G.fetch_modern(_FakeClient(plant=u(2021, 4, 20)), "XAU_USD", "D", now)


def test_save_writes_sorted_rows(tmp_path):
    p = tmp_path / "x.csv"
    G.save(str(p), {u(2024, 1, 2): (1, 2, 0.5, 1.5), u(2024, 1, 1): (3, 4, 2.5, 3.5)})
    assert p.read_text().splitlines() == ["time_utc,o,h,l,c",
                                          "2024-01-01T00:00:00+00:00,3,4,2.5,3.5",
                                          "2024-01-02T00:00:00+00:00,1,2,0.5,1.5"]
    assert len(G.sha(str(p))) == 64
