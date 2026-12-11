"""Analysis tools built on the pricing core.

* :func:`early_exercise` - how much of an American option's value comes
  from the right to exercise early, and the spot level at which early
  exercise becomes optimal (the exercise boundary) through time.
* :func:`attribute_american_pnl` - splits the P&L of an American option
  between two dates into the usual Black-Scholes Greek terms (delta, gamma,
  theta, vega, vanna, volga) for its European part, plus the change in the
  early-exercise premium, plus an explicit residual.
* :func:`greek_grid` - any Black-Scholes Greek on a spot x vol or
  spot x time grid, ready to draw as a heatmap.

The premium is measured as ``tree(American) - tree(European)`` on the same
tree, so the tree's discretisation error mostly cancels; the European part
of the attribution uses closed-form Black-Scholes.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np

from vanna.pricing.binomial import price_binomial
from vanna.pricing.black_scholes import greeks, validate_option_inputs

GREEK_NAMES = ("price", "delta", "gamma", "vega", "theta", "rho", "vanna", "volga")


@dataclass(frozen=True)
class EarlyExercise:
    american: float          # binomial tree, American exercise
    european_tree: float     # same tree, European exercise
    european_bs: float       # closed-form Black-Scholes
    premium: float           # american - european_tree (never negative)
    boundary_times: tuple[float, ...]   # years from now
    boundary_spots: tuple[float, ...]   # critical spot at each time (nan: never optimal)


def early_exercise(S: float, K: float, T: float, r: float, sigma: float,
                   is_call: bool, q: float = 0.0, steps: int = 400,
                   n_boundary: int = 20) -> EarlyExercise:
    """Early-exercise premium and exercise boundary of an American option.

    The boundary at a time step is, for a put, the highest node spot where
    exercising is strictly better than holding (exercise is optimal at or
    below it); for a call, the lowest such spot (optimal at or above). It is
    read off the tree, so it is accurate to about one node spacing.
    """
    validate_option_inputs(S, K, T, sigma, r, q)
    if steps < 2:
        raise ValueError("steps must be >= 2")
    dt = T / steps
    u = math.exp(sigma * math.sqrt(dt))
    d = 1.0 / u
    disc = math.exp(-r * dt)
    p = (math.exp((r - q) * dt) - d) / (u - d)
    if not 0.0 < p < 1.0:
        raise ValueError("risk-neutral probability out of (0,1); increase `steps`")
    sign = 1.0 if is_call else -1.0
    idx = np.arange(steps + 1)
    am = np.maximum(sign * (S * u ** (steps - 2 * idx) - K), 0.0)
    eu = am.copy()
    record = set(np.linspace(0, steps - 1, max(n_boundary, 2)).round().astype(int).tolist())
    bt, bs = [], []
    for step in range(steps - 1, -1, -1):
        spots = S * u ** (step - 2 * idx[: step + 1])
        intrinsic = np.maximum(sign * (spots - K), 0.0)
        cont = disc * (p * am[:-1] + (1.0 - p) * am[1:])
        eu = disc * (p * eu[:-1] + (1.0 - p) * eu[1:])
        ex = (intrinsic > cont + 1e-12) & (intrinsic > 0.0)
        am = np.where(ex, intrinsic, cont)
        if step in record:
            bt.append(step * dt)
            if ex.any():
                bs.append(float(spots[ex].min() if is_call else spots[ex].max()))
            else:
                bs.append(float("nan"))
    order = np.argsort(bt)
    american, euro_tree = float(am[0]), float(eu[0])
    return EarlyExercise(
        american=american, european_tree=euro_tree,
        european_bs=greeks(S, K, T, r, sigma, is_call, q).price,
        premium=max(american - euro_tree, 0.0),
        boundary_times=tuple(float(bt[i]) for i in order),
        boundary_spots=tuple(float(bs[i]) for i in order),
    )


@dataclass(frozen=True)
class AmericanAttribution:
    total_pnl: float
    delta_pnl: float
    gamma_pnl: float
    theta_pnl: float
    vega_pnl: float
    vanna_pnl: float
    volga_pnl: float
    early_exercise_pnl: float   # change in the early-exercise premium
    residual: float             # total minus every term above

    def terms(self) -> dict[str, float]:
        return {k: getattr(self, k) for k in (
            "delta_pnl", "gamma_pnl", "theta_pnl", "vega_pnl", "vanna_pnl",
            "volga_pnl", "early_exercise_pnl", "residual")}


def attribute_american_pnl(K: float, is_call: bool, r: float,
                           S0: float, iv0: float, T0: float,
                           S1: float, iv1: float, T1: float,
                           q: float = 0.0, steps: int = 400) -> AmericanAttribution:
    """Attribute the change in value of one long American option.

    ``V_am = V_eu + premium``. The European change is split with the
    Black-Scholes Greeks at the start point (second order in spot and vol,
    first order in time); the change in premium is its own line; whatever
    the expansion misses is the residual, so the terms always sum exactly
    to the total. Per share; times in years; vols as decimals.
    """
    if T1 > T0:
        raise ValueError("T1 (remaining life at the end) must not exceed T0")
    a0 = price_binomial(S0, K, T0, r, iv0, is_call, q, steps, american=True)
    a1 = price_binomial(S1, K, T1, r, iv1, is_call, q, steps, american=True)
    e0 = price_binomial(S0, K, T0, r, iv0, is_call, q, steps, american=False)
    e1 = price_binomial(S1, K, T1, r, iv1, is_call, q, steps, american=False)
    g = greeks(S0, K, T0, r, iv0, is_call, q)
    dS, dv, dt = S1 - S0, iv1 - iv0, T0 - T1
    terms = dict(
        delta_pnl=g.delta * dS,
        gamma_pnl=0.5 * g.gamma * dS * dS,
        theta_pnl=g.theta * dt,
        vega_pnl=g.vega * dv,
        vanna_pnl=g.vanna * dS * dv,
        volga_pnl=0.5 * g.volga * dv * dv,
        early_exercise_pnl=(a1 - e1) - (a0 - e0),
    )
    total = a1 - a0
    return AmericanAttribution(total_pnl=total, residual=total - sum(terms.values()), **terms)


def greek_grid(greek: str, K: float, r: float, spots, axis_values, axis: str = "vol",
               is_call: bool = True, T: float = 0.25, sigma: float = 0.2,
               q: float = 0.0) -> np.ndarray:
    """Black-Scholes ``greek`` on a grid, shape ``(len(axis_values), len(spots))``.

    ``axis="vol"``: rows are volatilities (T fixed). ``axis="time"``: rows are
    years to expiry (sigma fixed). Units follow :class:`Greeks` (vega, vanna
    and volga per 1.00 of vol; theta per year).
    """
    if greek not in GREEK_NAMES:
        raise ValueError(f"greek must be one of {GREEK_NAMES}")
    if axis not in ("vol", "time"):
        raise ValueError("axis must be 'vol' or 'time'")
    spots = [float(s) for s in spots]
    rows = []
    for a in axis_values:
        vol, t = (float(a), T) if axis == "vol" else (sigma, float(a))
        rows.append([getattr(greeks(s, K, t, r, vol, is_call, q), greek) for s in spots])
    return np.array(rows)
