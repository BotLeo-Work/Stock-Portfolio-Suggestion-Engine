"""One-time download of the frozen dataset. NOT used by the running app.

Usage (from the repository root):

    python -m pip install -r requirements-data.txt
    python -m portfolio_data.acquire            # refuses to overwrite
    python -m portfolio_data.acquire --force    # deliberately re-freeze

Writes three files to ``data/``:

* ``prices.csv``     Date + one Adjusted Close column per ticker, raw.
* ``metadata.csv``   ticker, company_name, sector, industry, currency.
* ``provenance.json`` source, versions, retrieval time, requested/actual period.

Prices are saved exactly as downloaded: no cleaning, alignment or filling.
A missing value is an empty cell. Validation and cleaning belong to
``load_dataset()`` so they are tested and applied identically on every load.

Yahoo revises past adjusted prices after later dividends and splits, so a
re-download will NOT reproduce the committed numbers. The committed files are
the source of truth; re-run only to intentionally replace the dataset.
"""
import argparse
import csv
import json
import math
import os
import platform
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from . import TICKERS
from .fingerprint import dataset_fingerprint

DEFAULT_OUT_DIR = Path(__file__).resolve().parents[1] / "data"
START = "2025-01-01"
END_EXCLUSIVE = "2026-01-01"  # yfinance excludes `end`; this keeps 2025-12-31
PRICE_FIELD = "Adj Close"
FILES = ("prices.csv", "metadata.csv", "provenance.json")
ATTEMPTS = 4
BACKOFF_SECONDS = 5.0


class AcquisitionError(RuntimeError):
    """Download incomplete; nothing was written."""


# --- pure helpers (no network; unit-tested) ---------------------------------

def adj_close_by_ticker(frame, tickers):
    """Extract {ticker: {YYYY-MM-DD: float}} from a yf.download frame.

    Expects the multi-level (Price, Ticker) columns produced by
    ``multi_level_index=True``. Non-finite values are omitted (left blank).
    """
    if frame is None or frame.empty or PRICE_FIELD not in frame.columns.get_level_values(0):
        return {}
    adj = frame[PRICE_FIELD]
    out = {}
    for ticker in tickers:
        if ticker not in adj.columns:
            continue
        series = {}
        for stamp, value in adj[ticker].items():
            value = float(value)
            if math.isfinite(value):
                series[stamp.strftime("%Y-%m-%d")] = value
        if series:
            out[ticker] = series
    return out


def write_prices_csv(path, prices, tickers):
    """Wide CSV, dates ascending, full float precision via repr."""
    dates = sorted({d for series in prices.values() for d in series})
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(["Date", *tickers])
        for d in dates:
            writer.writerow([d, *(repr(prices[t][d]) if d in prices[t] else ""
                                  for t in tickers)])
    return dates


def write_metadata_csv(path, metadata, tickers):
    fields = ("ticker", "company_name", "sector", "industry", "currency")
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=fields, lineterminator="\n")
        writer.writeheader()
        for t in tickers:
            writer.writerow({"ticker": t, **metadata[t]})


def build_provenance(prices, tickers, dates, versions, retrieved_at, fingerprint):
    return {
        **fingerprint,
        "source": "Yahoo Finance via the yfinance library",
        "price_field": PRICE_FIELD,
        "download_options": {"auto_adjust": False, "actions": False,
                             "interval": "1d", "repair": False, "rounding": False},
        "requested_start": START,
        "requested_end_exclusive": END_EXCLUSIVE,
        "actual_first_date": dates[0],
        "actual_last_date": dates[-1],
        "row_count": len(dates),
        "tickers": list(tickers),
        "missing_cells": {t: len(dates) - len(prices[t]) for t in tickers},
        "retrieved_at_utc": retrieved_at,
        "versions": versions,
        "cleaning": "None at acquisition. Raw values; blanks are missing data. "
                    "Validation and date alignment happen in load_dataset().",
        "note": "Provider revises adjusted prices retroactively; these committed "
                "files, not a re-download, are the source of truth.",
    }


def check_complete(prices, metadata, tickers):
    problems = [f"{t}: no prices" for t in tickers if not prices.get(t)]
    for t in tickers:
        meta = metadata.get(t, {})
        for key in ("company_name", "sector"):
            if not str(meta.get(key) or "").strip():
                problems.append(f"{t}: missing {key}")
    if problems:
        raise AcquisitionError("Incomplete download; nothing written:\n  "
                               + "\n  ".join(problems))


