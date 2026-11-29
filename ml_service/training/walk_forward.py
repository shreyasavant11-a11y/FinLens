import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import f1_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from services.features import FEATURE_COLUMNS, PORTFOLIO_FEATURES

CLASSES = ["Low", "Medium", "High"]
PURGE_DAYS = 95      # gap so a training label window can't reach the test year
SEED = 42


def to_label(values, cuts):
    return pd.cut(values, bins=[-np.inf, cuts[0], cuts[1], np.inf],
                  labels=CLASSES).astype(str)


def macro_f1(y_true, y_pred):
    return f1_score(y_true, y_pred, average="macro", zero_division=0)


def new_rf():
    return RandomForestClassifier(n_estimators=200, min_samples_leaf=20,
                                  random_state=SEED, n_jobs=-1)


def main():
    df = pd.read_csv(ROOT / "data" / "training_data.csv", parse_dates=["as_of"])
    df = df.sort_values("as_of").reset_index(drop=True)
    df["score"] = df["future_vol"] + df["future_max_dd"].abs()

    rows = []
    for year in range(2012, 2026):
        test_start = pd.Timestamp(f"{year}-01-01")
        test_end = pd.Timestamp(f"{year + 1}-01-01")
        train = df[df["as_of"] <= test_start - pd.Timedelta(days=PURGE_DAYS)]
        test = df[(df["as_of"] >= test_start) & (df["as_of"] < test_end)]
        if len(test) == 0:
            continue

        cuts = train["score"].quantile([1 / 3, 2 / 3]).tolist()
        y_tr, y_te = to_label(train["score"], cuts), to_label(test["score"], cuts)

        vcuts = train["vol_1y"].quantile([1 / 3, 2 / 3]).tolist()
        rule_pred = to_label(test["vol_1y"], vcuts)

        logreg = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000))
        logreg.fit(train[FEATURE_COLUMNS], y_tr)

        rf_base = new_rf().fit(train[PORTFOLIO_FEATURES], y_tr)
        rf_all = new_rf().fit(train[FEATURE_COLUMNS], y_tr)

        rows.append({
            "year": year,
            "n_test": len(test),
            "rule_vol": macro_f1(y_te, rule_pred),
            "logreg": macro_f1(y_te, logreg.predict(test[FEATURE_COLUMNS])),
            "rf_9feat": macro_f1(y_te, rf_base.predict(test[PORTFOLIO_FEATURES])),
            "rf_13feat": macro_f1(y_te, rf_all.predict(test[FEATURE_COLUMNS])),
        })

    res = pd.DataFrame(rows).set_index("year")
    print("Macro-F1 per test year (each year trained only on earlier data)")
    print(res.round(3).to_string())

    models = ["rule_vol", "logreg", "rf_9feat", "rf_13feat"]
    print("\nMean macro-F1 across folds:")
    print(res[models].mean().round(3).to_string())

    wins = int((res["rf_13feat"] > res["rule_vol"]).sum())
    gap = float((res["rf_13feat"] - res["rule_vol"]).mean())
    print(f"\nrf_13feat beats rule_vol in {wins} of {len(res)} years")
    print(f"Mean gap (rf_13feat - rule_vol): {gap:+.3f}")
    gap9 = float((res["rf_13feat"] - res["rf_9feat"]).mean())
    print(f"Mean gap from adding market features (13 vs 9): {gap9:+.3f}")
    print("Decision rule: keep if wins >= 10 AND mean gap >= +0.030")


if __name__ == "__main__":
    main()