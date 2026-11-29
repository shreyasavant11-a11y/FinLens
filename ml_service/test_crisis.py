import pandas as pd
from services.market_data import load_prices
from services.crisis import crisis_replay, worst_level
from services.risk_classifier import _load_bundle

print("Score cut points:", [round(c, 3) for c in _load_bundle()["score_cuts"]])

# CHECK 1: independent calculation for a 100% RELIANCE portfolio in COVID.
# Max drawdown straight from prices (a different code path from the returns-based engine).
p = load_prices()["RELIANCE.NS"]
p = p[p.index <= "2020-06-30"]
start = p.index.searchsorted(pd.Timestamp("2020-01-01")) - 1   # include prior close
seg = p.iloc[start:]
expected_dd = float((seg / seg.cummax() - 1).min())

covid = [s for s in crisis_replay({"RELIANCE.NS": 1}) if s["name"] == "COVID-19 crash"][0]
print(f"\nCHECK 1 COVID max drawdown, RELIANCE: engine={covid['max_drawdown']:.6f} "
      f"direct={expected_dd:.6f} match={abs(covid['max_drawdown'] - expected_dd) < 1e-9}")


def show(label, quantities):
    scen = crisis_replay(quantities)
    print(f"\n=== {label} ===")
    for s in scen:
        print(f"{s['name']}: {s['start']} -> {s['end']}")
        print(f"  total return {s['total_return']:+.1%} | max drawdown {s['max_drawdown']:.1%} "
              f"| volatility {s['annualized_volatility']:.1%}")
        print(f"  worst 3-month stretch ends {s['worst_3m_ends']} "
              f"-> score {s['worst_3m_score']:.3f} -> {s['risk_level']}")
    print("Crisis-aware level (worst of the scenarios):", worst_level(scen))


show("100% RELIANCE", {"RELIANCE.NS": 10})
show("Mixed: RELIANCE 10, TCS 5, INFY 8", {"RELIANCE.NS": 10, "TCS.NS": 5, "INFY.NS": 8})
show("Diversified, 7 stocks", {"RELIANCE.NS": 10, "TCS.NS": 5, "HDFCBANK.NS": 8,
                               "ITC.NS": 40, "HINDUNILVR.NS": 6, "SBIN.NS": 20, "LT.NS": 4})

try:
    crisis_replay({"FAKE.NS": 1})
    print("\nFAIL: unknown symbol accepted")
except ValueError as e:
    print("\nOK: unknown symbol rejected ->", e)