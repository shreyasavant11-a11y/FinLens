from functools import lru_cache
from pathlib import Path
from typing import Iterable, List, Optional

import pandas as pd

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "historical_prices.csv"

# period string -> number of months to look back from the last available date
PERIOD_MONTHS = {
    "1mo": 1, "3mo": 3, "6mo": 6,
    "1y": 12, "2y": 24, "3y": 36, "5y": 60,
}


@lru_cache(maxsize=1)
def _load_all() -> pd.DataFrame:
    if not DATA_PATH.exists():
        raise FileNotFoundError(f"Price file not found: {DATA_PATH}")
    df = pd.read_csv(DATA_PATH, index_col="date", parse_dates=True)
    return df.sort_index()


def load_prices() -> pd.DataFrame:
    """Full price table (copy, so callers can't modify the cached data)."""
    return _load_all().copy()


def available_symbols() -> List[str]:
    return list(_load_all().columns)


def get_price_history(
    symbols: Iterable[str],
    period: str = "1y",
    benchmark: Optional[str] = None,
) -> pd.DataFrame:
    """Price table for the requested symbols (+ benchmark) over the period.

    Rows = dates, columns = symbols. Raises ValueError for unknown symbols
    or an unsupported period.
    """
    df = load_prices()

    wanted = list(dict.fromkeys(symbols))          # de-duplicate, keep order
    if benchmark and benchmark not in wanted:
        wanted.append(benchmark)

    missing = [s for s in wanted if s not in df.columns]
    if missing:
        raise ValueError(f"No price data available for: {missing}")

    df = df[wanted]

    period = period.strip().lower()
    if period != "max":
        if period not in PERIOD_MONTHS:
            raise ValueError(
                f"Unsupported period '{period}'. Use one of "
                f"{list(PERIOD_MONTHS) + ['max']}"
            )
        start = df.index.max() - pd.DateOffset(months=PERIOD_MONTHS[period])
        df = df[df.index >= start]

    return df


def get_latest_prices(symbols: Iterable[str]) -> pd.Series:
    """Most recent available price per symbol."""
    df = load_prices()
    symbols = list(dict.fromkeys(symbols))
    missing = [s for s in symbols if s not in df.columns]
    if missing:
        raise ValueError(f"No price data available for: {missing}")
    return df[symbols].iloc[-1]