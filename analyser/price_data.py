"""
Fetch post-earnings price movement data using yfinance.
"""
from __future__ import annotations

from datetime import datetime, timedelta
import yfinance as yf


def get_post_earnings_return(ticker: str, earnings_date: str) -> dict:
    """
    Fetch 1-day and 5-day price returns for a ticker following an earnings date.

    Parameters
    ----------
    ticker : str
        Stock ticker symbol (e.g. 'AAPL').
    earnings_date : str
        Date of earnings release in 'YYYY-MM-DD' format.

    Returns
    -------
    dict with keys:
        - date        : earnings date
        - price_open  : opening price on earnings date
        - price_1d    : closing price 1 trading day after
        - price_5d    : closing price 5 trading days after
        - return_1d   : 1-day percentage return
        - return_5d   : 5-day percentage return
        - price_series: list of {date, close} for plotting (5 days)
    """
    ticker = ticker.upper().strip()
    t = yf.Ticker(ticker)

    try:
        base_dt = datetime.strptime(earnings_date, "%Y-%m-%d")
    except ValueError:
        return _empty_result(ticker, earnings_date)

    # Download enough trading days after earnings
    fetch_start = base_dt - timedelta(days=3)
    fetch_end   = base_dt + timedelta(days=14)

    hist = t.history(
        start=fetch_start.strftime("%Y-%m-%d"),
        end=fetch_end.strftime("%Y-%m-%d"),
        auto_adjust=True,
    )

    if hist.empty:
        return _empty_result(ticker, earnings_date)

    # Normalise index to dates
    hist.index = hist.index.tz_localize(None) if hist.index.tzinfo else hist.index
    hist.index = hist.index.normalize()

    # Find the first trading day on or after earnings_date
    trading_days = hist.index.tolist()
    base_day = None
    for d in trading_days:
        if d.date() >= base_dt.date():
            base_day = d
            break

    if base_day is None:
        return _empty_result(ticker, earnings_date)

    base_idx = trading_days.index(base_day)

    price_open = float(hist.loc[base_day, "Open"]) if "Open" in hist.columns else float(hist.loc[base_day, "Close"])

    def _close_at(offset: int) -> float | None:
        idx = base_idx + offset
        if 0 <= idx < len(trading_days):
            return float(hist.loc[trading_days[idx], "Close"])
        return None

    price_1d = _close_at(1)
    price_5d = _close_at(5)

    return_1d = ((price_1d - price_open) / price_open * 100) if price_1d else None
    return_5d = ((price_5d - price_open) / price_open * 100) if price_5d else None

    # Build price series for chart (days 0-5 relative to earnings)
    price_series = []
    for i in range(7):
        idx = base_idx + i
        if 0 <= idx < len(trading_days):
            day = trading_days[idx]
            price_series.append({
                "date": day.strftime("%Y-%m-%d"),
                "close": float(hist.loc[day, "Close"]),
                "day_offset": i,
            })

    return {
        "ticker": ticker,
        "date": earnings_date,
        "price_open": price_open,
        "price_1d": price_1d,
        "price_5d": price_5d,
        "return_1d": round(return_1d, 2) if return_1d is not None else None,
        "return_5d": round(return_5d, 2) if return_5d is not None else None,
        "price_series": price_series,
    }


def _empty_result(ticker: str, date: str) -> dict:
    return {
        "ticker": ticker,
        "date": date,
        "price_open": None,
        "price_1d": None,
        "price_5d": None,
        "return_1d": None,
        "return_5d": None,
        "price_series": [],
    }
