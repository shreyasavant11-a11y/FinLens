from pathlib import Path
import yfinance as yf

SYMBOLS = [
    "RELIANCE.NS", "TCS.NS", "INFY.NS", "HDFCBANK.NS", "ICICIBANK.NS",
    "ITC.NS", "SBIN.NS", "HINDUNILVR.NS", "LT.NS", "BHARTIARTL.NS",
]
START = "2007-01-01"

raw = yf.download(SYMBOLS, start=START, auto_adjust=True, progress=False)
prices = raw["Close"][SYMBOLS].copy()

# Fill gaps inside each stock's history only (leading blanks stay blank)
prices = prices.dropna(how="all").ffill()

print("First available date per stock:")
print(prices.apply(lambda s: s.first_valid_index().date()))

# Keep only dates where every stock has data
prices = prices.dropna()
prices.index.name = "date"

out = Path(__file__).parent / "training_prices.csv"
prices.round(2).to_csv(out)
print(f"\nSaved {out}")
print("Shape:", prices.shape)
print("From", prices.index.min().date(), "to", prices.index.max().date())