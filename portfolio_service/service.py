"""Member 3: application service between the data, the optimizer, and the web UI.

    dataset loader (Member 1) -> suggest_portfolio (Member 2) -> calculations -> dict (Member 4)

PortfolioService is the ``build_result(amount, profile) -> dict`` callable that
Member 4's ``create_app`` accepts as RESULT_BUILDER. It validates input for any
caller, loads the dataset once, caches one optimizer selection per profile, and
discards those selections when a reload brings different data.

Errors follow docs/web-service-contract.md: bad input raises ValueError with a
safe message (HTTP 400); data or optimizer problems raise ServiceUnavailable
(HTTP 503) and are logged here, so internal details never reach the page.
"""
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
import hashlib
import logging
import threading

import numpy as np

from portfolio_optimizer import PortfolioSelection, StockAnalysis, suggest_portfolio
from portfolio_web import PROFILES, ServiceUnavailable
from . import calculations as calc

log = logging.getLogger(__name__)

MAX_AMOUNT = Decimal("1000000000000")
AMOUNT_ERROR = "Enter a positive USD amount up to $1 trillion with at most two decimal places."
PROFILE_ERROR = "Choose Conservative, Balanced, or Growth."
# Member 2's per-stock bounds (strategy.py), used here only to word the reasons.
WEIGHT_MIN, WEIGHT_MAX = 0.10, 0.40
_AT_BOUND = 1e-6


@dataclass(frozen=True)
class MarketDataset:
    """What Member 1's loader returns: the analysis plus provenance for the page.

    first_date/last_date are the first and last common trading dates. Leave both
    None only for synthetic test data, which has no real period.
    """
    analysis: StockAnalysis
    source: str  # provider and frozen dataset identifier
    first_date: date | None = None
    last_date: date | None = None

    def __post_init__(self):
        if not isinstance(self.analysis, StockAnalysis):
            raise TypeError("analysis must be a StockAnalysis.")
        if not isinstance(self.source, str) or not self.source.strip():
            raise ValueError("source must name the provider and dataset.")
        dates = (self.first_date, self.last_date)
        if dates != (None, None):
            if not all(isinstance(d, date) for d in dates):
                raise ValueError("Give both first_date and last_date, or neither.")
            if not self.first_date < self.last_date:
                raise ValueError("first_date must be before last_date.")

    @property
    def period(self) -> str:
        if self.first_date is None:
            return "Synthetic example — no historical dates"
        return f"{self.first_date.isoformat()} to {self.last_date.isoformat()}"


def fingerprint(analysis: StockAnalysis) -> str:
    """Content hash: equal data gives an equal fingerprint, so caches can be reused."""
    digest = hashlib.sha256()
    for part in (analysis.tickers, analysis.company_names, analysis.sectors):
        digest.update(repr(tuple(part)).encode())
    for values in (analysis.historical_returns, analysis.covariance):
        array = np.ascontiguousarray(values, dtype=float)
        digest.update(repr(array.shape).encode())
        digest.update(array.tobytes())
    return digest.hexdigest()


def validate_amount(amount) -> Decimal:
    """Accept Decimal, int, or a numeric string; return the amount in cents precision.

    Floats are refused because binary rounding can change cents.
    """
    if isinstance(amount, (bool, float)) or not isinstance(amount, (Decimal, int, str)):
        raise ValueError(AMOUNT_ERROR)
    try:
        value = Decimal(amount.strip() if isinstance(amount, str) else amount)
    except InvalidOperation:
        raise ValueError(AMOUNT_ERROR) from None
    if (not value.is_finite() or not Decimal(0) < value <= MAX_AMOUNT
            or value != value.quantize(calc.CENT)):
        raise ValueError(AMOUNT_ERROR)
    return value.quantize(calc.CENT)


def validate_profile(profile) -> str:
    if not isinstance(profile, str) or profile not in PROFILES:
        raise ValueError(PROFILE_ERROR)
    return profile


class PortfolioService:
    """Thread-safe ``build_result`` with a dataset cache and per-profile selection cache."""

    def __init__(self, load_dataset, optimizer=suggest_portfolio):
        self._load_dataset = load_dataset
        self._optimizer = optimizer
        self._lock = threading.RLock()
        self._dataset = None
        self._fingerprint = None
        self._selections = {}

    def __call__(self, amount, profile) -> dict:
        return self.build_result(amount, profile)

    def build_result(self, amount, profile) -> dict:
        # Validate first, so bad input never triggers data loading or optimization.
        amount = validate_amount(amount)
        profile = validate_profile(profile)
        dataset, selection = self._dataset_and_selection(profile)
        return assemble_result(amount, profile, dataset, selection)

    def dataset(self) -> MarketDataset:
        with self._lock:
            if self._dataset is None:
                self._install(*self._fetch())
            return self._dataset

    def selection(self, profile) -> PortfolioSelection:
        return self._dataset_and_selection(validate_profile(profile))[1]

    def reload(self) -> bool:
        """Reload the dataset. Returns True if it changed and selections were discarded."""
        with self._lock:
            return self._install(*self._fetch())

    def warm(self) -> None:
        """Optionally precompute every profile, e.g. at startup."""
        for profile in PROFILES:
            self.selection(profile)

    def _fetch(self):
        try:
            dataset = self._load_dataset()
            if not isinstance(dataset, MarketDataset):
                raise TypeError("Dataset loader must return a MarketDataset.")
            return dataset, fingerprint(dataset.analysis)
        except Exception as exc:
            log.exception("Market dataset could not be loaded")
            raise ServiceUnavailable("Market dataset unavailable.") from exc

    def _install(self, dataset, new_fingerprint) -> bool:
        changed = new_fingerprint != self._fingerprint
        if changed:
            self._selections.clear()
        self._dataset, self._fingerprint = dataset, new_fingerprint
        return changed

    def _dataset_and_selection(self, profile):
        # One lock for load + lookup keeps the selection paired with its dataset
        # and makes concurrent first requests run the optimizer only once.
        with self._lock:
            dataset = self.dataset()
            selection = self._selections.get(profile)
            if selection is None:
                try:
                    selection = self._optimizer(dataset.analysis, profile)
                except ValueError as exc:
                    # OptimizationError and Member 2's data checks are ValueErrors.
                    # They describe the dataset, not the user's input, so this is a 503.
                    log.exception("Optimizer failed for profile %s", profile)
                    raise ServiceUnavailable("No valid portfolio for the current dataset.") from exc
                _check_selection(selection, dataset.analysis, profile)
                self._selections[profile] = selection  # failures are never cached
            return dataset, selection


