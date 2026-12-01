# Module 3 — portfolio results and application service

Owns `portfolio_service/`, `tests/test_calculations.py`, and `tests/test_service.py`.
No other module's files are changed.

| File | Role |
| --- | --- |
| `portfolio_service/calculations.py` | Pure arithmetic: cent and basis-point allocation, returns, volatility, equal-weight comparison, 10% decline |
| `portfolio_service/service.py` | Input validation, `MarketDataset` contract, orchestration, caching, error translation, result mapping |
| `portfolio_service/app.py` | Entrypoints that inject the service into Member 4's `create_app` |

## Run

```powershell
.\.venv\Scripts\python.exe -m flask --app portfolio_service.app:create_real_app run
```

This runs the integrated frozen dataset → analytics → optimizer → service → web
pipeline, with no synthetic-data banner. macOS/Linux can use
`python -m flask --app portfolio_service.app:create_real_app run` after activating
the virtual environment. `create_synthetic_app` remains available explicitly for
the synthetic 16-stock fixture and keeps its demo banner. Tests: `python -m pytest -q`.

## Member 1 → Member 3 contract

`load_real_dataset()` in `portfolio_service/app.py` already adapts Member 1's
`load_analysis()` into `MarketDataset`, including dates and provenance. Custom
loaders follow this zero-argument contract:

```python
from portfolio_service import MarketDataset

def load_dataset() -> MarketDataset:
    return MarketDataset(
        analysis=StockAnalysis(...),        # Member 2's contract, all arrays in ticker order
        source="Provider name, frozen dataset identifier",
        first_date=date(2025, 1, 2),        # first and last common trading dates
        last_date=date(2025, 12, 31),
    )
```

Then wire it up, which turns the demo banner off:

```python
from portfolio_service.app import create_service_app
app = create_service_app(load_dataset)
```

`first_date`/`last_date` may be omitted only for synthetic data. The page then shows
"Synthetic example — no historical dates".

## Member 3 → Member 4

`PortfolioService` is the `build_result(amount, profile) -> dict` callable from
`docs/web-service-contract.md`. It returns every contract key, plus these optional extras:
`portfolio_volatility`, `equal_weight_volatility`, `decline_rate`, and per holding
`raw_weight` and `volatility`.

## Calculation rules

- **Validation.** The service validates for every caller, not only the web form.
  Amounts may be `Decimal`, `int`, or a numeric string, and must be positive and
  at most $1 trillion with no fractional cents. Floats, booleans, NaN, and infinity
  are rejected. Profiles are exactly `Conservative`, `Balanced`, `Growth`.
- **Allocations.** Cents are split by largest remainder, so the dollar allocations
  sum exactly to the amount and each is within one cent of its exact share. Equal
  remainders go to the alphabetically first ticker.
- **Display weights.** Basis points are split the same way, so the weights total
  exactly 100.00%. `weight` is for display only; `raw_weight` is the optimizer value.
- **Performance.** Historical return is `Σ raw_weight × stock return`, at full
  precision. Final value is `amount × (1 + return)`, rounded half up to cents.
  Volatility is `sqrt(w' C w)`.
- **Equal weight.** The same four stocks at 25% each. Same formulas.
- **Decline.** 10% of the original amount, rounded half up. Remaining value is the
  amount minus that loss, so the two always add back to the amount.
- **Lookup.** Holdings are looked up by `selection.tickers` in the full pool, never
  zipped against pool order.

## Orchestration and caching

The dataset is loaded lazily, once. Each profile's optimizer selection is cached
for that dataset (about 0.3 s per profile on 16 stocks), so later requests only run
the arithmetic. `reload()` fetches the data again and discards the cached selections
only if the content fingerprint (SHA-256 of tickers, metadata, and arrays) changed.
A single lock makes concurrent first requests run the optimizer once. Failures are
never cached, so the next request retries. `warm()` precomputes all three profiles.

## Errors

| Cause | Raised | HTTP |
| --- | --- | --- |
| Bad amount or profile | `ValueError`, with a safe message | 400 |
| Loader fails or returns the wrong type | `ServiceUnavailable` | 503 |
| `OptimizationError` or Member 2 rejects the data | `ServiceUnavailable` | 503 |
| Optimizer selection doesn't match the dataset | `RuntimeError` | 500 |

`OptimizationError` subclasses `ValueError`. The service translates it to
`ServiceUnavailable` so it can't be shown as a 400 input error. Internal details
are logged by the service and never reach the page.

## Verification

Historical Module 3-only run: `python -m pytest -q`: **215 passed** (77 existing + 138 new), Python 3.12.10, on
synthetic data only. Covered: exact cent and 100.00% totals across amounts from
$0.01 to $1 trillion and awkward weights, rounding ties, half-up rounding, known
return, volatility, and decline values, full-precision weights, lookup by ticker
on an unsorted pool, input validation (including that bad input never triggers
data loading), caching and cache invalidation, concurrency, every failure path,
and Flask integration in demo and real modes.

The post-merge verification on main `97e27d8` runs against Member 1's real
dataset and passes all 316 Python tests, plus 8 Node animation tests. See
[final verification](interface-verification.md) and [test results](final-test-results.json).
`portfolio_optimizer/preview.py` is retained as a synthetic preview/test utility;
it is not used by `create_real_app`.
