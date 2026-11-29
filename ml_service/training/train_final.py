import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from services.features import FEATURE_COLUMNS, build_features

CLASSES = ["Low", "Medium", "High"]


def to_label(values, cuts):
    return pd.cut(values, bins=[-np.inf, cuts[0], cuts[1], np.inf],
                  labels=CLASSES).astype(str)


def main():
    df = pd.read_csv(ROOT / "data" / "training_data.csv", parse_dates=["as_of"])
    df["score"] = df["future_vol"] + df["future_max_dd"].abs()

    cuts = df["score"].quantile([1 / 3, 2 / 3]).tolist()
    y = to_label(df["score"], cuts)
    print("Rows:", len(df), "| dates:", df.as_of.min().date(), "->", df.as_of.max().date())
    print("Score cut points (Low|Medium|High):", [round(c, 3) for c in cuts])
    print("Label mix:", y.value_counts(normalize=True).round(2).to_dict())

    model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000))
    model.fit(df[FEATURE_COLUMNS], y)
    classes = list(model.classes_)          # sklearn sorts these alphabetically

    lr = model.named_steps["logisticregression"]
    coefs = pd.DataFrame(lr.coef_, index=classes, columns=FEATURE_COLUMNS)
    print("\nCoefficients for class 'High' (standardized features):")
    print(coefs.loc["High"].sort_values().round(3).to_string())

    joblib.dump({
        "model": model,
        "feature_columns": FEATURE_COLUMNS,
        "classes": classes,
        "score_cuts": cuts,
        "score_definition": "future_vol + abs(future_max_dd) over the next 63 trading days",
        "trained_on": f"{df.as_of.min().date()} to {df.as_of.max().date()}",
        "evaluation": {
            "method": "walk-forward, test years 2012-2025, macro-F1",
            "trailing_vol_rule": 0.392,
            "logistic_regression": 0.437,
            "random_forest_13_features": 0.418,
        },
    }, ROOT / "models" / "risk_model.joblib")
    print("\nSaved models/risk_model.joblib")

    # Sanity check through the same feature code the API will use
    prices = pd.read_csv(ROOT / "data" / "training_prices.csv",
                         index_col="date", parse_dates=True)
    rets = prices.pct_change().dropna().iloc[-252:]

    def score(weights):
        X = pd.DataFrame([build_features(rets, weights)])[FEATURE_COLUMNS]
        proba = model.predict_proba(X)[0]
        return {c: round(float(p), 3) for c, p in zip(classes, proba)}

    print("\nSanity check on the latest 252 days of data:")
    equal = pd.Series(1 / len(rets.columns), index=rets.columns)
    print("  Equal-weight, all 10 stocks:", score(equal))
    print("  100% RELIANCE.NS:           ", score(pd.Series({"RELIANCE.NS": 1.0})))


if __name__ == "__main__":
    main()
    