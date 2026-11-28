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
