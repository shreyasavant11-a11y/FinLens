import numpy as np
import pandas as pd
from services.risk_engine import (
    risk_contributions, correlation_matrix, average_correlation,
    compute_portfolio_metrics,
)
from services.market_data import get_price_history

# TEST 1: B moves exactly 2x A each day (perfectly correlated, double volatility)
# With 50/50 weights, hand calculation gives A = 1/3 and B = 2/3 of the risk.
a = np.array([0.01, -0.02, 0.015, 0.005, -0.01, 0.02, -0.005, 0.01])
rets = pd.DataFrame({"A": a, "B": 2 * a})
w = pd.Series({"A": 0.5, "B": 0.5})
rc = risk_contributions(rets, w)
print("TEST 1 contributions:", rc.round(4).to_dict(), "(expect A 0.3333, B 0.6667)")
print("TEST 1 sum:", round(rc.sum(), 6), "(expect 1.0)")

corr = correlation_matrix(rets, ["A", "B"])
print("TEST 1 avg correlation:", round(average_correlation(corr), 4), "(expect 1.0)")

# TEST 2: single asset takes 100% of the risk, correlation is None
single = pd.DataFrame({"A": a})
print("TEST 2:", risk_contributions(single, pd.Series({"A": 1.0})).to_dict(),
      "avg corr:", average_correlation(correlation_matrix(single, ["A"])),
      "(expect {'A': 1.0}, None)")

# TEST 3: real data, 3 stocks
syms = ["RELIANCE.NS", "TCS.NS", "INFY.NS"]
prices = get_price_history(syms, period="1y", benchmark="^NSEI")
m = compute_portfolio_metrics(prices, {"RELIANCE.NS": 10, "TCS.NS": 5, "INFY.NS": 8})
print("\nTEST 3 real data:")
print("  weights:", {k: round(v, 3) for k, v in m["weights"].items()})
print("  contributors:", [(c["symbol"], round(c["contribution"], 3)) for c in m["risk_contributors"]])
print("  sum of contributions:", round(sum(c["contribution"] for c in m["risk_contributors"]), 6))
print("  avg correlation:", round(m["average_correlation"], 3))
print("  correlation matrix:")
print(pd.DataFrame(m["correlation"]).round(2))