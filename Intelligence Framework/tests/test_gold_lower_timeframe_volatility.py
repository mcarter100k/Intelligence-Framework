"""GLS-1 H3 tercile helpers."""
import os
import sys

from _paths import use_studies  # noqa: E402
use_studies()  # every study folder on the import path
import gold_lower_timeframe_volatility as V  # noqa: E402


def test_tercile_cuts_split_nine_values_three_ways():
    cuts = V.terciles([9, 1, 5, 3, 7, 2, 8, 4, 6])
    assert cuts == (4, 7)
    assert [V.tercile(x, cuts) for x in (1, 3, 4, 6, 7, 9)] == ["low", "low", "mid", "mid", "high", "high"]
