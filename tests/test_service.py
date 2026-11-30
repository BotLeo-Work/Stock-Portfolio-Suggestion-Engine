from dataclasses import replace
from datetime import date
from decimal import Decimal
import threading
import time

import numpy as np
import pytest

from portfolio_optimizer import OptimizationError, StockAnalysis, suggest_portfolio
from portfolio_service import MarketDataset, PortfolioService, validate_amount, validate_profile
from portfolio_service import calculations as calc
from portfolio_service.app import create_service_app, create_synthetic_app
from portfolio_web import PROFILES, ServiceUnavailable

# Pool deliberately not in ticker order, so position-based lookups would fail.
POOL = StockAnalysis(
    tickers=("ZED", "BAC", "MSFT", "ADM", "PFE", "AAPL"),
    company_names=("Zed Corp", "Bank of America", "Microsoft", "Archer-Daniels-Midland", "Pfizer", "Apple"),
    sectors=("Tech", "Finance", "Tech", "Agriculture", "Health", "Tech"),
    historical_returns=np.array([.30, .05, .20, .02, -.04, .12]),
    covariance=np.diag([.09, .02, .05, .01, .03, .04]) + .001,
)
DATASET = MarketDataset(POOL, "Test provider, frozen snapshot v1", date(2025, 1, 2), date(2025, 12, 31))
CONTRACT_KEYS = {"amount", "profile", "holdings", "portfolio_return", "final_value",
                 "equal_weight_return", "equal_weight_final_value", "decline_loss",
                 "decline_remaining", "explanation", "data_period", "data_source"}
HOLDING_KEYS = {"ticker", "company_name", "sector", "historical_return", "weight",
                "allocation", "reason", "raw_weight"}


class Counting:
    """Wraps a callable and records calls."""
    def __init__(self, func):
        self.func, self.calls = func, []

    def __call__(self, *args):
        self.calls.append(args)
        return self.func(*args)


def make_service(dataset=DATASET, optimizer=suggest_portfolio):
    loader, optimizer = Counting(lambda: dataset), Counting(optimizer)
    return PortfolioService(loader, optimizer), loader, optimizer


@pytest.fixture(scope="module")
def service():
    return make_service()[0]


@pytest.mark.parametrize("profile", PROFILES)
@pytest.mark.parametrize("amount", ["0.01", "7.03", "1000.01", "1000000000000"])
def test_result_matches_web_contract(service, profile, amount):
    result = service(Decimal(amount), profile)
    assert CONTRACT_KEYS <= set(result)
    assert result["amount"] == Decimal(amount) and result["profile"] == profile
    holdings = result["holdings"]
    assert len(holdings) == 4 and all(HOLDING_KEYS <= set(h) for h in holdings)
    assert len({h["ticker"] for h in holdings}) == 4
    assert len({h["sector"] for h in holdings}) >= 3
    assert sum(h["allocation"] for h in holdings) == Decimal(amount)
    assert sum(h["weight"] for h in holdings) == 1
    assert all(.1 - 1e-8 <= h["raw_weight"] <= .4 + 1e-8 for h in holdings)
    for key in ("amount", "final_value", "equal_weight_final_value", "decline_loss", "decline_remaining"):
        assert result[key].as_tuple().exponent == -2, key
    assert result["data_period"] == "2025-01-02 to 2025-12-31"
    assert result["data_source"] == "Test provider, frozen snapshot v1"


@pytest.mark.parametrize("profile", PROFILES)
def test_holdings_are_looked_up_by_ticker_not_position(service, profile):
    for h in service(Decimal("1000"), profile)["holdings"]:
        i = POOL.tickers.index(h["ticker"])
        assert h["company_name"] == POOL.company_names[i]
        assert h["sector"] == POOL.sectors[i]
        assert h["historical_return"] == calc.to_decimal(POOL.historical_returns[i])
        assert float(h["volatility"]) == pytest.approx(POOL.covariance[i, i] ** .5)


@pytest.mark.parametrize("profile", PROFILES)
def test_performance_comparison_and_decline(service, profile):
    amount = Decimal("1000.01")
    result = service(amount, profile)
    selection = service.selection(profile)
    h = result["holdings"]
    # Full-precision optimizer weights drive performance, not the rounded display weights.
    assert [x["raw_weight"] for x in h] == [calc.to_decimal(w) for w in selection.weights]
    assert result["portfolio_return"] == sum(x["raw_weight"] * x["historical_return"] for x in h)
    assert float(result["portfolio_return"]) == pytest.approx(selection.historical_return)
    assert result["final_value"] == calc.round_money(amount * (1 + result["portfolio_return"]))
    assert float(result["portfolio_volatility"]) == pytest.approx(selection.annualized_variance ** .5)
    # Equal weight: the same four stocks at 25% each.
    assert result["equal_weight_return"] == sum(x["historical_return"] for x in h) / 4
    assert result["equal_weight_final_value"] == calc.round_money(amount * (1 + result["equal_weight_return"]))
    # Decline applies to the original amount, not the projected final value.
    assert (result["decline_loss"], result["decline_remaining"]) == (Decimal("100.00"), Decimal("900.01"))
    assert "25% each" in result["explanation"]


