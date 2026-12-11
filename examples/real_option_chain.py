"""Price a REAL, dated BTC option chain with vanna and check it against the exchange.

Data: a real snapshot of Deribit's public BTC option book (bid, ask, mark,
mark IV per instrument), saved in tests/data/deribit_btc_options_snapshot.json
with a provenance block (endpoint and UTC retrieval time). Nothing here is
simulated or invented. Pass --live to pull the current book instead.

What it shows, all computed by vanna's own engine:
  1. Engine check: Black-76 price at Deribit's own mark IV vs Deribit's mark.
  2. The volatility smile: IV solved from each two-sided mid, per strike.
  3. Greeks (delta, gamma, vega, theta, vanna, volga) of a real strangle
     priced from the quoted bids.

Source and terms: Deribit public API (no key). The data belongs to Deribit;
the snapshot is kept as a small attributed fixture. Not investment advice.
Run: python examples/real_option_chain.py [--live] [--expiry 25DEC26]
"""
import sys
from pathlib import Path
from statistics import median

from vanna.marketdata import analyze_chain, fetch_chain, load_chain_snapshot

SNAPSHOT = Path(__file__).resolve().parent.parent / "tests" / "data" / "deribit_btc_options_snapshot.json"


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    chain = fetch_chain("BTC") if "--live" in argv else load_chain_snapshot(SNAPSHOT)
    expiry = argv[argv.index("--expiry") + 1] if "--expiry" in argv else None
    a = analyze_chain(chain, expiry=expiry)
    rows, c = a["rows"], a["counts"]
    print(f"REAL DATA: Deribit BTC option book as of {a['as_of']}")
    print(f"source: {a['source']}")
    print(f"quotes {c['total']}: two-sided {c['two_sided']}, one-sided {c['one_sided']}, "
          f"no quote {c['no_quote']}, IV solved {c['iv_solved']}, IV failed {c['iv_failed']}")

    # 1. Engine vs exchange
    errs = [abs(r["model_at_mark_iv"] - r["mark"]) for r in rows
            if r["model_at_mark_iv"] is not None and r["mark"]]
    if errs:
        print(f"\n1) vanna price at Deribit mark IV vs Deribit mark ({len(errs)} options): "
              f"median |diff| {median(errs):.2f} USD, max {max(errs):.2f} USD")

    # 2. Smile per expiry (OTM options only, which are the liquid side)
    print("\n2) Smile: IV from mid (vanna) vs Deribit mark IV, out-of-the-money options")
    for exp in dict.fromkeys(r["expiry"] for r in rows):
        sub = [r for r in rows if r["expiry"] == exp and r["iv_mid"] is not None
               and (r["strike"] >= r["forward"]) == r["is_call"]]
        if not sub:
            continue
        fwd = sub[0]["forward"]
        print(f"  {exp}  forward {fwd:,.0f}  ({sub[0]['T'] * 365:.0f} days)")
        print(f"    {'strike':>8} {'type':>4} {'bid':>8} {'ask':>8} {'IV mid':>7} {'mark IV':>7}")
        sub.sort(key=lambda r: abs(r["strike"] / fwd - 1))
        for r in sorted(sub[:9], key=lambda r: r["strike"]):
            print(f"    {r['strike']:>8,.0f} {'C' if r['is_call'] else 'P':>4} {r['bid']:>8,.0f} "
                  f"{r['ask']:>8,.0f} {r['iv_mid']:>7.1%} {r['mark_iv']:>7.1%}")

    # 3. A real strangle: nearest ~10% OTM call and put in the first expiry
    first = rows[0]["expiry"]
    cand = [r for r in rows if r["expiry"] == first and r["greeks"] and r["bid"]]
    fwd = cand[0]["forward"]
    call = min((r for r in cand if r["is_call"]), key=lambda r: abs(r["strike"] - 1.1 * fwd))
    put = min((r for r in cand if not r["is_call"]), key=lambda r: abs(r["strike"] - 0.9 * fwd))
    print(f"\n3) Short strangle on {first}: sell {put['name']} at bid {put['bid']:,.0f} and "
          f"{call['name']} at bid {call['bid']:,.0f} (USD per 1 BTC)")
    for k in ("delta", "gamma", "vega", "theta_day", "vanna", "volga"):
        print(f"    {k:>9}: {-(put['greeks'][k] + call['greeks'][k]):+.6g}")
    print("  vega, vanna per 1 vol point; volga per vol point squared; theta per day.")
    return a


if __name__ == "__main__":
    main()