# --- network ----------------------------------------------------------------

def _retry(action, label):
    for attempt in range(1, ATTEMPTS + 1):
        try:
            return action()
        except Exception as exc:  # yfinance raises varied types, incl. rate limits
            if attempt == ATTEMPTS:
                raise AcquisitionError(f"{label} failed after {ATTEMPTS} attempts: {exc}") from exc
            wait = BACKOFF_SECONDS * 2 ** (attempt - 1)
            print(f"{label}: {type(exc).__name__}: {exc}; retrying in {wait:.0f}s",
                  file=sys.stderr)
            time.sleep(wait)


def _download(yf, tickers):
    frame = yf.download(list(tickers), start=START, end=END_EXCLUSIVE,
                        auto_adjust=False, actions=False, interval="1d",
                        repair=False, rounding=False, group_by="column",
                        multi_level_index=True, progress=False, threads=False)
    return adj_close_by_ticker(frame, tickers)


def download_prices(yf, tickers):
    """Batch download, then retry any ticker that came back empty."""
    prices = _retry(lambda: _download(yf, tickers), "batch price download")
    for t in [t for t in tickers if t not in prices]:
        print(f"{t}: missing from batch, retrying alone", file=sys.stderr)
        for attempt in range(1, ATTEMPTS + 1):
            got = _retry(lambda: _download(yf, (t,)), f"{t} price download")
            if t in got:
                prices[t] = got[t]
                break
            time.sleep(BACKOFF_SECONDS * 2 ** (attempt - 1))
    return prices


def fetch_metadata(yf, ticker):
    def fetch():
        info = yf.Ticker(ticker).info or {}
        name = info.get("longName") or info.get("shortName")
        if not name or not info.get("sector"):
            raise ValueError("response lacks company name or sector")
        return {"company_name": name, "sector": info["sector"],
                "industry": info.get("industry") or "",
                "currency": info.get("currency") or ""}
    return _retry(fetch, f"{ticker} metadata")


def collect(tickers):
    """Network step. Returns (prices, metadata, versions)."""
    import pandas
    import yfinance as yf
    prices = download_prices(yf, tickers)
    metadata = {}
    for t in tickers:
        try:
            metadata[t] = fetch_metadata(yf, t)
        except AcquisitionError as exc:
            print(exc, file=sys.stderr)
    versions = {"python": platform.python_version(),
                "yfinance": yf.__version__, "pandas": pandas.__version__}
    return prices, metadata, versions


# --- entry point ------------------------------------------------------------

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out-dir", type=Path, default=DEFAULT_OUT_DIR)
    parser.add_argument("--force", action="store_true",
                        help="replace an existing frozen dataset")
    args = parser.parse_args(argv)

    existing = [f for f in FILES if (args.out_dir / f).exists()]
    if existing and not args.force:
        print(f"Refusing to overwrite {', '.join(existing)} in {args.out_dir}. "
              "The committed dataset is frozen; pass --force to replace it.",
              file=sys.stderr)
        return 2

    retrieved_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    try:
        prices, metadata, versions = collect(TICKERS)
        check_complete(prices, metadata, TICKERS)
    except AcquisitionError as exc:
        print(exc, file=sys.stderr)
        return 1

    # Write beside the targets, then swap in, so a crash never leaves a mix.
    args.out_dir.mkdir(parents=True, exist_ok=True)
    tmp = {f: args.out_dir / f".{f}.tmp" for f in FILES}
    dates = write_prices_csv(tmp["prices.csv"], prices, TICKERS)
    write_metadata_csv(tmp["metadata.csv"], metadata, TICKERS)
    fingerprint = dataset_fingerprint({f: tmp[f] for f in ("prices.csv", "metadata.csv")})
    provenance = build_provenance(prices, TICKERS, dates, versions, retrieved_at, fingerprint)
    with open(tmp["provenance.json"], "w", newline="\n", encoding="utf-8") as fh:
        json.dump(provenance, fh, indent=2)
        fh.write("\n")
    for f in FILES:
        os.replace(tmp[f], args.out_dir / f)

    print(f"Wrote {len(dates)} dates x {len(TICKERS)} tickers "
          f"({dates[0]} to {dates[-1]}) to {args.out_dir}")
    for t, n in provenance["missing_cells"].items():
        if n:
            print(f"  note: {t} has {n} blank cells", file=sys.stderr)
    sectors = sorted({m["sector"] for m in metadata.values()})
    print(f"Provider sectors ({len(sectors)}): {', '.join(sectors)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
