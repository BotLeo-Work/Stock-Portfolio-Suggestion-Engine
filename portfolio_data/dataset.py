"""Offline loading, validation and cleaning of the frozen dataset.

``load_dataset()`` reads ``data/`` (written once by ``acquire``) and returns a
validated, date-aligned ``Dataset``. It never touches the network and never
invents prices: problems raise ``DatasetError``; only the two lossless steps
below change the raw table, and each is recorded in ``Dataset.cleaning``.

1. Rows repeated with identical values are collapsed (conflicting ones fail).
2. Dates are sorted ascending.
3. Dates lacking a price for any ticker are dropped (never filled).

``DatasetError`` deliberately does not subclass ``ValueError``: a broken
dataset is a server fault, not a user-input error, so the service should map it
to a 503 rather than show it as a form error.
"""
import csv
import json
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from types import MappingProxyType

import numpy as np

from . import TICKERS
from .fingerprint import HASHED_FILES, dataset_fingerprint

DEFAULT_DATA_DIR = Path(__file__).resolve().parents[1] / "data"
MIN_OBSERVATIONS = 240
MIN_SECTORS = 3
_NUMBER = re.compile(r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?")
_ISO_DATE = re.compile(r"\d{4}-\d{2}-\d{2}")


class DatasetError(Exception):
    """The frozen dataset is missing, altered or fails validation."""


@dataclass(frozen=True)
class Dataset:
    """Validated prices; every per-stock field follows ``tickers`` order."""
    tickers: tuple[str, ...]
    company_names: tuple[str, ...]
    sectors: tuple[str, ...]
    dates: tuple[str, ...]          # ISO YYYY-MM-DD, ascending, common to all tickers
    prices: np.ndarray              # read-only, shape (len(dates), len(tickers))
    provenance: MappingProxyType    # contents of provenance.json
    cleaning: tuple[str, ...]       # human-readable record of what loading changed

    @property
    def dataset_id(self):
        return self.provenance["dataset_id"]

    @property
    def data_period(self):
        return f"{self.dates[0]} to {self.dates[-1]}"

    @property
    def data_source(self):
        p = self.provenance
        return (f"{p['source']} ({p['price_field']}), retrieved "
                f"{p['retrieved_at_utc'][:10]}; dataset {p['dataset_id']}")


def load_dataset(data_dir=DEFAULT_DATA_DIR, *, tickers=TICKERS,
                 min_observations=MIN_OBSERVATIONS, min_sectors=MIN_SECTORS,
                 verify_fingerprint=True):
    data_dir = Path(data_dir)
    tickers = tuple(tickers)
    provenance = _read_provenance(data_dir, tickers, verify_fingerprint)
    names, sectors = _read_metadata(data_dir / "metadata.csv", tickers)
    rows, cleaning = _read_prices(data_dir / "prices.csv", tickers, provenance)

    complete = [(d, values) for d, values in rows if None not in values]
    dropped = [d for d, values in rows if None in values]
    if dropped:
        shown = ", ".join(dropped[:5]) + (" ..." if len(dropped) > 5 else "")
        cleaning.append(f"Dropped {len(dropped)} date(s) missing a price for at "
                        f"least one ticker (not filled): {shown}")
    else:
        cleaning.append("All dates had a price for every ticker; none dropped.")

    if len(complete) < min_observations:
        raise DatasetError(f"Only {len(complete)} common trading dates; "
                           f"at least {min_observations} are required.")
    distinct = sorted(set(sectors))
    if len(distinct) < min_sectors:
        raise DatasetError(f"Only {len(distinct)} provider sector(s) "
                           f"({', '.join(distinct)}); at least {min_sectors} are required.")

    prices = np.array([values for _, values in complete], dtype=np.float64)
    prices.setflags(write=False)
    return Dataset(
        tickers=tickers, company_names=names, sectors=sectors,
        dates=tuple(d for d, _ in complete), prices=prices,
        provenance=MappingProxyType(provenance), cleaning=tuple(cleaning),
    )


# --- readers ----------------------------------------------------------------

def _read_provenance(data_dir, tickers, verify):
    path = data_dir / "provenance.json"
    try:
        provenance = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        raise DatasetError(f"{path} not found. Restore data/ from git.") from None
    except json.JSONDecodeError as exc:
        raise DatasetError(f"{path} is not valid JSON: {exc}") from None
    required = ("source", "price_field", "requested_start", "requested_end_exclusive",
                "retrieved_at_utc", "tickers", "sha256", "dataset_id")
    missing = [k for k in required if k not in provenance]
    if missing:
        raise DatasetError(f"{path} lacks: {', '.join(missing)}")
    if provenance["price_field"] != "Adj Close":
        raise DatasetError(f"Expected Adj Close prices, found {provenance['price_field']!r}.")
    if sorted(provenance["tickers"]) != sorted(tickers):
        raise DatasetError("provenance.json tickers differ from the expected pool.")
    if verify:
        paths = {name: data_dir / name for name in HASHED_FILES}
        for p in paths.values():
            if not p.exists():
                raise DatasetError(f"{p} not found. Restore data/ from git.")
        actual = dataset_fingerprint(paths)
        if (actual["sha256"] != provenance["sha256"]
                or actual["dataset_id"] != provenance["dataset_id"]):
            raise DatasetError("Dataset files do not match the fingerprint in "
                               "provenance.json; they were edited or replaced. "
                               "Restore data/ from git.")
    return provenance


def _open_csv(path):
    try:
        return open(path, newline="", encoding="utf-8-sig")
    except FileNotFoundError:
        raise DatasetError(f"{path} not found. Restore data/ from git.") from None


def _read_metadata(path, tickers):
    with _open_csv(path) as fh:
        reader = csv.DictReader(fh)
        needed = {"ticker", "company_name", "sector"}
        if not needed <= set(reader.fieldnames or ()):
            raise DatasetError(f"{path.name} needs columns {sorted(needed)}.")
        meta = {}
        for row in reader:
            line = reader.line_num
            ticker = (row["ticker"] or "").strip()
            if ticker in meta:
                raise DatasetError(f"{path.name}:{line}: duplicate ticker {ticker!r}.")
            for key in ("ticker", "company_name", "sector"):
                if not (row[key] or "").strip():
                    raise DatasetError(f"{path.name}:{line}: blank {key}.")
            currency = (row.get("currency") or "").strip()
            if currency and currency != "USD":
                raise DatasetError(f"{path.name}:{line}: {ticker} is priced in "
                                   f"{currency}, not USD.")
            meta[ticker] = (row["company_name"].strip(), row["sector"].strip())
    _check_same_tickers(path.name, meta, tickers)
    return (tuple(meta[t][0] for t in tickers), tuple(meta[t][1] for t in tickers))


def _read_prices(path, tickers, provenance):
    start = _parse_date(provenance["requested_start"], "provenance.json")
    end = _parse_date(provenance["requested_end_exclusive"], "provenance.json")
    with _open_csv(path) as fh:
        reader = csv.reader(fh)
        header = next(reader, None)
        if not header or header[0] != "Date":
            raise DatasetError(f"{path.name}: first column must be 'Date'.")
        columns = header[1:]
        if len(set(columns)) != len(columns):
            raise DatasetError(f"{path.name}: duplicate ticker columns.")
        _check_same_tickers(path.name, dict.fromkeys(columns), tickers)
        order = [columns.index(t) for t in tickers]

        by_date, cleaning, previous, unsorted = {}, [], None, False
        for row in reader:
            where = f"{path.name}:{reader.line_num}"
            if not row:
                continue
            if len(row) != len(header):
                raise DatasetError(f"{where}: expected {len(header)} fields, got {len(row)}.")
            day = _parse_date(row[0], where)
            if not start <= day < end:
                raise DatasetError(f"{where}: {day} is outside the requested period "
                                   f"{start} to before {end}.")
            cells = row[1:]
            values = tuple(_parse_price(cells[i], where, tickers[n])
                           for n, i in enumerate(order))
            key = day.isoformat()
            if key in by_date:
                if by_date[key] != values:
                    raise DatasetError(f"{where}: conflicting duplicate row for {key}.")
                cleaning.append(f"Collapsed identical duplicate row for {key}.")
                continue
            if previous is not None and day < previous:
                unsorted = True
            previous = day
            by_date[key] = values
    if not by_date:
        raise DatasetError(f"{path.name} has no price rows.")
    if unsorted:
        cleaning.append("Sorted rows into ascending date order.")
    return sorted(by_date.items()), cleaning


# --- field parsers ------------------------------------------------------------

def _check_same_tickers(source, found, tickers):
    missing = [t for t in tickers if t not in found]
    extra = [t for t in found if t not in tickers]
    if missing or extra:
        raise DatasetError(f"{source}: tickers differ from the expected pool "
                           f"(missing {missing or 'none'}, unexpected {extra or 'none'}).")


def _parse_date(text, where):
    text = text.strip()
    try:
        if not _ISO_DATE.fullmatch(text):
            raise ValueError
        return date.fromisoformat(text)
    except ValueError:
        raise DatasetError(f"{where}: invalid date {text!r}; use YYYY-MM-DD.") from None


def _parse_price(text, where, ticker):
    text = text.strip()
    if text == "":
        return None  # missing; handled by date alignment, never filled
    if not _NUMBER.fullmatch(text):
        raise DatasetError(f"{where}: {ticker} price {text!r} is not a finite number.")
    value = float(text)
    if not np.isfinite(value) or value <= 0:
        raise DatasetError(f"{where}: {ticker} price {text} must be positive and finite.")
    return value
