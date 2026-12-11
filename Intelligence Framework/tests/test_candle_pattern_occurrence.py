"""
test_candle_pattern_occurrence.py
─────────────────────────────────
Pins the measuring parts of studies/candle_patterns/candle_pattern_occurrence.py (finding
R51, incident I34) on hand-made candles: the open-gap closers, the bucket
thresholds, the live-rule near-miss count and its cross-check against the
real market_basics._detect_engulfing. No archive, no TA-Lib, no network.
"""
import os
import sys

import pytest

from _paths import ROOT
from _paths import use_studies  # noqa: E402
use_studies()  # every study folder on the import path
import candle_pattern_occurrence as cpo  # noqa: E402
from market_basics import _detect_engulfing  # noqa: E402


def test_snap_abs_closes_only_small_gaps():
    O = [10.0, 11.05, 12.50]
    C = [11.0, 12.0, 12.6]
    assert cpo.snap_abs(O, C, 0.10) == [10.0, 11.0, 12.50]   # 0.05 closed, 0.50 kept


def test_snap_abs_boundary_is_strict():
    # binary-exact values: 2.5 - 2.0 is exactly 0.5 (2.10 - 2.0 is not exactly 0.10)
    assert cpo.snap_abs([1.0, 2.5], [2.0, 2.6], 0.5)[1] == 2.5      # exactly the tolerance stays


def test_snap_rel_uses_previous_five_ranges():
    H = [11.0] * 6
    L = [10.0] * 6                       # mean range 1.0 -> tolerance 0.05
    C = [10.5] * 6
    O = [10.5] * 5 + [10.54]             # 0.04 from the previous close: closed
    assert cpo.snap_rel(O, H, L, C)[5] == 10.5
    O2 = O[:5] + [10.56]                 # 0.06: kept
    assert cpo.snap_rel(O2, H, L, C)[5] == 10.56
    O3 = [10.5, 10.51, 10.5, 10.5, 10.5, 10.5]
    assert cpo.snap_rel(O3, H, L, C)[1] == 10.51   # before 5 candles exist: untouched


@pytest.mark.parametrize("rate,k,ch,want", [
    (0.4, 100, 0, "NEAR-ZERO"), (5.0, 9, 0, "NEAR-ZERO"),
    (5.0, 10, 51, "PENNY-DRIVEN"), (5.0, 10, 50, "PARTLY"),
    (5.0, 10, 11, "PARTLY"), (5.0, 10, 10, "STABLE"), (0.5, 10, 0, "STABLE"),
])
def test_bucket_thresholds(rate, k, ch, want):
    assert cpo.bucket(rate, k, ch) == want


def _seq(cur_open):
    # a down candle, then an up candle closing above the down candle's open
    O = [10.0, cur_open]
    C = [9.0, 10.5]
    H = [10.1, 10.6]
    L = [8.9, 8.8]
    return O, H, L, C


def test_live_near_miss_counted_under_tolerance():
    O, H, L, C = _seq(9.05)              # open 0.05 above the line (the previous close 9.0)
    r = cpo.live_open_side(O, H, L, C, 1.0, (0.10,), detect=_detect_engulfing)
    assert r["fires"] == 0 and r["refused"] == 1 and r["near"][0.10] == 1


def test_live_far_miss_not_counted():
    O, H, L, C = _seq(9.30)
    r = cpo.live_open_side(O, H, L, C, 1.0, (0.10,), detect=_detect_engulfing)
    assert r["fires"] == 0 and r["refused"] == 1 and r["near"][0.10] == 0


def test_live_fire_counted_and_agrees_with_live_function():
    O, H, L, C = _seq(9.0)               # open exactly at the line: the live rule fires
    assert _detect_engulfing(H, L, O, C)["detected"] is True
    r = cpo.live_open_side(O, H, L, C, 1.0, (0.10,), detect=_detect_engulfing)
    assert r["fires"] == 1 and r["refused"] == 0


def test_cross_check_aborts_on_disagreement():
    O, H, L, C = _seq(9.0)

    def wrong(h, l, o, c):
        return {"detected": False, "direction": "", "pattern": ""}

    with pytest.raises(SystemExit, match="disagrees"):
        cpo.live_open_side(O, H, L, C, 1.0, (0.10,), detect=wrong)


def test_units_scale_the_miss():
    O = [1.9000, 1.89005]                # 0.5 pip above the previous close
    C = [1.8900, 1.9050]
    H = [1.9010, 1.9060]
    L = [1.8890, 1.8880]
    r = cpo.live_open_side(O, H, L, C, 0.0001, (0.1, 1.0), detect=_detect_engulfing)
    assert r["near"][0.1] == 0 and r["near"][1.0] == 1


def test_verify_rejects_wrong_hash(tmp_path):
    p = tmp_path / "x.csv"
    p.write_text("a\n")
    with pytest.raises(SystemExit, match="hash mismatch"):
        cpo.verify(str(p), "0" * 64)
