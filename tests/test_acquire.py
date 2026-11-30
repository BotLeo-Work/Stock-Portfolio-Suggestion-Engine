"""Acquisition script tests. No network: `collect` is replaced with fakes."""
import csv
import json
import math
from pathlib import Path

import pytest

from portfolio_data import TICKERS, acquire
from portfolio_data.fingerprint import dataset_fingerprint


def fake_collect(missing_price=None, missing_sector=None):
    def collect(tickers):
        prices = {t: {"2025-01-02": 100.0 + i + 0.123456789012345,
                      "2025-12-31": 110.0 + i} for i, t in enumerate(tickers)}
        prices[tickers[0]].pop("2025-12-31")  # one raw gap stays blank
        metadata = {t: {"company_name": f"{t} Inc.", "sector": "Technology",
                        "industry": "x", "currency": "USD"} for t in tickers}
        if missing_price:
            prices.pop(missing_price)
        if missing_sector:
            metadata[missing_sector]["sector"] = ""
        return prices, metadata, {"python": "3", "yfinance": "1.8.0", "pandas": "3"}
    return collect


def test_pool_is_the_agreed_sixteen():
    assert TICKERS == ("AAPL", "MSFT", "NVDA", "GOOGL", "JPM", "BAC", "WFC", "GS",
                       "DE", "ADM", "TSN", "BG", "JNJ", "PFE", "MRK", "ABBV")


def test_writes_raw_files_with_full_precision(tmp_path, monkeypatch):
    monkeypatch.setattr(acquire, "collect", fake_collect())
    assert acquire.main(["--out-dir", str(tmp_path)]) == 0

    with open(tmp_path / "prices.csv", newline="") as fh:
        rows = list(csv.reader(fh))
    assert rows[0] == ["Date", *TICKERS]
    assert [r[0] for r in rows[1:]] == ["2025-01-02", "2025-12-31"]
    assert float(rows[1][1]) == 100.0 + 0.123456789012345  # lossless round trip
    assert rows[2][1] == ""  # gap not filled
    assert b"\r\n" not in (tmp_path / "prices.csv").read_bytes()

    with open(tmp_path / "metadata.csv", newline="") as fh:
        meta = list(csv.DictReader(fh))
    assert [m["ticker"] for m in meta] == list(TICKERS)

    prov = json.loads((tmp_path / "provenance.json").read_text())
    assert prov["actual_first_date"] == "2025-01-02"
    assert prov["actual_last_date"] == "2025-12-31"
    assert prov["missing_cells"]["AAPL"] == 1
    assert prov["download_options"]["auto_adjust"] is False
    assert prov == {**prov, **dataset_fingerprint(
        {f: tmp_path / f for f in ("prices.csv", "metadata.csv")})}
    assert not list(tmp_path.glob(".*.tmp"))


def test_fingerprint_ignores_line_endings_but_not_content(tmp_path):
    def fp(prices, meta):
        (tmp_path / "prices.csv").write_bytes(prices)
        (tmp_path / "metadata.csv").write_bytes(meta)
        return dataset_fingerprint({f: tmp_path / f for f in ("prices.csv", "metadata.csv")})

    base = fp(b"Date,A\n2025-01-02,1.5\n", b"ticker\nA\n")
    assert fp(b"Date,A\r\n2025-01-02,1.5\r\n", b"ticker\r\nA\r\n") == base
    assert fp(b"Date,A\n2025-01-02,1.6\n", b"ticker\nA\n") != base
    assert fp(b"Date,A\n2025-01-02,1.5\n", b"ticker\nB\n") != base
    assert base["dataset_id"].startswith("sha256:") and len(base["dataset_id"]) == 19


def test_committed_dataset_matches_its_recorded_fingerprint():
    data = Path(acquire.DEFAULT_OUT_DIR)
    prov = json.loads((data / "provenance.json").read_text(encoding="utf-8"))
    actual = dataset_fingerprint({f: data / f for f in ("prices.csv", "metadata.csv")})
    assert actual == {"sha256": prov["sha256"], "dataset_id": prov["dataset_id"]}


@pytest.mark.parametrize("kwargs", [{"missing_price": "GS"}, {"missing_sector": "BG"}])
def test_incomplete_download_writes_nothing(tmp_path, monkeypatch, kwargs):
    monkeypatch.setattr(acquire, "collect", fake_collect(**kwargs))
    assert acquire.main(["--out-dir", str(tmp_path)]) == 1
    assert not any(tmp_path.iterdir())


def test_refuses_to_overwrite_frozen_data(tmp_path, monkeypatch):
    (tmp_path / "prices.csv").write_text("frozen")
    monkeypatch.setattr(acquire, "collect",
                        lambda t: pytest.fail("must not download"))
    assert acquire.main(["--out-dir", str(tmp_path)]) == 2
    assert (tmp_path / "prices.csv").read_text() == "frozen"

    monkeypatch.setattr(acquire, "collect", fake_collect())
    assert acquire.main(["--out-dir", str(tmp_path), "--force"]) == 0
    assert (tmp_path / "prices.csv").read_text() != "frozen"


def test_extracts_adj_close_from_yfinance_frame():
    pd = pytest.importorskip("pandas")
    index = pd.to_datetime(["2025-01-02", "2025-01-03"])
    columns = pd.MultiIndex.from_product([["Adj Close", "Close"], ["AAPL", "MSFT"]],
                                         names=["Price", "Ticker"])
    frame = pd.DataFrame([[1.5, math.nan, 9, 9], [2.5, 3.5, 9, 9]],
                         index=index, columns=columns)
    assert acquire.adj_close_by_ticker(frame, ("AAPL", "MSFT", "NVDA")) == {
        "AAPL": {"2025-01-02": 1.5, "2025-01-03": 2.5},
        "MSFT": {"2025-01-03": 3.5},
    }
