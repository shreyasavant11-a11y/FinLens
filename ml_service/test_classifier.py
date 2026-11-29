from services.market_data import get_price_history
from services.risk_engine import compute_portfolio_metrics
from services.risk_classifier import classify_portfolio, build_explanation


def run(label, quantities, period="1y"):
    prices = get_price_history(list(quantities), period=period, benchmark="^NSEI")
    metrics = compute_portfolio_metrics(prices, quantities)
    result = classify_portfolio(quantities)

    probs = result["probabilities"]
    print(f"\n=== {label} ===")
    print("Level:", result["risk_level"])
    print("Probabilities:", {k: round(v, 3) for k, v in probs.items()},
          "| sum =", round(sum(probs.values()), 6))
    for line in build_explanation(result["risk_level"], probs, metrics):
        print(" -", line)


run("100% RELIANCE", {"RELIANCE.NS": 10})
run("Mixed: RELIANCE 10, TCS 5, INFY 8", {"RELIANCE.NS": 10, "TCS.NS": 5, "INFY.NS": 8})
run("Diversified, 5y period",
    {"RELIANCE.NS": 10, "TCS.NS": 5, "HDFCBANK.NS": 8, "ITC.NS": 40, "LT.NS": 6},
    period="5y")

try:
    classify_portfolio({"FAKE.NS": 1})
    print("\nFAIL: unknown symbol accepted")
except ValueError as e:
    print("\nOK: unknown symbol rejected ->", e)