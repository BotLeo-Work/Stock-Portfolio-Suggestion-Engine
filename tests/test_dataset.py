"""load_dataset(): validation and cleaning (synthetic files) + committed-data acceptance."""
import json

import numpy as np
import pytest

from portfolio_data import TICKERS, DatasetError, load_dataset
from portfolio_data.fingerprint import dataset_fingerprint

POOL = ("A", "B", "C", "D")
GOOD_PRICES = """Date,A,B,C,D
2025-01-02,10,20,30,40
2025-01-03,11,21,31,41
2025-01-06,12,22,32,42
2025-01-07,13,23,33,43
"""
GOOD_META = [("A", "Alpha Inc.", "Technology", "USD"), ("B", "Beta Co.", "Healthcare", "USD"),
             ("C", "Gamma, Inc.", "Industrials", "USD"), ("D", "Delta", "Industrials", "USD")]


def write(tmp_path, prices=GOOD_PRICES, meta=GOOD_META, **provenance):
    (tmp_path / "prices.csv").write_text(prices, encoding="utf-8", newline="")
    lines = ["ticker,company_name,sector,industry,currency"]
    lines += [f'{t},"{n}",{s},x,{c}' for t, n, s, c in meta]
    (tmp_path / "metadata.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
    prov = {"source": "Test source", "price_field": "Adj Close",
            "requested_start": "2025-01-01", "requested_end_exclusive": "2026-01-01",
            "retrieved_at_utc": "2026-11-30T10:16:23+00:00", "tickers": list(POOL),
            **dataset_fingerprint({f: tmp_path / f for f in ("prices.csv", "metadata.csv")}),
            **provenance}
    (tmp_path / "provenance.json").write_text(json.dumps(prov), encoding="utf-8")
    return tmp_path


def load(path, **kwargs):
    return load_dataset(path, **{"tickers": POOL, "min_observations": 3, **kwargs})


def error(path, **kwargs):
    with pytest.raises(DatasetError) as info:
        load(path, **kwargs)
    return str(info.value)


# --- valid input ----------------------------------------------------------------

def test_loads_valid_dataset(tmp_path):
    ds = load(write(tmp_path))
    assert ds.tickers == POOL
    assert ds.company_names == ("Alpha Inc.", "Beta Co.", "Gamma, Inc.", "Delta")
    assert ds.sectors == ("Technology", "Healthcare", "Industrials", "Industrials")
    assert ds.dates == ("2025-01-02", "2025-01-03", "2025-01-06", "2025-01-07")
    assert ds.prices.shape == (4, 4) and ds.prices.dtype == np.float64
    assert ds.prices[0].tolist() == [10, 20, 30, 40]
    assert ds.data_period == "2025-01-02 to 2025-01-07"
    assert "Test source (Adj Close), retrieved 2026-11-30" in ds.data_source
    assert ds.dataset_id in ds.data_source
    assert ds.cleaning == ("All dates had a price for every ticker; none dropped.",)


def test_result_is_immutable(tmp_path):
    ds = load(write(tmp_path))
    with pytest.raises(ValueError):
        ds.prices[0, 0] = 1.0
    with pytest.raises(TypeError):
        ds.provenance["source"] = "x"


def test_columns_are_reordered_to_pool_order(tmp_path):
    shuffled = "Date,C,A,D,B\n" + "".join(
        f"2025-01-0{d},{30 + i},{10 + i},{40 + i},{20 + i}\n"
        for i, d in enumerate((2, 3, 6)))
    ds = load(write(tmp_path, shuffled))
    assert ds.prices[0].tolist() == [10, 20, 30, 40]


def test_full_precision_is_preserved(tmp_path):
    prices = GOOD_PRICES.replace("2025-01-02,10,", "2025-01-02,241.90931701660156,")
    assert load(write(tmp_path, prices)).prices[0, 0] == 241.90931701660156


# --- cleaning -------------------------------------------------------------------

def test_incomplete_dates_are_dropped_not_filled(tmp_path):
    prices = GOOD_PRICES.replace("2025-01-03,11,21,31,41", "2025-01-03,11,,31,41")
    ds = load(write(tmp_path, prices))
    assert ds.dates == ("2025-01-02", "2025-01-06", "2025-01-07")
    assert not np.isnan(ds.prices).any()
    assert any("Dropped 1 date" in c and "2025-01-03" in c for c in ds.cleaning)


def test_identical_duplicates_collapse_and_conflicts_fail(tmp_path):
    dup = GOOD_PRICES + "2025-01-03,11,21,31,41\n"
    ds = load(write(tmp_path, dup))
    assert len(ds.dates) == 4
    assert any("Collapsed identical duplicate row for 2025-01-03" in c for c in ds.cleaning)

    conflict = GOOD_PRICES + "2025-01-03,11,21,31,99\n"
    assert "conflicting duplicate" in error(write(tmp_path, conflict))


def test_unsorted_dates_are_sorted(tmp_path):
    lines = GOOD_PRICES.splitlines()
    ds = load(write(tmp_path, "\n".join([lines[0], *reversed(lines[1:])]) + "\n"))
    assert ds.dates == ("2025-01-02", "2025-01-03", "2025-01-06", "2025-01-07")
    assert ds.prices[0].tolist() == [10, 20, 30, 40]
    assert "Sorted rows into ascending date order." in ds.cleaning


def test_crlf_files_load(tmp_path):
    ds = load(write(tmp_path, GOOD_PRICES.replace("\n", "\r\n")))
    assert len(ds.dates) == 4


# --- rejected prices and dates -----------------------------------------------------

@pytest.mark.parametrize("cell, message", [
    ("0", "must be positive"), ("-5", "must be positive"),
    ("nan", "not a finite number"), ("inf", "not a finite number"),
    ("abc", "not a finite number"), ("1_000", "not a finite number"),
    ("1e999", "must be positive and finite"),
])
def test_rejects_bad_prices(tmp_path, cell, message):
    prices = GOOD_PRICES.replace("2025-01-03,11,", f"2025-01-03,{cell},")
    msg = error(write(tmp_path, prices))
    assert message in msg and "prices.csv:3" in msg


@pytest.mark.parametrize("day", ["2025/01/03", "20250103", "2025-02-30", "Jan 3", ""])
def test_rejects_bad_dates(tmp_path, day):
    assert "invalid date" in error(write(tmp_path, GOOD_PRICES.replace("2025-01-03", day)))


@pytest.mark.parametrize("day", ["2024-12-31", "2026-01-01"])
def test_rejects_dates_outside_requested_period(tmp_path, day):
    assert "outside the requested period" in error(
        write(tmp_path, GOOD_PRICES.replace("2025-01-03", day)))


def test_rejects_ragged_rows(tmp_path):
    prices = GOOD_PRICES.replace("2025-01-03,11,21,31,41", "2025-01-03,11,21,31")
    assert "expected 5 fields" in error(write(tmp_path, prices))


@pytest.mark.parametrize("header, message", [
    ("Date,A,B,C", "missing ['D']"),
    ("Date,A,B,C,D,E", "unexpected ['E']"),
    ("Date,A,B,C,C", "duplicate ticker columns"),
    ("Day,A,B,C,D", "first column must be 'Date'"),
])
def test_rejects_wrong_price_columns(tmp_path, header, message):
    body = GOOD_PRICES.split("\n", 1)[1]
    if header.count(",") != 4:  # keep rows consistent with the header width
        body = "".join(line.rsplit(",", 1)[0] + "\n" if header.count(",") < 4
                       else line + ",50\n" for line in body.splitlines())
    assert message in error(write(tmp_path, f"{header}\n{body}"))


def test_rejects_empty_price_table(tmp_path):
    assert "no price rows" in error(write(tmp_path, "Date,A,B,C,D\n"))


# --- metadata ---------------------------------------------------------------------

@pytest.mark.parametrize("meta, message", [
    ([*GOOD_META[:3], ("D", "Delta", "", "USD")], "blank sector"),
    ([*GOOD_META[:3], ("D", "", "Industrials", "USD")], "blank company_name"),
    ([*GOOD_META, GOOD_META[0]], "duplicate ticker 'A'"),
    ([*GOOD_META[:3], ("D", "Delta", "Industrials", "EUR")], "EUR, not USD"),
    (GOOD_META[:3], "missing ['D']"),
])
def test_rejects_bad_metadata(tmp_path, meta, message):
    assert message in error(write(tmp_path, meta=meta))


# --- minimums ---------------------------------------------------------------------

def test_requires_minimum_common_observations(tmp_path):
    prices = GOOD_PRICES.replace("2025-01-03,11,21,31,41", "2025-01-03,11,21,,41")
    path = write(tmp_path, prices)
    assert len(load(path).dates) == 3
    assert "Only 3 common trading dates" in error(path, min_observations=4)


def test_requires_three_sectors(tmp_path):
    meta = [(t, n, "Healthcare" if t == "A" else s, c) for t, n, s, c in GOOD_META]
    assert "Only 2 provider sector(s)" in error(write(tmp_path, meta=meta))


# --- provenance and fingerprint --------------------------------------------------------

def test_detects_edited_files(tmp_path):
    path = write(tmp_path)
    (path / "prices.csv").write_text(GOOD_PRICES.replace("40\n", "41\n", 1))
    assert "do not match the fingerprint" in error(path)
    assert len(load(path, verify_fingerprint=False).dates) == 4


@pytest.mark.parametrize("provenance, message", [
    ({"price_field": "Close"}, "Expected Adj Close"),
    ({"tickers": ["A", "B", "C"]}, "tickers differ"),
])
def test_rejects_inconsistent_provenance(tmp_path, provenance, message):
    assert message in error(write(tmp_path, **provenance))


def test_missing_files_are_reported(tmp_path):
    assert "provenance.json not found" in error(tmp_path)
    path = write(tmp_path)
    (path / "metadata.csv").unlink()
    assert "metadata.csv not found" in error(path)


def test_dataset_error_is_not_a_user_input_error():
    # The web layer maps ValueError to HTTP 400; a broken dataset is a server fault.
    assert not issubclass(DatasetError, ValueError)


# --- committed dataset (acceptance criterion 1) ------------------------------------------

def test_committed_dataset_is_valid():
    ds = load_dataset()
    assert ds.tickers == TICKERS
    assert len(ds.dates) >= 240
    assert ds.dates[0] >= "2025-01-02" and ds.dates[-1] <= "2025-12-31"
    assert len(set(ds.sectors)) >= 3
    assert ds.prices.shape == (len(ds.dates), 16)
    assert (ds.prices > 0).all() and np.isfinite(ds.prices).all()
    assert all(ds.company_names) and all(ds.sectors)
    assert ds.data_period == f"{ds.dates[0]} to {ds.dates[-1]}"


def test_committed_dataset_agrees_with_its_provenance():
    ds = load_dataset()
    p = ds.provenance
    assert (ds.dates[0], ds.dates[-1]) == (p["actual_first_date"], p["actual_last_date"])
    assert len(ds.dates) == p["row_count"]
    assert set(p["missing_cells"].values()) == {0}


def test_loading_and_analysis_work_without_network(monkeypatch):
    # Acceptance criterion 8: normal use must run offline.
    import socket
    from portfolio_data import analyze_stocks

    def blocked(*args, **kwargs):
        raise AssertionError("network access attempted")
    monkeypatch.setattr(socket, "socket", blocked)
    monkeypatch.setattr(socket, "create_connection", blocked)
    analysis = analyze_stocks(load_dataset())
    assert len(analysis.tickers) == 16
