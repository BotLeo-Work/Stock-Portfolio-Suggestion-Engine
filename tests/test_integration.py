"""End-to-end: frozen data -> analytics -> optimizer -> service -> Flask page.

Integration branch only (Members 1 + 3, with 2 and 4 unchanged).
"""
from decimal import Decimal

import pytest

from portfolio_data import DatasetError, load_analysis
from portfolio_service import app as service_app

PROFILES = ("Conservative", "Balanced", "Growth")


@pytest.fixture(scope="module")
def service():
    app = service_app.create_real_app({"TESTING": True})
    return app.extensions["portfolio_service"]


@pytest.fixture
def client():
    return service_app.create_real_app({"TESTING": True}).test_client()


def test_adapter_builds_market_dataset():
    ds = service_app.load_real_dataset()
    analysis = load_analysis()
    assert ds.analysis is analysis
    assert ds.period == "2025-01-02 to 2025-12-31" == analysis.data_period
    assert ds.source == analysis.data_source and analysis.dataset_id in ds.source


@pytest.mark.parametrize("profile", PROFILES)
@pytest.mark.parametrize("amount", ["1000", "1234.57", "0.01", "999999999999.99"])
def test_results_use_real_data_and_add_up(service, profile, amount):
    amount = Decimal(amount)
    result = service.build_result(amount, profile)
    analysis = load_analysis()
    holdings = result["holdings"]

    assert len({h["ticker"] for h in holdings}) == 4
    assert len({h["sector"] for h in holdings}) >= 3
    assert sum(Decimal(str(h["allocation"])) for h in holdings) == amount
    assert sum(Decimal(str(h["weight"])) for h in holdings) == 1
    for h in holdings:
        i = analysis.tickers.index(h["ticker"])
        assert h["sector"] == analysis.sectors[i]
        assert h["company_name"] == analysis.company_names[i]
        assert float(h["historical_return"]) == pytest.approx(analysis.historical_returns[i],
                                                              abs=1e-12)
    four = [analysis.historical_returns[analysis.tickers.index(h["ticker"])] for h in holdings]
    assert float(result["equal_weight_return"]) == pytest.approx(sum(four) / 4, abs=1e-12)
    assert Decimal(str(result["decline_loss"])) == (amount * Decimal("0.10")).quantize(Decimal("0.01"))
    assert result["data_period"] == "2025-01-02 to 2025-12-31"
    assert analysis.dataset_id in result["data_source"]


def test_selections_match_module_1_verification(service):
    # Same holdings recorded in docs/module-1-verification.md.
    expected = {"Conservative": {"JNJ", "MSFT", "TSN", "BG"},
                "Balanced": {"GOOGL", "JNJ", "GS", "ABBV"},
                "Growth": {"GOOGL", "GS", "JNJ", "JPM"}}
    for profile, tickers in expected.items():
        assert set(service.selection(profile).tickers) == tickers


@pytest.mark.parametrize("profile", PROFILES)
def test_page_renders_real_results_without_demo_banner(client, profile):
    response = client.post("/suggest", data={"amount": "1000", "profile": profile})
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "2025-01-02 to 2025-12-31" in html
    assert "Interface preview" not in html
    assert "sha256:" in html


def test_invalid_input_is_still_a_form_error(client):
    assert client.post("/suggest", data={"amount": "-5", "profile": "Growth"}).status_code == 400


def test_dataset_error_becomes_503(monkeypatch):
    def broken():
        raise DatasetError("prices.csv not found")
    monkeypatch.setattr("portfolio_data.load_analysis", broken)
    client = service_app.create_real_app({"TESTING": True}).test_client()
    response = client.post("/suggest", data={"amount": "1000", "profile": "Growth"})
    assert response.status_code == 503
    assert "prices.csv" not in response.get_data(as_text=True)  # no internals leaked


def test_full_journey_runs_offline(monkeypatch):
    import socket

    def blocked(*args, **kwargs):
        raise AssertionError("network access attempted")
    monkeypatch.setattr(socket, "socket", blocked)
    monkeypatch.setattr(socket, "create_connection", blocked)
    load_analysis.cache_clear()  # force a fresh load with the network blocked
    client = service_app.create_real_app({"TESTING": True}).test_client()
    for profile in PROFILES:
        assert client.post("/suggest", data={"amount": "1000", "profile": profile}).status_code == 200
