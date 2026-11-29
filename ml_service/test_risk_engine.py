import pandas as pd
from services.market_data import get_price_history
from services.risk_engine import compute_portfolio_metrics

# TEST 1: hand-checkable. Prices 100 -> 120 -> 90 -> 100, quantity 1.
# Peak 120, trough 90 => max drawdown must be 90/120 - 1 = -0.25
p = pd.DataFrame({"AAA": [100.0, 120.0, 90.0, 100.0]},
                 index=pd.date_range("2024-01-01", periods=4))
m = compute_portfolio_metrics(p, {"AAA": 1})
print("TEST 1 value:", m["portfolio_value"], "(expect 100.0)")
print("TEST 1 max_drawdown:", round(m["max_drawdown"], 4), "(expect -0.25)")

# TEST 2: flat prices => zero volatility, zero drawdown
flat = pd.DataFrame({"A": [100.0] * 10, "B": [50.0] * 10},
                    index=pd.date_range("2024-01-01", periods=10))
m = compute_portfolio_metrics(flat, {"A": 2, "B": 4})
print("TEST 2 vol:", m["annualized_volatility"], "dd:", m["max_drawdown"],
      "sharpe:", m["sharpe_ratio"], "(expect 0, 0, 0)")
print("TEST 2 weights:", m["weights"], "(expect 0.5 / 0.5)")

# TEST 3: real data
prices = get_price_history(["RELIANCE.NS", "TCS.NS"], period="1y", benchmark="^NSEI")
m = compute_portfolio_metrics(prices, {"RELIANCE.NS": 10, "TCS.NS": 5})
print("\nTEST 3 real data (10 RELIANCE + 5 TCS, 1y):")
for k, v in m.items():
    print(f"  {k}: {v}")