"""analyze_stocks(): hand-calculated answers (acceptance criterion 2) + real data.

Hand example (two stocks, four dates):

    A: 100, 110, 99, 108.9   daily  .10, -.10, .10   historical (108.9-100)/100 = .089
    B:  50,  50, 55,  55     daily  0,   .10,  0     historical (55-50)/50     = .10

Both daily means are 1/30. Deviations: A = 2/30, -4/30, 2/30; B = -1/30, 2/30, -1/30.
Sample (n-1 = 2) variances and covariance, then x 252:
    var A  = (4+16+4)/900/2 = 1/75   -> 3.36
    var B  = (1+4+1)/900/2  = 1/300  -> 0.84
    cov AB = (-2-8-2)/900/2 = -1/150 -> -1.68
Volatility: sqrt(3.36), sqrt(0.84).
"""
from types import MappingProxyType

import numpy as np
import pytest

from portfolio_data import Dataset, DatasetError, analyze_stocks, load_dataset
from portfolio_data.dataset import DEFAULT_DATA_DIR
from portfolio_optimizer import suggest_portfolio

PROVENANCE = MappingProxyType({
    "source": "Hand example", "price_field": "Adj Close",
    "retrieved_at_utc": "2026-11-30T00:00:00+00:00", "dataset_id": "sha256:000000000000"})


def make_dataset(prices, tickers=("A", "B"), sectors=None):
    prices = np.array(prices, dtype=np.float64)
    dates = tuple(f"2025-01-{d:02d}" for d in range(2, 2 + len(prices)))
    return Dataset(tickers=tuple(tickers), company_names=tuple(f"{t} Inc." for t in tickers),
                   sectors=sectors or tuple(f"S{i}" for i in range(len(tickers))),
                   dates=dates, prices=prices, provenance=PROVENANCE, cleaning=())


HAND = make_dataset([[100, 50], [110, 50], [99, 55], [108.9, 55]])


def test_hand_calculated_historical_returns():
    a = analyze_stocks(HAND)
    assert a.historical_returns == pytest.approx([0.089, 0.10], rel=1e-12)
    # Exactly the agreed formula, bit for bit.
    assert a.historical_returns[0] == (108.9 - 100.0) / 100.0
    assert a.historical_returns[1] == (55.0 - 50.0) / 50.0


def test_hand_calculated_daily_returns():
    a = analyze_stocks(HAND)
    assert a.daily_returns.shape == (3, 2)
    assert a.daily_returns == pytest.approx(np.array([[.10, 0], [-.10, .10], [.10, 0]]),
                                            abs=1e-12)


def test_hand_calculated_covariance_and_volatility():
    a = analyze_stocks(HAND)
    assert a.covariance == pytest.approx(np.array([[3.36, -1.68], [-1.68, 0.84]]), rel=1e-9)
    assert a.volatility == pytest.approx([np.sqrt(3.36), np.sqrt(0.84)], rel=1e-9)


def test_covariance_matches_an_independent_loop():
    rng = np.random.default_rng(165)
    prices = 100 * np.cumprod(1 + rng.normal(0, .02, (30, 5)), axis=0)
    a = analyze_stocks(make_dataset(prices, tickers=tuple("ABCDE")))
    r = [[(prices[t][i] - prices[t - 1][i]) / prices[t - 1][i] for i in range(5)]
         for t in range(1, 30)]
    m = len(r)
    means = [sum(row[i] for row in r) / m for i in range(5)]
    for i in range(5):
        for j in range(5):
            manual = sum((row[i] - means[i]) * (row[j] - means[j]) for row in r) / (m - 1)
            assert a.covariance[i, j] == pytest.approx(manual * 252, rel=1e-12)


def test_carries_metadata_and_provenance():
    a = analyze_stocks(HAND)
    assert (a.tickers, a.company_names, a.sectors) == (("A", "B"), ("A Inc.", "B Inc."),
                                                      ("S0", "S1"))
    assert a.dates == HAND.dates
    assert a.data_period == "2025-01-02 to 2025-01-05"
    assert a.dataset_id == "sha256:000000000000"
    assert "Hand example (Adj Close)" in a.data_source


def test_outputs_are_read_only_and_exactly_symmetric():
    a = analyze_stocks(HAND)
    for array in (a.historical_returns, a.daily_returns, a.covariance, a.volatility):
        with pytest.raises(ValueError):
            array.flat[0] = 0.0
    assert (a.covariance == a.covariance.T).all()


def test_rejects_too_few_dates():
    with pytest.raises(DatasetError, match="at least 3 dates"):
        analyze_stocks(make_dataset([[100, 50], [110, 50]]))


def test_rejects_shape_mismatch():
    bad = make_dataset([[100, 50], [110, 50], [99, 55]], tickers=("A", "B", "C"),
                       sectors=("S0", "S1", "S2"))
    with pytest.raises(DatasetError, match="shape"):
        analyze_stocks(bad)


# --- real committed dataset -----------------------------------------------------

@pytest.fixture(scope="module")
def real():
    dataset = load_dataset()
    return dataset, analyze_stocks(dataset)


def test_real_analysis_follows_definitions(real):
    dataset, a = real
    p = dataset.prices
    assert (a.historical_returns == (p[-1] - p[0]) / p[0]).all()
    assert a.daily_returns.shape == (len(dataset.dates) - 1, 16)
    assert a.covariance.shape == (16, 16)
    assert np.linalg.eigvalsh(a.covariance).min() > 0  # full rank with 249 returns
    assert (a.volatility == np.sqrt(np.diag(a.covariance))).all()
    assert a.dates == dataset.dates and a.dataset_id == dataset.dataset_id


def test_load_analysis_is_cached_and_clearable(tmp_path):
    from portfolio_data import load_analysis
    load_analysis.cache_clear()
    first = load_analysis()
    assert load_analysis() is first
    assert load_analysis(str(DEFAULT_DATA_DIR) + "/.") is first  # same resolved folder
    assert first.dataset_id == load_dataset().dataset_id
    assert first.daily_returns is not None and first.volatility is not None
    load_analysis.cache_clear()
    assert load_analysis() is not first


def test_load_analysis_does_not_cache_failures(tmp_path):
    from portfolio_data import load_analysis
    for name in ("prices.csv", "metadata.csv", "provenance.json"):
        (tmp_path / name).write_bytes((DEFAULT_DATA_DIR / name).read_bytes())
    (tmp_path / "prices.csv").rename(tmp_path / "hidden.csv")
    with pytest.raises(DatasetError):
        load_analysis(tmp_path)
    (tmp_path / "hidden.csv").rename(tmp_path / "prices.csv")
    assert len(load_analysis(tmp_path).tickers) == 16
    load_analysis.cache_clear()


@pytest.mark.parametrize("profile", ["Conservative", "Balanced", "Growth"])
def test_real_analysis_is_accepted_by_optimizer(real, profile):
    _, a = real
    selection = suggest_portfolio(a, profile)
    chosen = [a.sectors[a.tickers.index(t)] for t in selection.tickers]
    assert len(set(selection.tickers)) == 4 and len(set(chosen)) >= 3
    assert sum(selection.weights) == pytest.approx(1, abs=1e-8)
