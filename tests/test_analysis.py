import math

import numpy as np
import pytest

from vanna.analysis import attribute_american_pnl, early_exercise, greek_grid
from vanna.pricing.binomial import price_binomial
from vanna.pricing.black_scholes import greeks


def test_put_premium_positive_and_tree_consistent():
    ee = early_exercise(100, 110, 1.0, 0.05, 0.25, is_call=False, steps=400)
    assert ee.premium > 0.05
    assert ee.american == pytest.approx(price_binomial(100, 110, 1.0, 0.05, 0.25, False, steps=400))
    assert ee.european_tree == pytest.approx(ee.european_bs, abs=0.02)


def test_call_without_dividend_has_no_premium_or_boundary():
    ee = early_exercise(100, 100, 0.5, 0.05, 0.2, is_call=True)
    assert ee.premium == pytest.approx(0.0, abs=1e-9)
    assert all(math.isnan(b) for b in ee.boundary_spots)


def test_put_boundary_below_strike_and_rises_toward_expiry():
    ee = early_exercise(100, 100, 1.0, 0.06, 0.3, is_call=False, steps=500)
    b = [x for x in ee.boundary_spots if not math.isnan(x)]
    assert b and all(x < 100 for x in b)
    assert b[-1] > b[0]  # boundary approaches K as expiry nears


def test_call_with_dividend_has_premium_and_boundary_above_strike():
    ee = early_exercise(100, 90, 1.0, 0.02, 0.2, is_call=True, q=0.08)
    assert ee.premium > 0
    assert all(x > 90 for x in ee.boundary_spots if not math.isnan(x))


def test_american_attribution_sums_and_is_small_residual():
    a = attribute_american_pnl(100, False, 0.05, S0=100, iv0=0.25, T0=0.5,
                               S1=97, iv1=0.27, T1=0.5 - 5 / 365)
    assert sum(a.terms().values()) == pytest.approx(a.total_pnl, abs=1e-12)
    assert abs(a.residual) < 0.05 * abs(a.total_pnl) + 0.02
    assert a.delta_pnl > 0  # long put gains when spot falls


def test_attribution_rejects_time_going_backwards():
    with pytest.raises(ValueError):
        attribute_american_pnl(100, True, 0.0, 100, 0.2, 0.1, 100, 0.2, 0.2)


def test_greek_grid_shapes_and_values():
    spots = [90, 100, 110]
    g = greek_grid("vanna", 100, 0.01, spots, [0.1, 0.2], axis="vol", T=0.5)
    assert g.shape == (2, 3)
    assert g[1, 0] == pytest.approx(greeks(90, 100, 0.5, 0.01, 0.2, True).vanna)
    t = greek_grid("gamma", 100, 0.0, spots, [0.1, 1.0], axis="time")
    assert t[0, 1] > t[1, 1]  # ATM gamma grows as expiry nears
    with pytest.raises(ValueError):
        greek_grid("charm", 100, 0.0, spots, [0.2])
    assert np.isfinite(g).all()
