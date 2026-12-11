"""American early exercise and a Greeks heatmap, all from vanna's own engine.

1. Early-exercise premium and exercise boundary of an American put.
2. A 5-day P&L of that put split into Greek terms plus the change in
   early-exercise premium (inputs are illustrative, not market data).
3. A text heatmap of vanna across spot and volatility; saved as a PNG too
   if matplotlib is installed (pip install "vanna-greeks[gui]").
Run: python examples/early_exercise_and_heatmap.py
"""
import math

import numpy as np

from vanna.analysis import attribute_american_pnl, early_exercise, greek_grid

K, r, sigma, T = 100.0, 0.05, 0.25, 0.5
ee = early_exercise(100.0, K, T, r, sigma, is_call=False, steps=500, n_boundary=6)
print(f"American put {ee.american:.4f}  European (tree) {ee.european_tree:.4f}  "
      f"Black-Scholes {ee.european_bs:.4f}")
print(f"early-exercise premium {ee.premium:.4f} per share")
print("exercise boundary (exercise if spot is at or below):")
for t, s in zip(ee.boundary_times, ee.boundary_spots):
    print(f"  in {t * 365:5.0f} days: {'never' if math.isnan(s) else f'{s:7.2f}'}")

a = attribute_american_pnl(K, False, r, S0=100, iv0=sigma, T0=T, S1=94, iv1=0.29, T1=T - 5 / 365)
print(f"\n5-day P&L of the long put: {a.total_pnl:+.4f}")
for k, v in a.terms().items():
    print(f"  {k:>19}: {v:+.4f}")

spots = np.linspace(70, 130, 13)
vols = [0.10, 0.20, 0.30, 0.40, 0.60]
grid = greek_grid("vanna", K, r, spots, vols, axis="vol", T=T)
shades = " .:-=+*#%@"
m = np.abs(grid).max()
print("\nvanna heatmap (|vanna|, darker = larger; sign shown as +/-)")
print("  vol  " + "".join(f"{s:>5.0f}" for s in spots))
for v, row in zip(vols, grid):
    cells = "".join(f"  {'+' if x >= 0 else '-'}{shades[min(int(abs(x) / m * 9.999), 9)]}{shades[min(int(abs(x) / m * 9.999), 9)]}" for x in row)
    print(f"  {v:.2f} {cells}")
try:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fig, ax = plt.subplots(figsize=(7, 3.5))
    im = ax.imshow(grid, aspect="auto", origin="lower", cmap="RdBu_r", vmin=-m, vmax=m,
                   extent=[spots[0], spots[-1], 0, len(vols)])
    ax.set_yticks([i + 0.5 for i in range(len(vols))], [f"{v:.0%}" for v in vols])
    ax.set_xlabel("spot"), ax.set_ylabel("vol"), ax.set_title(f"vanna, K={K:.0f}, T={T}y")
    fig.colorbar(im)
    fig.tight_layout()
    fig.savefig("vanna_heatmap.png", dpi=120)
    print("saved vanna_heatmap.png")
except ImportError:
    print("(matplotlib not installed: skipped PNG)")
