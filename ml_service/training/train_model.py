import json
import sys
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, confusion_matrix, f1_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from services.features import FEATURE_COLUMNS

CLASSES = ["Low", "Medium", "High"]
TRAIN_END = "2017-09-30"
TEST_START = "2018-01-01"
SEED = 42


def to_label(values, cuts):
    return pd.cut(values, bins=[-np.inf, cuts[0], cuts[1], np.inf],
                  labels=CLASSES).astype(str)


def evaluate(name, y_true, y_pred, results):
    acc = accuracy_score(y_true, y_pred)
    f1 = f1_score(y_true, y_pred, average="macro")
    results[name] = {"accuracy": round(acc, 4), "macro_f1": round(f1, 4)}
    print(f"{name:<28} accuracy={acc:.3f}  macro-F1={f1:.3f}")


def main():
    df = pd.read_csv(ROOT / "data" / "training_data.csv", parse_dates=["as_of"])
    df = df.sort_values("as_of").reset_index(drop=True)
    df["score"] = df["future_vol"] + df["future_max_dd"].abs()

    train = df[df["as_of"] <= TRAIN_END].copy()
    test = df[df["as_of"] >= TEST_START].copy()

    # Cut points learned on TRAINING years only
    cuts = train["score"].quantile([1 / 3, 2 / 3]).tolist()
    train["label"] = to_label(train["score"], cuts)
    test["label"] = to_label(test["score"], cuts)

    print(f"Train: {len(train)} rows ({train.as_of.min().date()} -> {train.as_of.max().date()})")
    print(f"Test:  {len(test)} rows ({test.as_of.min().date()} -> {test.as_of.max().date()})")
    print("Score cut points (Low|Medium|High):", [round(c, 3) for c in cuts])
    print("Train label mix:", train["label"].value_counts(normalize=True).round(2).to_dict())
    print("Test label mix: ", test["label"].value_counts(normalize=True).round(2).to_dict())

    X_train, y_train = train[FEATURE_COLUMNS], train["label"]
    X_test, y_test = test[FEATURE_COLUMNS], test["label"]

    results = {}
    print("\n--- Test results (years the model never saw) ---")

    # 1. Majority-class floor
    majority = y_train.mode()[0]
    evaluate("Majority class", y_test, np.full(len(y_test), majority), results)

    # 2. Trailing-volatility rule baseline
    vcuts = train["vol_1y"].quantile([1 / 3, 2 / 3]).tolist()
    evaluate("Rule: trailing vol only", y_test, to_label(test["vol_1y"], vcuts), results)

    # 3. Logistic regression
    logreg = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000))
    logreg.fit(X_train, y_train)
    evaluate("Logistic regression", y_test, logreg.predict(X_test), results)

    # 4. Random forest
    rf = RandomForestClassifier(
        n_estimators=300, min_samples_leaf=20, random_state=SEED, n_jobs=-1
    )
    rf.fit(X_train, y_train)
    rf_pred = rf.predict(X_test)
    evaluate("Random forest", y_test, rf_pred, results)

    print("\nRandom forest confusion matrix (rows = actual, cols = predicted):")
    cm = confusion_matrix(y_test, rf_pred, labels=CLASSES)
    print(pd.DataFrame(cm, index=CLASSES, columns=CLASSES))

    print("\nFeature importance (random forest):")
    imp = pd.Series(rf.feature_importances_, index=FEATURE_COLUMNS).sort_values(ascending=False)
    print(imp.round(3).to_string())

    # COVID slice: dates whose next-3-months window contains the crash
    crash = test[(test["as_of"] >= "2019-12-01") & (test["as_of"] <= "2020-03-31")]
    if len(crash):
        yc = crash["label"]
        print(f"\nCOVID slice ({len(crash)} rows, as_of 2019-12 to 2020-03):")
        print("  Random forest accuracy:", round(accuracy_score(yc, rf.predict(crash[FEATURE_COLUMNS])), 3))
        print("  Trailing-vol rule accuracy:", round(accuracy_score(yc, to_label(crash["vol_1y"], vcuts)), 3))

    # Save model + metadata
    (ROOT / "models").mkdir(exist_ok=True)
    joblib.dump({
        "model": rf,
        "feature_columns": FEATURE_COLUMNS,
        "classes": CLASSES,
        "score_cuts": cuts,
        "score_definition": "future_vol + abs(future_max_dd) over the next 63 trading days",
        "train_end": TRAIN_END,
    }, ROOT / "models" / "risk_model.joblib")
    with open(ROOT / "models" / "metrics.json", "w") as f:
        json.dump({"test_start": TEST_START, "results": results}, f, indent=2)
    print("\nSaved models/risk_model.joblib and models/metrics.json")


if __name__ == "__main__":
    main()