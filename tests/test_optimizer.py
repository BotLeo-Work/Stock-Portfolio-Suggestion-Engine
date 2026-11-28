from dataclasses import replace
from types import SimpleNamespace
import numpy as np
import pytest
from portfolio_optimizer import StockAnalysis, suggest_portfolio, OptimizationError
from portfolio_optimizer.demo_data import make_demo_analysis
from portfolio_optimizer import strategy


def fixture4(returns=None, covariance=None):
    return StockAnalysis(("A", "B", "C", "D"), ("A co", "B co", "C co", "D co"),
                         ("Tech", "Finance", "Agriculture", "Health"),
                         np.array([.1, .2, .3, .4] if returns is None else returns),
                         np.eye(4) * .04 if covariance is None else covariance)


@pytest.mark.parametrize("profile", strategy.STRATEGIES)
def test_constraints(profile):
    a = make_demo_analysis()
    s = suggest_portfolio(a, profile)
    assert len(set(s.tickers)) == 4
    assert len({a.sectors[a.tickers.index(t)] for t in s.tickers}) >= 3
    assert sum(s.weights) == pytest.approx(1, abs=1e-8)
    assert all(.1 - 1e-8 <= w <= .4 + 1e-8 for w in s.weights)
    assert s.eligible_candidates > 1
    assert s.failed_candidates == 0


def test_conservative_known_optimum():
    # Equal independent variances: sum(w**2) is minimized by 1/4 each.
    s = suggest_portfolio(fixture4(), "Conservative")
    assert s.weights == pytest.approx([.25] * 4, abs=1e-6)
    assert s.annualized_variance == pytest.approx(.01)


def test_growth_known_optimum():
    # Put the extra 60% into the two highest returns, respecting the 40% cap.
    s = suggest_portfolio(fixture4(), "Growth")
    assert s.weights == pytest.approx([.1, .1, .4, .4], abs=1e-6)
    assert s.historical_return == pytest.approx(.31)


def test_balanced_known_optimum():
    # With covariance = .1 I, stationarity gives w_i=(R_i-lambda)/.6.
    a = fixture4([.12, .18, .24, .30], np.eye(4) * .1)
    s = suggest_portfolio(a, "Balanced")
    assert s.weights == pytest.approx([.1, .2, .3, .4], abs=1e-6)
    assert s.objective_value == pytest.approx(.15)


def test_conservative_variance_no_greater_than_growth():
    a = make_demo_analysis()
    assert suggest_portfolio(a, "Conservative").annualized_variance <= suggest_portfolio(a, "Growth").annualized_variance + 1e-8


def test_tie_and_input_order():
    a = StockAnalysis(("E", "D", "C", "B", "A"), ("E", "D", "C", "B", "A"),
                      ("Tech", "Health", "Agriculture", "Finance", "Tech"), np.zeros(5), np.eye(5))
    assert suggest_portfolio(a, "Growth").tickers == ("A", "B", "C", "D")
    b = replace(a, tickers=a.tickers[::-1], company_names=a.company_names[::-1],
                sectors=a.sectors[::-1], historical_returns=a.historical_returns[::-1],
                covariance=a.covariance[::-1, ::-1])
    assert suggest_portfolio(a, "Balanced") == suggest_portfolio(b, "Balanced")


def test_selection_against_all_growth_alternatives():
    # Independent exact linear optimum for each feasible 4-stock subset.
    from itertools import combinations
    a = make_demo_analysis()
    values = []
    for ix in combinations(range(len(a.tickers)), 4):
        if len({a.sectors[i] for i in ix}) >= 3:
            r = sorted(a.historical_returns[list(ix)])
            values.append(.1 * r[0] + .1 * r[1] + .4 * r[2] + .4 * r[3])
    assert suggest_portfolio(a, "Growth").historical_return == pytest.approx(max(values))


@pytest.mark.parametrize("success,weights", [
    (False, [.25]*4), (True, [.5,.2,.2,.1]), (True, [.2]*4),
    (True, [float("nan")]*4), (True, [.25]*3),
])
def test_failed_or_invalid_solver_rejected(monkeypatch, success, weights):
    monkeypatch.setattr(strategy, "minimize", lambda *a, **k: SimpleNamespace(success=success, x=weights))
    with pytest.raises(OptimizationError, match="1 solver failures"):
        suggest_portfolio(fixture4(), "Balanced")


def test_skip_one_failure(monkeypatch):
    original = strategy.minimize
    calls = 0
    def sometimes(*args, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 1:
            raise RuntimeError("simulated solver failure")
        return original(*args, **kwargs)
    monkeypatch.setattr(strategy, "minimize", sometimes)
    assert suggest_portfolio(make_demo_analysis(), "Growth").failed_candidates == 1


@pytest.mark.parametrize("changes", [
    {"historical_returns": np.array([np.nan]*4)},
    {"covariance": -np.eye(4)}, {"covariance": np.ones((3,3))},
    {"tickers": ("A", "A", "C", "D")}, {"sectors": ("",)*4},
    {"covariance": np.triu(np.ones((4,4)))},
])
def test_invalid_analysis(changes):
    with pytest.raises(ValueError):
        suggest_portfolio(replace(fixture4(), **changes), "Growth")


def test_no_diverse_combination():
    with pytest.raises(OptimizationError, match="0 sector-eligible"):
        suggest_portfolio(replace(fixture4(), sectors=("Tech",)*4), "Growth")


@pytest.mark.parametrize("profile", ["", "aggressive", None])
def test_invalid_profile(profile):
    with pytest.raises(ValueError, match="Choose"):
        suggest_portfolio(fixture4(), profile)




def test_demo_stock_pool_and_group_mapping():
    analysis = make_demo_analysis()
    expected = {
        "Tech": {"AAPL", "MSFT", "NVDA", "GOOGL"},
        "Finance": {"JPM", "BAC", "WFC", "GS"},
        "Agriculture": {"DE", "ADM", "TSN", "BG"},
        "Health": {"JNJ", "PFE", "MRK", "ABBV"},
    }
    assert len(analysis.tickers) == len(set(analysis.tickers)) == 16
    assert set(analysis.sectors) == set(expected)
    for group, tickers in expected.items():
        assert {t for t, g in zip(analysis.tickers, analysis.sectors) if g == group} == tickers


@pytest.mark.parametrize("profile", strategy.STRATEGIES)
def test_exactly_three_groups_are_allowed(profile):
    analysis = replace(fixture4(), sectors=("Tech", "Tech", "Finance", "Agriculture"))
    selection = suggest_portfolio(analysis, profile)
    assert len(selection.tickers) == 4
    assert selection.eligible_candidates == 1


@pytest.mark.parametrize("profile", strategy.STRATEGIES)
def test_two_groups_are_rejected(profile):
    analysis = replace(fixture4(), sectors=("Tech", "Tech", "Finance", "Finance"))
    with pytest.raises(OptimizationError, match="0 sector-eligible"):
        suggest_portfolio(analysis, profile)