def test_conservative_is_no_riskier_than_equal_weight(service):
    # The equal split is feasible for the optimizer, so minimum variance cannot be worse.
    result = service(Decimal("1000"), "Conservative")
    assert result["portfolio_volatility"] <= result["equal_weight_volatility"] + Decimal("1e-9")


def test_growth_reasons_describe_bounds_and_ranks(service):
    # Best sector-valid Growth set: ZED and MSFT at 40%, BAC and ADM at 10%.
    result = service(Decimal("1000"), "Growth")
    by_ticker = {h["ticker"]: h for h in result["holdings"]}
    assert set(by_ticker) == {"ADM", "BAC", "MSFT", "ZED"}
    assert by_ticker["ZED"]["allocation"] == Decimal("400.00")
    assert "#1 of 6, highest first" in by_ticker["ZED"]["reason"]
    assert "40% per-stock maximum" in by_ticker["ZED"]["reason"]
    assert "10% per-stock minimum" in by_ticker["ADM"]["reason"]
    # .4*.30 + .4*.20 + .1*.05 + .1*.02; solver weights carry ~1e-17 float residue.
    assert float(result["portfolio_return"]) == pytest.approx(.207, abs=1e-12)
    assert result["final_value"] == Decimal("1207.00")


def test_results_are_deterministic(service):
    assert service(Decimal("123.45"), "Balanced") == make_service()[0](Decimal("123.45"), "Balanced")


@pytest.mark.parametrize("amount,expected", [
    (Decimal("1000"), Decimal("1000.00")), (Decimal("1.100"), Decimal("1.10")),
    (25, Decimal("25.00")), ("  7.03 ", Decimal("7.03")), ("1e3", Decimal("1000.00")),
    (Decimal("1000000000000"), Decimal("1000000000000.00")), ("0.01", Decimal("0.01")),
])
def test_valid_amounts_are_normalized_to_cents(amount, expected):
    assert validate_amount(amount) == expected
    assert validate_amount(amount).as_tuple().exponent == -2


@pytest.mark.parametrize("amount", [
    Decimal("NaN"), Decimal("sNaN"), Decimal("Infinity"), Decimal("0"), Decimal("-0"), Decimal("-1"),
    Decimal("1.001"), Decimal("1000000000000.01"), "1E+13", 1000.0, True, None, "", "abc", "$5", [1],
])
def test_invalid_amounts_are_rejected(amount):
    with pytest.raises(ValueError, match="positive USD amount"):
        validate_amount(amount)


@pytest.mark.parametrize("profile", ["", "growth", "GROWTH", " Growth", "Aggressive", None, 1])
def test_invalid_profiles_are_rejected(profile):
    with pytest.raises(ValueError, match="Choose Conservative, Balanced, or Growth"):
        validate_profile(profile)


@pytest.mark.parametrize("amount,profile", [(Decimal("0"), "Growth"), (Decimal("100"), "growth")])
def test_invalid_input_is_rejected_before_any_data_work(amount, profile):
    service, loader, optimizer = make_service()
    with pytest.raises(ValueError):
        service(amount, profile)
    assert loader.calls == [] and optimizer.calls == []


def test_dataset_loads_once_and_each_profile_optimizes_once():
    service, loader, optimizer = make_service()
    for _ in range(3):
        for amount in ("0.01", "7.03", "1000.01"):
            for profile in PROFILES:
                service(Decimal(amount), profile)
    assert len(loader.calls) == 1
    assert sorted(call[1] for call in optimizer.calls) == sorted(PROFILES)


def test_reload_keeps_cache_for_same_data_and_discards_it_for_new_data():
    current = {"dataset": DATASET}
    optimizer = Counting(suggest_portfolio)
    service = PortfolioService(lambda: current["dataset"], optimizer)
    before = service(Decimal("1000"), "Growth")

    # A fresh but identical copy has the same fingerprint, so nothing is recomputed.
    current["dataset"] = replace(DATASET, analysis=replace(POOL, covariance=POOL.covariance.copy()))
    assert service.reload() is False
    assert service(Decimal("1000"), "Growth") == before
    assert len(optimizer.calls) == 1

    # Different returns: cache dropped, new selection computed from the new data.
    changed = replace(POOL, historical_returns=np.array([.01, .40, .02, .03, .35, .04]))
    current["dataset"] = replace(DATASET, analysis=changed)
    assert service.reload() is True
    after = service(Decimal("1000"), "Growth")
    assert len(optimizer.calls) == 2
    assert {h["ticker"] for h in after["holdings"]} >= {"BAC", "PFE"}
    assert after["portfolio_return"] != before["portfolio_return"]


