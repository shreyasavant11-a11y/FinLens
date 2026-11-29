from services.market_data import (
    available_symbols, get_price_history, get_latest_prices,
)

print("Symbols:", available_symbols())

df = get_price_history(["RELIANCE.NS", "TCS.NS"], period="1y", benchmark="^NSEI")
print("\n1y history shape:", df.shape)
print("Columns:", df.columns.tolist())
print("Range:", df.index.min().date(), "->", df.index.max().date())
print(df.tail(3))

print("\nLatest prices:")
print(get_latest_prices(["RELIANCE.NS", "TCS.NS"]))

full = get_price_history(["RELIANCE.NS"], period="max")
print("\nMax period starts:", full.index.min().date())

for label, fn in [
    ("unknown symbol", lambda: get_price_history(["FAKE.NS"])),
    ("bad period", lambda: get_price_history(["TCS.NS"], period="10d")),
]:
    try:
        fn()
        print(f"FAIL: {label} was accepted")
    except ValueError as e:
        print(f"OK: {label} rejected -> {e}")