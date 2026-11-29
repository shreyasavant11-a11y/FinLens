import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from services.risk_engine import annualized_volatility, max_drawdown
from services.features import build_features

LOOKBACK = 252             # trading days of history used for features
HORIZON = 63               # trading days ahead used for the label (~3 months)
STEP = 21                  # new sample date roughly every month
PORTFOLIOS_PER_DATE = 40   # random portfolios per date
SEED = 42


def main():
    prices = pd.read_csv(
        ROOT / "data" / "training_prices.csv", index_col="date", parse_dates=True
    ).sort_index()
    rets = prices.pct_change().dropna()
    symbols = list(rets.columns)
    rng = np.random.default_rng(SEED)

    rows = []
    for end in range(LOOKBACK, len(rets) - HORIZON + 1, STEP):
        past = rets.iloc[end - LOOKBACK:end]
        future = rets.iloc[end:end + HORIZON]
        as_of = rets.index[end - 1]

        for _ in range(PORTFOLIOS_PER_DATE):
            k = int(rng.integers(2, len(symbols) + 1))
            chosen = list(rng.choice(symbols, size=k, replace=False))
            w = pd.Series(rng.dirichlet(np.ones(k)), index=chosen)

            feats = build_features(past, w)
            future_port = future[w.index].dot(w)
            rows.append({
                "as_of": as_of,
                **feats,
                "future_vol": annualized_volatility(future_port),
                "future_max_dd": max_drawdown(future_port),
            })

    df = pd.DataFrame(rows)
    out = ROOT / "data" / "training_data.csv"
    df.to_csv(out, index=False)

    print(f"Saved {out}")
    print("Rows:", len(df), "| sample dates:", df["as_of"].nunique())
    print("From", df["as_of"].min(), "to", df["as_of"].max())
    print("NaNs:", int(df.isna().sum().sum()))
    print(df.drop(columns=["as_of"]).describe().T[["min", "mean", "max"]].round(3))


if __name__ == "__main__":
    main()