def test_concurrent_first_requests_run_the_optimizer_once():
    def slow(analysis, profile):
        time.sleep(.05)
        return suggest_portfolio(analysis, profile)
    service, _, optimizer = make_service(optimizer=slow)
    results, errors = [], []

    def request():
        try:
            results.append(service(Decimal("1000"), "Balanced"))
        except Exception as exc:  # pragma: no cover - reported below
            errors.append(exc)
    threads = [threading.Thread(target=request) for _ in range(8)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert errors == [] and len(results) == 8
    assert len(optimizer.calls) == 1
    assert all(r == results[0] for r in results)


@pytest.mark.parametrize("error", [OptimizationError("private: 0 candidates"), ValueError("private: bad data")])
def test_optimizer_failures_become_service_unavailable_and_are_not_cached(error):
    attempts = []

    def flaky(analysis, profile):
        attempts.append(profile)
        if len(attempts) == 1:
            raise error
        return suggest_portfolio(analysis, profile)
    service = PortfolioService(lambda: DATASET, flaky)
    with pytest.raises(ServiceUnavailable) as info:
        service(Decimal("1000"), "Growth")
    # OptimizationError is a ValueError; it must not reach the web layer as one (that is a 400).
    assert not isinstance(info.value, ValueError)
    assert "private" not in str(info.value)
    assert service(Decimal("1000"), "Growth")["profile"] == "Growth"
    assert attempts == ["Growth", "Growth"]


def test_invalid_dataset_is_reported_as_unavailable():
    asymmetric = replace(POOL, covariance=np.triu(np.ones((6, 6))))
    with pytest.raises(ServiceUnavailable):
        make_service(replace(DATASET, analysis=asymmetric))[0](Decimal("1000"), "Growth")
    two_sectors = replace(POOL, sectors=("Tech",) * 3 + ("Finance",) * 3)
    with pytest.raises(ServiceUnavailable):
        make_service(replace(DATASET, analysis=two_sectors))[0](Decimal("1000"), "Growth")


@pytest.mark.parametrize("loader", [
    lambda: (_ for _ in ()).throw(FileNotFoundError("private path")),
    lambda: POOL,  # wrong type: a bare StockAnalysis without provenance
])
def test_loader_failures_become_service_unavailable_and_are_retried(loader):
    calls = Counting(loader)
    service = PortfolioService(calls)
    for _ in range(2):
        with pytest.raises(ServiceUnavailable):
            service(Decimal("1000"), "Growth")
    assert len(calls.calls) == 2


def test_selection_that_does_not_match_dataset_is_an_internal_error():
    def wrong(analysis, profile):
        return replace(suggest_portfolio(analysis, profile), tickers=("NOPE", "BAC", "MSFT", "ADM"))
    with pytest.raises(RuntimeError):
        make_service(optimizer=wrong)[0](Decimal("1000"), "Growth")


@pytest.mark.parametrize("kwargs", [
    {"source": " "}, {"source": None},
    {"first_date": date(2025, 1, 2), "last_date": None},
    {"first_date": date(2025, 12, 31), "last_date": date(2025, 1, 2)},
    {"first_date": "2025-01-02", "last_date": "2025-12-31"},
])
def test_market_dataset_validation(kwargs):
    with pytest.raises(ValueError):
        replace(DATASET, **kwargs)


def test_market_dataset_requires_stock_analysis():
    with pytest.raises(TypeError):
        MarketDataset(analysis="not an analysis", source="x")


def test_synthetic_dataset_is_labelled():
    assert MarketDataset(POOL, "Synthetic").period == "Synthetic example — no historical dates"


# --- Integration with Member 2's optimizer and Member 4's Flask interface ---

@pytest.fixture(scope="module")
def synthetic_client():
    return create_synthetic_app({"TESTING": True}).test_client()


@pytest.mark.parametrize("profile", PROFILES)
def test_synthetic_app_runs_full_pipeline_with_banner(synthetic_client, profile):
    response = synthetic_client.post("/suggest", data={"amount": "1000.01", "profile": profile})
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    for text in ("Interface preview", "invented test inputs", f"{profile} portfolio",
                 "Synthetic example", "100.00%", "$1,000.01", "$900.01", "$100.00",
                 "25% each", "per-stock"):
        assert text in html, text


def test_real_mode_app_shows_provenance_without_banner():
    client = create_service_app(lambda: DATASET, config={"TESTING": True}).test_client()
    response = client.post("/suggest", data={"amount": "1000", "profile": "Growth"})
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    for text in ("Zed Corp", "Test provider, frozen snapshot v1", "2025-01-02 to 2025-12-31",
                 "$400.00", "+20.70%", "$1,207.00", "$900.00"):
        assert text in html, text
    assert "Interface preview" not in html


def test_app_returns_503_without_leaking_details_when_data_is_unavailable():
    def broken():
        raise OSError("private dataset path")
    client = create_service_app(broken, config={"TESTING": True}).test_client()
    response = client.post("/suggest", data={"amount": "1000", "profile": "Growth"})
    assert response.status_code == 503
    assert b"private" not in response.data
    assert b'value="1000"' in response.data
