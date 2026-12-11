# Changelog

All notable changes are listed here. Versions follow [Semantic Versioning](https://semver.org/).
The PyPI distribution is named `vanna-greeks` (the name `vanna` on PyPI belongs to an
unrelated project); the import name is `vanna`.

## [0.2.0] - 2026-12-11

First release prepared for PyPI (0.1.0 was a GitHub-only release).

- Black-Scholes(-Merton) and binomial pricing with continuous dividend yield, all
  first-order Greeks plus vanna and volga, and a bracketed implied-vol solver.
- Backtest engine with strategies (covered call, iron condor, straddles and more)
  and per-trade P&L attributed to delta, gamma, theta, vega, vanna, volga,
  dividend and an explicit residual.
- `vanna.marketdata`: standard-library loader for Deribit's public option book,
  BTC perpetual closes and the DVOL index, with saved real snapshots for tests.
- Examples, including `examples/real_option_chain.py`, which prices a real dated
  Deribit BTC option chain and checks vanna against the exchange's own marks.
- `vanna.analysis`: early-exercise premium and exercise boundary for American
  options, American P&L attribution (Greek terms + change in early-exercise
  premium + residual), and Greek grids for heatmaps.
- Numerical accuracy: erfc-based normal CDF for deep out-of-the-money prices,
  a safeguarded implied-vol solver, a Leisen-Reimer tree option, and strict JSON
  simulation reports from the CLI.
- `vanna` command-line tool and an optional PySide6 GUI (`pip install "vanna-greeks[gui]"`).

## [0.1.0] - 2026-10-29

First GitHub release (not published to PyPI).
