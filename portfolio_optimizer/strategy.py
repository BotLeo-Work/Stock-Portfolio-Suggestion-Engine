"""Member 2: constrained portfolio optimization, independent of Flask."""
from abc import ABC, abstractmethod
from itertools import combinations
import numpy as np
from scipy.optimize import minimize
from .contracts import StockAnalysis, PortfolioSelection

BOUND_TOL = 1e-8
TIE_TOL = 1e-10


class OptimizationError(ValueError):
    """No eligible candidate produced a validated allocation."""


class Strategy(ABC):
    @abstractmethod
    def loss(self, w, returns, covariance):
        """Loss to minimize; maximization objectives are negated."""

    @abstractmethod
    def gradient(self, w, returns, covariance):
        pass


class ConservativeStrategy(Strategy):
    name = "Minimize annualized variance"
    explanation = "Seeks the lowest historical portfolio volatility within the rules."
    sign = 1

    def loss(self, w, returns, covariance):
        return float(w @ covariance @ w)

    def gradient(self, w, returns, covariance):
        return 2 * covariance @ w


class BalancedStrategy(Strategy):
    name = "Maximize historical return minus 3 times annualized variance"
    explanation = "Trades some historical return for lower historical volatility using a variance penalty of 3."
    sign = -1

    def loss(self, w, returns, covariance):
        return float(3 * (w @ covariance @ w) - w @ returns)

    def gradient(self, w, returns, covariance):
        return 6 * covariance @ w - returns


class GrowthStrategy(Strategy):
    name = "Maximize historical return"
    explanation = "Prioritizes historical return within the same diversification limits."
    sign = -1

    def loss(self, w, returns, covariance):
        return float(-w @ returns)

    def gradient(self, w, returns, covariance):
        return -returns


STRATEGIES = {
    "conservative": ConservativeStrategy(),
    "balanced": BalancedStrategy(),
    "growth": GrowthStrategy(),
}


def _validated_arrays(analysis):
    n = len(analysis.tickers)
    if n < 4 or len(set(analysis.tickers)) != n:
        raise ValueError("Provide at least four distinct tickers.")
    for name in ("tickers", "company_names", "sectors"):
        values = getattr(analysis, name)
        if len(values) != n or any(not isinstance(v, str) or not v.strip() for v in values):
            raise ValueError(f"{name} must contain one nonblank string per ticker.")
    r = np.asarray(analysis.historical_returns, dtype=float)
    c = np.asarray(analysis.covariance, dtype=float)
    if r.shape != (n,) or c.shape != (n, n):
        raise ValueError("Returns and covariance must match ticker order and dimensions.")
    if not np.isfinite(r).all() or not np.isfinite(c).all():
        raise ValueError("Returns and covariance must be finite.")
    if not np.allclose(c, c.T, atol=1e-12, rtol=0):
        raise ValueError("Covariance must be symmetric.")
    c = (c + c.T) / 2
    if np.linalg.eigvalsh(c).min() < -1e-12:
        raise ValueError("Covariance must be positive semidefinite.")
    return r, c


def suggest_portfolio(analysis: StockAnalysis, profile: str) -> PortfolioSelection:
    """Enumerate sector-valid groups; compare independently recomputed losses.

    Equivalent group objectives within 1e-10 keep the lexicographically first
    ticker tuple. Identical inputs use identical sorted solver input and x0.
    Solver feasibility is checked to 1e-8; weights are never silently repaired.
    """
    if not isinstance(profile, str) or profile not in STRATEGIES:
        raise ValueError("Choose conservative, balanced, or growth.")
    returns, covariance = _validated_arrays(analysis)
    strategy = STRATEGIES[profile]
    order = sorted(range(len(analysis.tickers)), key=lambda i: analysis.tickers[i])
    best = None
    eligible = failed = 0
    for indices in combinations(order, 4):
        if len({analysis.sectors[i] for i in indices}) < 3:
            continue
        eligible += 1
        idx = list(indices)
        r, c = returns[idx], covariance[np.ix_(idx, idx)]
        try:
            result = minimize(
                strategy.loss, np.full(4, 0.25), args=(r, c),
                jac=strategy.gradient, method="SLSQP", bounds=[(0.1, 0.4)] * 4,
                constraints=[{"type": "eq", "fun": lambda w: w.sum() - 1,
                              "jac": lambda w: np.ones(4)}],
                options={"ftol": 1e-12, "maxiter": 1000},
            )
            w = np.asarray(result.x, dtype=float)
            valid = (result.success and w.shape == (4,) and np.isfinite(w).all()
                     and abs(w.sum() - 1) <= BOUND_TOL
                     and np.all(w >= 0.1 - BOUND_TOL)
                     and np.all(w <= 0.4 + BOUND_TOL))
            loss = strategy.loss(w, r, c) if valid else float("nan")
        except (ValueError, FloatingPointError, RuntimeError):
            valid, loss = False, float("nan")
        if not valid or not np.isfinite(loss):
            failed += 1
            continue
        if best is None or loss < best[0] - TIE_TOL:
            best = (loss, indices, w.copy(), float(w @ r), float(w @ c @ w))
    if best is None:
        raise OptimizationError(
            f"No valid portfolio found: {eligible} sector-eligible combinations, "
            f"{failed} solver failures. At least four stocks across three sectors are required."
        )
    loss, indices, w, portfolio_return, variance = best
    sectors = len({analysis.sectors[i] for i in indices})
    explanation = (f"{strategy.explanation} Selected four stocks across {sectors} sectors, "
                   "with 10–40% per stock and 100% total allocation. "
                   f"Compared {eligible - failed} validated candidates; skipped {failed} failed candidates. "
                   "Diversification does not eliminate losses. Historical optimization does not predict future returns.")
    return PortfolioSelection(
        tuple(analysis.tickers[i] for i in indices), tuple(float(x) for x in w),
        profile, strategy.name, strategy.sign * loss, portfolio_return,
        max(0.0, variance), explanation, eligible, failed,
    )
