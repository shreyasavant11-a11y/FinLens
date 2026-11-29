from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent

prices = pd.read_csv(ROOT / "data" / "training_prices.csv", index_col="date", parse_dates=True)
rets = prices.pct_change().dropna()

# 1. Extreme single-day moves
moves = rets.stack()
big = moves[moves.abs() > 0.25]
print(f"Daily moves beyond +/-25%: {len(big)}")
print(big.sort_values().to_string())

# 2. Flat (stale) stretches: longest run of zero-return days per stock
def longest_flat(s):
    run = best = 0
    for v in (s == 0):
        run = run + 1 if v else 0
        best = max(best, run)
    return best

print("\nLongest run of consecutive zero-return days:")
print(rets.apply(longest_flat).to_string())

# 3. Which years the suspicious training rows come from
td = pd.read_csv(ROOT / "data" / "training_data.csv", parse_dates=["as_of"])
bad = td[(td.vol_1y > 1.0) | (td.future_vol > 1.0) | (td.vol_1y < 0.02)]
print(f"\nSuspicious training rows: {len(bad)} of {len(td)}")
print(bad["as_of"].dt.year.value_counts().sort_index().to_string())