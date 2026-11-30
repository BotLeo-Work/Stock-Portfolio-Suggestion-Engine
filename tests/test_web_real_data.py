"""Member 4 acceptance: real service results render complete, accurate table rows."""
from decimal import Decimal
from html.parser import HTMLParser

import pytest

from portfolio_data import load_dataset
from portfolio_service.app import create_real_app


class StockRows(HTMLParser):
    """Read the four visible stock rows, independent of template whitespace."""
    def __init__(self):
        super().__init__()
        self.in_body = False
        self.rows = []
        self.row = None
        self.cell = None

    def handle_starttag(self, tag, attrs):
        if tag == "tbody":
            self.in_body = True
        if self.in_body and tag == "tr":
            self.row = []
        if self.in_body and tag in ("td", "th"):
            self.cell = []

    def handle_data(self, text):
        if self.cell is not None:
            self.cell.append(text)

    def handle_endtag(self, tag):
        if self.in_body and tag in ("td", "th"):
            self.row.append(" ".join(" ".join(self.cell).split()))
            self.cell = None
        if self.in_body and tag == "tr":
            self.rows.append(self.row)
        if tag == "tbody":
            self.in_body = False


@pytest.fixture(scope="module")
def real_app():
    return create_real_app({"TESTING": True})


def money(value):
    return f"${value:,.2f}"


@pytest.mark.parametrize("profile", ("Conservative", "Balanced", "Growth"))
def test_real_table_and_comparisons_match_frozen_prices(real_app, profile):
    amount = Decimal("1234.57")
    result = real_app.extensions["portfolio_service"].build_result(amount, profile)
    response = real_app.test_client().post("/suggest", data={"amount": str(amount), "profile": profile})
    assert response.status_code == 200
    html = response.get_data(as_text=True)
    parser = StockRows()
    parser.feed(html)
    assert len(parser.rows) == 4
    dataset = load_dataset()
    independent_returns = []
    for cells, holding in zip(parser.rows, result["holdings"]):
        assert len(cells) == 4
        i = dataset.tickers.index(holding["ticker"])
        assert holding["ticker"] in cells[0]
        assert dataset.company_names[i] in cells[0]
        assert dataset.sectors[i] in cells[0]
        r = (dataset.prices[-1, i] - dataset.prices[0, i]) / dataset.prices[0, i]
        independent_returns.append(Decimal(str(float(r))))
        expected_return = f"{'+' if r > 0 else ''}{r * 100:,.2f}%"
        assert cells[1] == expected_return
        assert cells[2] == f"{holding['weight'] * 100:,.2f}%"
        assert cells[3] == money(holding["allocation"])
    assert sum(Decimal(cells[3].replace('$', '').replace(',', '')) for cells in parser.rows) == amount
    assert sum(Decimal(cells[2].replace('%', '')) for cells in parser.rows) == 100
    assert money(result["final_value"]) in html
    equal_return = sum(independent_returns) / 4
    assert money(amount * (1 + equal_return)) in html
    assert money(result["decline_loss"]) in html
    assert money(result["decline_remaining"]) in html
    assert "2025-01-02 to 2025-12-31" in html
    assert dataset.dataset_id in html
    assert "Interface preview" not in html
    assert 'id="results"' in html
