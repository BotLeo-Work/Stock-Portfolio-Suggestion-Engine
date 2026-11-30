"""Per-stock analytics from a validated Dataset (docs/stock-analysis-contract.md).

Definitions, all over the dataset's common dates and in ``tickers`` order:

* Historical return = (final adj close - initial adj close) / initial adj close
* Daily return      = (p_t - p_{t-1}) / p_{t-1}   (simple, not log)
* Covariance        = sample covariance (ddof=1) of daily returns * 252
* Volatility        = sqrt(diagonal of covariance)

Formulas are written exactly as defined so hand-checked values match to the
last digit. Outputs are decimals (0.10 means 10%) and read-only arrays.
"""
from functools import lru_cache
from pathlib import Path

import numpy as np

from portfolio_optimizer.contracts import StockAnalysis

from .dataset import DEFAULT_DATA_DIR, DatasetError, load_dataset

TRADING_DAYS_PER_YEAR = 252


def historical_returns(prices):
    initial, final = prices[0], prices[-1]
    return (final - initial) / initial


def daily_returns(prices):
    previous = prices[:-1]
    return (prices[1:] - previous) / previous


def annualized_covariance(daily):
    cov = np.cov(daily, rowvar=False, ddof=1) * TRADING_DAYS_PER_YEAR
    cov = np.atleast_2d(cov)
    # np.cov is symmetric up to rounding; make it exact for the optimizer's check.
    return (cov + cov.T) / 2


def analyze_stocks(dataset):
    """Return a fully populated StockAnalysis for a validated Dataset."""
    prices = np.asarray(dataset.prices, dtype=np.float64)
    n_dates, n_stocks = prices.shape if prices.ndim == 2 else (0, 0)
    if n_stocks != len(dataset.tickers) or len(dataset.dates) != n_dates:
        raise DatasetError("Price table shape does not match tickers and dates.")
    if n_dates < 3:
        # Two daily returns is the minimum for a sample covariance (ddof=1).
        raise DatasetError(f"Need at least 3 dates for analytics, got {n_dates}.")

    history = historical_returns(prices)
    daily = daily_returns(prices)
    covariance = annualized_covariance(daily)
    volatility = np.sqrt(np.diag(covariance))

    for name, values in (("historical returns", history), ("daily returns", daily),
                         ("covariance", covariance), ("volatility", volatility)):
        if not np.isfinite(values).all():
            raise DatasetError(f"Computed {name} contain non-finite values.")
    for array in (history, daily, covariance, volatility):
        array.setflags(write=False)

    return StockAnalysis(
        tickers=tuple(dataset.tickers),
        company_names=tuple(dataset.company_names),
        sectors=tuple(dataset.sectors),
        historical_returns=history,
        covariance=covariance,
        volatility=volatility,
        daily_returns=daily,
        dates=tuple(dataset.dates),
        data_period=dataset.data_period,
        data_source=dataset.data_source,
        dataset_id=dataset.dataset_id,
    )


def load_analysis(data_dir=DEFAULT_DATA_DIR):
    """Load, validate and analyse the frozen dataset once; reuse thereafter.

    This is the entry point for Member 3's service. The result is immutable, so
    one shared instance is safe across requests. Failures (``DatasetError``)
    are not cached; the next call retries. Call ``load_analysis.cache_clear()``
    after deliberately replacing ``data/``, and key any selection cache on
    ``analysis.dataset_id``.
    """
    return _cached_analysis(str(Path(data_dir).resolve()))


@lru_cache(maxsize=4)
def _cached_analysis(resolved_dir):
    return analyze_stocks(load_dataset(resolved_dir))


load_analysis.cache_clear = _cached_analysis.cache_clear
