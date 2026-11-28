"""Temporary synthetic bridge to Member 4, not the final Member 3 service.

Keeps the real optimizer usable through the existing UI until Member 3 arrives.
All arithmetic uses unrounded weights; only presentation allocations are rounded.
"""
from decimal import Decimal, ROUND_FLOOR
from functools import lru_cache

from portfolio_web import ServiceUnavailable, create_app
from .demo_data import make_demo_analysis
from .strategy import STRATEGIES, OptimizationError, suggest_portfolio


def _distribute(total_units, weights, tickers):
    """Largest remainder; normalize float solver residual only for display."""
    exact = [Decimal(total_units) * w / sum(weights) for w in weights]
    units = [int(x.to_integral_value(rounding=ROUND_FLOOR)) for x in exact]
    order = sorted(range(len(weights)), key=lambda i: (-(exact[i] - units[i]), tickers[i]))
    for i in order[:total_units - sum(units)]:
        units[i] += 1
    return units


def make_preview_builder():
    # Each builder owns an isolated immutable-in-practice fixture and cache.
    analysis = make_demo_analysis()
    lookup = {t: i for i, t in enumerate(analysis.tickers)}

    @lru_cache(maxsize=3)
    def select(profile):
        try:
            return suggest_portfolio(analysis, profile)
        except OptimizationError as exc:
            raise ServiceUnavailable("No valid synthetic portfolio.") from exc

    def build_result(amount, profile):
        if (not isinstance(amount, Decimal) or not amount.is_finite()
                or not Decimal(0) < amount <= Decimal("1000000000000")
                or amount.as_tuple().exponent < -2):
            raise ValueError("Enter a positive USD amount up to $1 trillion with at most two decimal places.")
        if not isinstance(profile, str) or profile not in STRATEGIES:
            raise ValueError("Choose Conservative, Balanced, or Growth.")
        selection = select(profile)
        weights = [Decimal(str(w)) for w in selection.weights]
        returns = [Decimal(str(analysis.historical_returns[lookup[t]])) for t in selection.tickers]
        cents = _distribute(int(amount * 100), weights, selection.tickers)
        basis_points = _distribute(10000, weights, selection.tickers)
        holdings = []
        for n, ticker in enumerate(selection.tickers):
            i = lookup[ticker]
            holdings.append({
                "ticker": ticker, "company_name": analysis.company_names[i],
                "sector": analysis.sectors[i], "historical_return": returns[n],
                # Member 4 formats this display weight directly to two decimals.
                "weight": Decimal(basis_points[n]) / 10000,
                "raw_weight": weights[n], "allocation": Decimal(cents[n]) / 100,
                "reason": (f"Part of the selected four-stock combination for {profile}. "
                           f"Represents {analysis.sectors[i]}; its allocation was solved jointly "
                           "with the other holdings using synthetic returns and covariance."),
            })
        portfolio_return = sum(w * r for w, r in zip(weights, returns))
        equal_return = sum(returns) / 4
        return {
            "amount": amount, "profile": profile, "holdings": holdings,
            "portfolio_return": portfolio_return,
            "final_value": amount * (1 + portfolio_return),
            "equal_weight_return": equal_return,
            "equal_weight_final_value": amount * (1 + equal_return),
            "decline_loss": amount * Decimal(".10"),
            "decline_remaining": amount * Decimal(".90"),
            "explanation": "Optimized using invented inputs for integration testing. " + selection.explanation,
            "data_period": "Synthetic example — no historical dataset connected",
            "data_source": "Module 2 synthetic 16-stock fixture; not provider data",
        }
    return build_result


def create_preview_app():
    return create_app({
        "DEMO_MODE": True,
        "RESULT_BUILDER": make_preview_builder(),
        "DEMO_NOTICE": "The optimizer is connected to synthetic test inputs. Returns and sector labels are invented; the real historical dataset and final application service are not connected.",
    })
