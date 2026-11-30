"""Member 3: pure portfolio arithmetic. No Flask, optimizer, or I/O.

Conventions:
- Money is Decimal. It is rounded to cents only for final outputs, ROUND_HALF_UP.
- Returns and weights are Decimal fractions (0.10 means 10%) at full precision.
- Float inputs (optimizer weights, dataset returns) are converted with
  Decimal(str(x)), so 0.1 becomes Decimal("0.1"), not its binary expansion.
- Display units (cents, basis points) are split by largest remainder so totals
  are exact; ties go to the alphabetically first ticker, so output is repeatable.
"""
from decimal import Decimal, ROUND_FLOOR, ROUND_HALF_UP, localcontext
import math

import numpy as np

CENT = Decimal("0.01")
BASIS_POINTS = 10_000  # 1 basis point = 0.01%, the smallest step the UI shows
DECLINE_RATE = Decimal("0.10")
# $1 trillion in cents is 15 digits; times a 17-digit weight needs about 32.
_PRECISION = 50


def to_decimal(value) -> Decimal:
    """Convert a finite number (including numpy floats) to Decimal."""
    if isinstance(value, bool):
        raise ValueError("Expected a number, not a boolean.")
    result = value if isinstance(value, Decimal) else Decimal(str(float(value)))
    if not result.is_finite():
        raise ValueError("Expected a finite number.")
    return result


def round_money(value: Decimal) -> Decimal:
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def distribute_units(total_units: int, weights, tickers) -> list[int]:
    """Split whole units in proportion to weights; the parts sum to total_units.

    Each part is floor(exact share) or one more. Weights are normalized by their
    sum, so a 1e-12 solver residual cannot leave a unit unassigned.
    """
    weights = [to_decimal(w) for w in weights]
    tickers = list(tickers)
    if not weights or len(weights) != len(tickers):
        raise ValueError("Provide one weight per ticker.")
    if isinstance(total_units, bool) or not isinstance(total_units, int) or total_units < 0:
        raise ValueError("Units must be a non-negative whole number.")
    if any(w < 0 for w in weights) or sum(weights) <= 0:
        raise ValueError("Weights must be non-negative with a positive total.")
    with localcontext(prec=_PRECISION):
        total = sum(weights)
        exact = [Decimal(total_units) * w / total for w in weights]
        units = [int(x.to_integral_value(rounding=ROUND_FLOOR)) for x in exact]
        order = sorted(range(len(units)), key=lambda i: (-(exact[i] - units[i]), tickers[i]))
    for i in order[:total_units - sum(units)]:
        units[i] += 1
    return units


def amount_to_cents(amount: Decimal) -> int:
    cents = amount.scaleb(2)
    if cents != cents.to_integral_value():
        raise ValueError("Amount must have at most two decimal places.")
    return int(cents)


def allocate_amount(amount: Decimal, weights, tickers) -> list[Decimal]:
    """Dollar allocations rounded to cents that sum exactly to amount."""
    cents = distribute_units(amount_to_cents(amount), weights, tickers)
    return [Decimal(c).scaleb(-2) for c in cents]


def display_weights(weights, tickers) -> list[Decimal]:
    """Weights in whole basis points; shown to two decimals they total 100.00%."""
    points = distribute_units(BASIS_POINTS, weights, tickers)
    return [Decimal(p).scaleb(-4) for p in points]


def weighted_return(weights, returns) -> Decimal:
    """Historical portfolio return: sum of weight times stock return."""
    weights, returns = list(weights), list(returns)
    if len(weights) != len(returns):
        raise ValueError("Provide one return per weight.")
    with localcontext(prec=_PRECISION):
        return sum((to_decimal(w) * to_decimal(r) for w, r in zip(weights, returns)), Decimal(0))


def equal_weight_return(returns) -> Decimal:
    """Return of the same stocks held in equal shares (25% each for four)."""
    returns = [to_decimal(r) for r in returns]
    if not returns:
        raise ValueError("Provide at least one return.")
    with localcontext(prec=_PRECISION):
        return sum(returns) / len(returns)


def project_value(amount: Decimal, period_return: Decimal) -> Decimal:
    """Value of amount after period_return, rounded to cents."""
    with localcontext(prec=_PRECISION):
        return round_money(amount * (1 + to_decimal(period_return)))


def annualized_volatility(weights, covariance) -> Decimal:
    """sqrt(w' C w) for an annualized covariance; tiny negative rounding is clamped."""
    w = np.asarray([float(x) for x in weights], dtype=float)
    c = np.asarray(covariance, dtype=float)
    if c.shape != (len(w), len(w)):
        raise ValueError("Covariance must be square and match the weights.")
    variance = float(w @ c @ w)
    if not math.isfinite(variance):
        raise ValueError("Variance must be finite.")
    return to_decimal(math.sqrt(max(0.0, variance)))


def decline_scenario(amount: Decimal, rate: Decimal = DECLINE_RATE) -> tuple[Decimal, Decimal]:
    """Loss and remaining value if every holding falls by rate.

    Applies to the original amount. Remaining is amount minus the rounded loss,
    so the two always add back to amount exactly.
    """
    loss = round_money(amount * rate)
    return loss, amount - loss
