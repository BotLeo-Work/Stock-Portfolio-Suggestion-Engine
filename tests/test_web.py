from decimal import Decimal

import pytest

from portfolio_web import ServiceUnavailable, create_app
from portfolio_web.demo import build_demo_result


@pytest.fixture
def client():
    return create_app({"TESTING": True}).test_client()


def test_home_is_accessible_and_has_required_inputs(client):
    response = client.get("/")
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    for text in ('name="amount"', 'name="profile"', "Conservative", "Balanced", "Growth", "Interface preview", "Educational information only"):
        assert text in html
    assert client.get("/static/style.css").status_code == 200


@pytest.mark.parametrize("profile", ["Conservative", "Balanced", "Growth"])
def test_results_show_required_sections(client, profile):
    response = client.post("/suggest", data={"amount": "1000", "profile": profile})
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    for text in (f"{profile} portfolio", "AAPL", "JPM", "ADM", "MRK", "Apple Inc.", "Financial Services", "Historical return", "100.00%", "$1,000.00", "Why this portfolio?", "25% in each", "If every stock falls 10%", "$100.00", "$900.00", "Synthetic example"):
        assert text in html


@pytest.mark.parametrize("amount", ["", " ", "abc", "-5", "0", "NaN", "Infinity", "1.234", "1e3", "1000000000001", "<script>alert(1)</script>"])
def test_invalid_amount_is_rejected_and_escaped(client, amount):
    response = client.post("/suggest", data={"amount": amount, "profile": "Growth"})
    assert response.status_code == 400
    html = response.get_data(as_text=True)
    assert 'role="alert"' in html
    assert '<option value="Growth" selected>' in html
    assert "<script>alert(1)</script>" not in html


def test_invalid_profile_and_missing_fields(client):
    assert client.post("/suggest", data={"amount": "100", "profile": "unknown"}).status_code == 400
    assert client.post("/suggest", data={}).status_code == 400


@pytest.mark.parametrize("amount", ["0.01", "7.03", "1000.01"])
@pytest.mark.parametrize("profile", ["Conservative", "Balanced", "Growth"])
def test_demo_allocations_and_known_arithmetic(amount, profile):
    result = build_demo_result(Decimal(amount), profile)
    assert sum(h["allocation"] for h in result["holdings"]) == Decimal(amount)
    assert sum(h["weight"] for h in result["holdings"]) == 1
    assert result["equal_weight_return"] == Decimal("0.05")
    assert result["decline_remaining"] == Decimal(amount) * Decimal("0.90")


def test_real_service_can_be_injected_without_demo_label():
    calls = []

    def service(amount, profile):
        calls.append((amount, profile))
        result = build_demo_result(amount, profile)
        result["data_period"] = "2025-01-02 to 2025-12-31"
        result["data_source"] = "Test provider"
        return result

    client = create_app({"TESTING": True, "DEMO_MODE": False, "RESULT_BUILDER": service}).test_client()
    response = client.post("/suggest", data={"amount": "1000.00", "profile": "Growth"})
    html = response.get_data(as_text=True)
    assert response.status_code == 200
    assert calls == [(Decimal("1000.00"), "Growth")]
    assert "Interface preview" not in html
    assert "Test provider" in html
    assert "$1,100.00" in html


@pytest.mark.parametrize("exception,status,visible", [
    (ValueError("Please check your amount."), 400, "Please check your amount."),
    (ServiceUnavailable("private source detail"), 503, "currently unavailable"),
    (RuntimeError("private source detail"), 500, "could not create"),
])
def test_service_failures_are_handled(exception, status, visible):
    def broken(amount, profile):
        raise exception
    client = create_app({"TESTING": True, "DEMO_MODE": False, "RESULT_BUILDER": broken}).test_client()
    response = client.post("/suggest", data={"amount": "1000", "profile": "Balanced"})
    html = response.get_data(as_text=True)
    assert response.status_code == status
    assert visible in html
    assert "private source detail" not in html
    assert 'value="1000"' in html


def test_missing_real_service_does_not_silently_use_demo():
    client = create_app({"TESTING": True, "DEMO_MODE": False}).test_client()
    response = client.post("/suggest", data={"amount": "1000", "profile": "Balanced"})
    assert response.status_code == 503
