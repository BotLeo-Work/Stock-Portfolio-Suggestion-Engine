"""StockAnalysis optional fields stay backward compatible with the optimizer."""
from dataclasses import FrozenInstanceError, replace

import numpy as np
import pytest

from portfolio_optimizer import StockAnalysis, suggest_portfolio
from portfolio_optimizer.demo_data import make_demo_analysis

OPTIONAL = ("volatility", "daily_returns", "dates", "data_period", "data_source", "dataset_id")


def test_optional_fields_default_to_none():
    analysis = make_demo_analysis()
    assert all(getattr(analysis, name) is None for name in OPTIONAL)


def test_original_five_positional_fields_unchanged():
    a = StockAnalysis(("A",), ("A co",), ("Tech",), np.array([.1]), np.array([[.04]]))
    assert (a.tickers, a.sectors) == (("A",), ("Tech",))


def test_optimizer_result_unaffected_by_optional_fields():
    base = make_demo_analysis()
    n = len(base.tickers)
    filled = replace(
        base, volatility=np.sqrt(np.diag(base.covariance)),
        daily_returns=np.zeros((2, n)), dates=("2025-01-02", "2025-01-03", "2025-01-06"),
        data_period="2025-01-02 to 2025-01-06", data_source="test", dataset_id="sha256:0")
    for profile in ("Conservative", "Balanced", "Growth"):
        assert suggest_portfolio(filled, profile) == suggest_portfolio(base, profile)


def test_still_frozen():
    with pytest.raises(FrozenInstanceError):
        make_demo_analysis().dataset_id = "x"
