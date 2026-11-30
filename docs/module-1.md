# Module 1 — dataset and stock analytics

Owner: Member 1. Package: `portfolio_data/`. Runs offline; only the one-time
download script uses the network.

## Run the demo

From the repository root (Windows shown; macOS/Linux use `.venv/bin/python`):

```powershell
.\.venv\Scripts\python.exe -m portfolio_data                    # stocks + all three profiles
.\.venv\Scripts\python.exe -m portfolio_data --sort return      # also: ticker, volatility, sector
.\.venv\Scripts\python.exe -m portfolio_data --profile Growth   # one profile (repeatable)
.\.venv\Scripts\python.exe -m portfolio_data --no-optimize      # analytics only
```

`python -m portfolio_data.demo` is equivalent. It prints the dataset period, source and
fingerprint, each stock's historical return and volatility, and Member 2's selection for
each profile. It is a developer tool, not part of the web app.

## Files

| File | Role |
|---|---|
| `portfolio_data/__init__.py` | `TICKERS` pool order; exports `load_dataset`, `analyze_stocks`, `Dataset`, `DatasetError` |
| `portfolio_data/acquire.py` | One-time Yahoo Finance download (`requirements-data.txt`); refuses to overwrite without `--force` |
| `portfolio_data/fingerprint.py` | SHA-256 of the frozen CSVs, line-ending independent |
| `portfolio_data/dataset.py` | `load_dataset()`: offline validation and cleaning |
| `portfolio_data/analytics.py` | `analyze_stocks()`: returns, daily returns, covariance, volatility |
| `portfolio_data/demo.py`, `__main__.py` | Command-line demo |
| `data/prices.csv`, `metadata.csv`, `provenance.json` | Frozen dataset: the source of truth |

## Dataset

16 tickers, Adjusted Close, 2025-01-02 to 2025-12-31, 250 common trading days, no gaps.
Dataset ID `sha256:157ccdb982fe`. Six provider sectors: Technology, Communication Services,
Financial Services, Industrials, Consumer Defensive, Healthcare. These differ from the team
groups (see `docs/stock-analysis-contract.md`).

Do not edit `data/` by hand. The fingerprint check in `load_dataset()` and in the tests
will fail. Yahoo revises adjusted prices retroactively, so re-downloading
(`python -m portfolio_data.acquire --force`) produces a **different** dataset. Do it only
to deliberately replace the data, and commit all three files together.

## Using it (Member 3)

```python
from portfolio_data import load_analysis, DatasetError
from portfolio_optimizer import suggest_portfolio

analysis = load_analysis()           # loads, validates and analyses once; cached
selection = suggest_portfolio(analysis, profile)
```

`load_analysis()` replaces `make_demo_analysis()` and returns the same shared,
immutable `StockAnalysis` on every call. Failures are not cached, so the next call
retries. After deliberately replacing `data/`, call `load_analysis.cache_clear()`.
Key any selection cache on `analysis.dataset_id`. `load_dataset()` and
`analyze_stocks()` stay available for tests and tools.

## Formatting rules for downstream modules

1. **Units.** Returns, volatility and covariance are decimal fractions (`0.10` = 10%),
   never percentages or strings. Historical returns include dividends because they use
   Adjusted Close. Say "including dividends" in explanations.
2. **Order.** Every per-stock field follows `analysis.tickers`. Locate a selected stock
   with `analysis.tickers.index(ticker)`. Never zip a selection's four weights against
   the whole pool.
3. **Precision.** Values are NumPy `float64`. Convert to `Decimal` with `Decimal(str(x))`,
   which gives the shortest exact repr, e.g. `0.30000000000000004`. Never pass a float
   straight to `Decimal(x)`. Do not round before calculating; round only for display
   (cents and basis points, as `portfolio_optimizer/preview.py` already does).
4. **Read-only arrays.** All arrays are immutable. Copy (`np.array(x)`) before
   modifying anything.
5. **Display strings.** Use `analysis.data_period` and `analysis.data_source` directly
   for the result's `data_period` and `data_source` fields. Example source:
   `Yahoo Finance via the yfinance library (Adj Close), retrieved 2026-11-30; dataset sha256:157ccdb982fe`.
6. **Volatility.** Per stock, use `analysis.volatility[i]`. For a portfolio, use
   `sqrt(selection.annualized_variance)`.
7. **Errors.** `DatasetError` means missing, altered or invalid data. It is a server fault and is
   **not** a `ValueError`. Map it to `ServiceUnavailable` (HTTP 503), never a form error.

## Definitions

- Historical return = (Final Adj Closing Price − Initial Adj Closing Price) ÷ Initial Adj Closing Price
- Daily return = (pₜ − pₜ₋₁) ÷ pₜ₋₁ (simple, not log)
- Covariance = sample covariance (`ddof=1`) of daily returns × 252
- Volatility = √(covariance diagonal)

All are computed over the common dates only. Cleaning never fills missing prices; it
drops incomplete dates and records that in `Dataset.cleaning`.

## Tests

`python -m pytest -q tests/test_acquire.py tests/test_dataset.py tests/test_analytics.py tests/test_contracts.py tests/test_demo.py`.
See `docs/module-1-verification.md` for the results.
