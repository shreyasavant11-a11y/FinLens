from pathlib import Path
import yfinance as yf

SYMBOLS = [
    "RELIANCE.NS", "TCS.NS", "INFY.NS", "HDFCBANK.NS", "ICICIBANK.NS",
    "ITC.NS", "SBIN.NS", "HINDUNILVR.NS", "LT.NS", "BHARTIARTL.NS",
]
BENCHMARK = "^NSEI"
START = "2007-01-01"   # includes the 2020 COVID crash, needed for crisis-aware risk

tickers = SYMBOLS + [BENCHMARK]

raw = yf.download(tickers, start=START, auto_adjust=True, progress=False)
prices = raw["Close"].copy()

# Keep column order exactly as requested
prices = prices[tickers]

# Missing-price rule (tell Member 3): forward-fill gaps, then drop any
# leading rows where a column has no data yet.
prices = prices.dropna(how="all").ffill().dropna()

prices.index.name = "date"
out = Path(__file__).parent / "historical_prices.csv"
prices.round(2).to_csv(out)

print(f"Saved {out}")
print(f"Shape: {prices.shape}")
print(f"From {prices.index.min().date()} to {prices.index.max().date()}")