def _check_selection(selection, analysis, profile):
    tickers = tuple(selection.tickers)
    if (selection.profile != profile or len(tickers) != 4 or len(set(tickers)) != 4
            or len(selection.weights) != 4 or not set(tickers) <= set(analysis.tickers)):
        raise RuntimeError("Optimizer returned a selection that does not match the dataset.")


def assemble_result(amount: Decimal, profile: str, dataset: MarketDataset,
                    selection: PortfolioSelection) -> dict:
    """Build Member 4's result mapping from a validated amount and a selection."""
    analysis = dataset.analysis
    position = {ticker: i for i, ticker in enumerate(analysis.tickers)}
    # Look up the selected stocks by ticker; selection order differs from pool order.
    rows = [position[ticker] for ticker in selection.tickers]
    tickers = list(selection.tickers)
    pool_returns = np.asarray(analysis.historical_returns, dtype=float)
    pool_covariance = np.asarray(analysis.covariance, dtype=float)
    pool_volatility = np.sqrt(np.clip(np.diag(pool_covariance), 0, None))
    covariance = pool_covariance[np.ix_(rows, rows)]

    raw_weights = [calc.to_decimal(w) for w in selection.weights]
    returns = [calc.to_decimal(pool_returns[i]) for i in rows]
    allocations = calc.allocate_amount(amount, raw_weights, tickers)
    shown_weights = calc.display_weights(raw_weights, tickers)

    # Performance uses full-precision weights; rounded values are display only.
    portfolio_return = calc.weighted_return(raw_weights, returns)
    equal_return = calc.equal_weight_return(returns)
    portfolio_volatility = calc.annualized_volatility(selection.weights, covariance)
    equal_volatility = calc.annualized_volatility([0.25] * 4, covariance)
    decline_loss, decline_remaining = calc.decline_scenario(amount)

    pool_size = len(analysis.tickers)
    holdings = []
    for n, i in enumerate(rows):
        return_rank = 1 + int(np.sum(pool_returns > pool_returns[i]))
        volatility_rank = 1 + int(np.sum(pool_volatility < pool_volatility[i]))
        holdings.append({
            "ticker": tickers[n],
            "company_name": analysis.company_names[i],
            "sector": analysis.sectors[i],
            "historical_return": returns[n],
            "volatility": calc.to_decimal(pool_volatility[i]),
            "weight": shown_weights[n],      # basis points; the UI formats this
            "raw_weight": raw_weights[n],    # optimizer value used in calculations
            "allocation": allocations[n],
            "reason": _reason(profile, analysis.sectors[i], returns[n], return_rank,
                              pool_volatility[i], volatility_rank, pool_size,
                              selection.weights[n], shown_weights[n]),
        })

    return {
        "amount": amount,
        "profile": profile,
        "holdings": holdings,
        "portfolio_return": portfolio_return,
        "final_value": calc.project_value(amount, portfolio_return),
        "portfolio_volatility": portfolio_volatility,
        "equal_weight_return": equal_return,
        "equal_weight_final_value": calc.project_value(amount, equal_return),
        "equal_weight_volatility": equal_volatility,
        "decline_rate": calc.DECLINE_RATE,
        "decline_loss": decline_loss,
        "decline_remaining": decline_remaining,
        "explanation": _explanation(selection, portfolio_return - equal_return,
                                    portfolio_volatility - equal_volatility),
        "data_period": dataset.period,
        "data_source": dataset.source,
    }


def _percent(value) -> str:
    return f"{float(value) * 100:.2f}%"


def _reason(profile, sector, stock_return, return_rank, volatility, volatility_rank,
            pool_size, raw_weight, shown_weight) -> str:
    if raw_weight >= WEIGHT_MAX - _AT_BOUND:
        weight = f"The {profile} optimization placed it at the 40% per-stock maximum."
    elif raw_weight <= WEIGHT_MIN + _AT_BOUND:
        weight = f"The {profile} optimization held it at the 10% per-stock minimum."
    else:
        weight = (f"The {profile} optimization set it to {_percent(shown_weight)}, "
                  "inside the 10–40% per-stock limits.")
    return (f"Represents {sector}. Historical return {_percent(stock_return)} "
            f"(#{return_rank} of {pool_size}, highest first); annualized volatility "
            f"{_percent(volatility)} (#{volatility_rank} of {pool_size}, lowest first). {weight}")


def _explanation(selection, return_change, volatility_change) -> str:
    return (f"{selection.explanation} Compared with the same four stocks at 25% each, "
            f"these weights change historical return by {float(return_change) * 100:+.2f} "
            f"and annualized volatility by {float(volatility_change) * 100:+.2f} percentage points.")
