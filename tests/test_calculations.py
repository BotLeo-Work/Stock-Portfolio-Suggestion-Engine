from decimal import Decimal

import numpy as np
import pytest

from portfolio_service import calculations as calc

TICKERS = ["A", "B", "C", "D"]
AMOUNTS = ["0.01", "0.05", "7.03", "1000.01", "999999999999.99", "1000000000000"]
WEIGHTS = [
    [.25] * 4,
    [.1, .2, .3, .4],
    [1 / 3, 1 / 3, 1 / 6, 1 / 6],
    [.4, .4, .1, .1 - 1e-12],          # solver residual: sums to just under 1
    [.2681, .3647, .2051, .1621],
    [.39999999999999997, .1, .4, .1],  # real optimizer output
]


@pytest.mark.parametrize("amount", AMOUNTS)
@pytest.mark.parametrize("weights", WEIGHTS)
def test_allocations_sum_exactly_and_stay_within_a_cent(amount, weights):
    amount = Decimal(amount)
    allocations = calc.allocate_amount(amount, weights, TICKERS)
    assert sum(allocations) == amount
    assert all(a.as_tuple().exponent == -2 and a >= 0 for a in allocations)
    total = sum(calc.to_decimal(w) for w in weights)
    for allocation, weight in zip(allocations, weights):
        assert abs(allocation - amount * calc.to_decimal(weight) / total) < calc.CENT


@pytest.mark.parametrize("weights", WEIGHTS)
def test_display_weights_total_exactly_100_percent(weights):
    shown = calc.display_weights(weights, TICKERS)
    assert sum(shown) == 1
    assert sum(Decimal(f"{w * 100:.2f}") for w in shown) == 100


def test_largest_remainder_known_split():
    # 3333.33, 3333.33, 1666.67, 1666.67 bp: the two .67 remainders get the extra units.
    assert calc.distribute_units(10000, [1 / 3, 1 / 3, 1 / 6, 1 / 6], TICKERS) == [3333, 3333, 1667, 1667]
    assert calc.allocate_amount(Decimal("0.01"), [.25] * 4, TICKERS) == [Decimal("0.01")] + [Decimal("0.00")] * 3


def test_equal_remainders_go_to_alphabetically_first_ticker():
    assert calc.distribute_units(1, [.25] * 4, ["D", "C", "B", "A"]) == [0, 0, 0, 1]
    assert calc.distribute_units(3, [.25] * 4, ["D", "C", "B", "A"]) == [0, 1, 1, 1]


@pytest.mark.parametrize("units,weights,tickers", [
    (100, [.5, .5], ["A"]),               # mismatched lengths
    (100, [], []),                        # nothing to split
    (100, [.5, -.1, .6], ["A", "B", "C"]),
    (100, [0, 0], ["A", "B"]),
    (100, [float("nan"), .5], ["A", "B"]),
    (-1, [.5, .5], ["A", "B"]),
    (1.5, [.5, .5], ["A", "B"]),
    (True, [.5, .5], ["A", "B"]),
])
def test_distribute_rejects_invalid_input(units, weights, tickers):
    with pytest.raises(ValueError):
        calc.distribute_units(units, weights, tickers)


def test_amount_with_fractional_cents_is_rejected():
    with pytest.raises(ValueError):
        calc.allocate_amount(Decimal("1.001"), [.25] * 4, TICKERS)


def test_weighted_and_equal_weight_returns_known_values():
    assert calc.weighted_return([.1, .2, .3, .4], [.1, .2, .3, .4]) == Decimal("0.30")
    assert calc.weighted_return([.4, .1, .4, .1], [.21, .16, .18, .15]) == Decimal("0.187")
    assert calc.equal_weight_return([.12, -.03, .16, .21]) == Decimal("0.115")
    with pytest.raises(ValueError):
        calc.weighted_return([.5, .5], [.1])


def test_to_decimal_uses_printed_value_and_rejects_bad_numbers():
    assert calc.to_decimal(np.float64(.12)) == Decimal("0.12")
    assert calc.to_decimal(0.1) == Decimal("0.1")
    for bad in (float("nan"), float("inf"), Decimal("NaN"), True):
        with pytest.raises(ValueError):
            calc.to_decimal(bad)


def test_project_value_rounds_half_up_to_cents():
    assert calc.project_value(Decimal("1.00"), Decimal("0.125")) == Decimal("1.13")
    assert calc.project_value(Decimal("1000"), Decimal("-0.1")) == Decimal("900.00")
    assert calc.project_value(Decimal("1000.01"), Decimal("0.187")) == Decimal("1187.01")


@pytest.mark.parametrize("amount", AMOUNTS)
def test_decline_parts_add_back_to_the_original_amount(amount):
    amount = Decimal(amount)
    loss, remaining = calc.decline_scenario(amount)
    assert loss + remaining == amount
    assert loss == calc.round_money(amount * Decimal("0.10"))


def test_decline_known_values():
    assert calc.decline_scenario(Decimal("0.05")) == (Decimal("0.01"), Decimal("0.04"))
    assert calc.decline_scenario(Decimal("1000.01")) == (Decimal("100.00"), Decimal("900.01"))
    assert calc.decline_scenario(Decimal("1000"), Decimal("0.25")) == (Decimal("250.00"), Decimal("750.00"))


def test_annualized_volatility_known_values():
    assert float(calc.annualized_volatility([.25] * 4, np.eye(4) * .04)) == pytest.approx(.1)
    # .25*.04 + .25*.09 + 2*.25*.02 = .0425
    two = np.array([[.04, .02], [.02, .09]])
    assert float(calc.annualized_volatility([.5, .5], two)) == pytest.approx(.0425 ** .5)
    assert calc.annualized_volatility([.5, .5], np.zeros((2, 2))) == 0
    with pytest.raises(ValueError):
        calc.annualized_volatility([.5, .5], np.eye(3))
