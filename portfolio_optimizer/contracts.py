"""Shared contract: all numeric arrays use exactly the order in tickers."""
from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class StockAnalysis:
    tickers: tuple[str, ...]
    company_names: tuple[str, ...]
    sectors: tuple[str, ...]
    historical_returns: np.ndarray  # decimal first-to-last returns, NOT daily means
    covariance: np.ndarray  # daily return sample covariance multiplied by 252

    # Optional Member 1 outputs (see docs/stock-analysis-contract.md). The
    # optimizer ignores them; synthetic fixtures may leave them as None.
    volatility: np.ndarray | None = None  # sqrt(diag(covariance)), annualized
    daily_returns: np.ndarray | None = None  # simple returns, shape (len(dates) - 1, n)
    dates: tuple[str, ...] | None = None  # ISO trading dates the prices cover
    data_period: str | None = None  # "YYYY-MM-DD to YYYY-MM-DD", for display
    data_source: str | None = None  # provider, price field, retrieval, dataset_id
    dataset_id: str | None = None  # "sha256:<12 hex>"; use as the cache key


@dataclass(frozen=True)
class PortfolioSelection:
    tickers: tuple[str, ...]
    weights: tuple[float, ...]  # full precision; do not round before evaluation
    profile: str
    objective_name: str
    objective_value: float  # natural objective (max for balanced/growth)
    historical_return: float
    annualized_variance: float
    explanation: str
    eligible_candidates: int
    failed_candidates: int
