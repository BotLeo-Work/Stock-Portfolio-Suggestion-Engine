# Module 2 — portfolio optimization

Originally adapted to base `27e4f9eb4bd91cc8593215432b65c22d6033d6ca`.
The current integrated application is verified on merged main `97e27d8`.
Run `python -m flask --app portfolio_service.app:create_real_app run` for the
real-data application. The preview below remains an explicit synthetic test tool.

## Run with the existing Module 4 interface

From the repository root, Windows / VS Code terminal:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m flask --app portfolio_optimizer.preview:create_preview_app run
```

Open http://127.0.0.1:5000. Stop with Ctrl+C. macOS/Linux can use `.venv/bin/python` in place of `.\.venv\Scripts\python.exe` after `python3 -m venv .venv`.

This entrypoint injects an optimizer-backed **synthetic** preview into the existing `portfolio_web.create_app` using `RESULT_BUILDER`. The original Module 4 command continues to run its original fixed UI fixtures. Both modes retain the demo banner. The only web changes add an optional `DEMO_NOTICE` to accurately describe the optimized preview; the existing layout, CSS, routes, input validation, and result mapping are reused.

## Owned files and responsibilities

| File | Role |
| --- | --- |
| `portfolio_optimizer/contracts.py` | Merged shared analysis/selection dataclasses |
| `portfolio_optimizer/strategy.py` | Three strategies, enumeration, solver, validation, explanations |
| `portfolio_optimizer/demo_data.py` | Synthetic inputs using the repo's 16-ticker pool |
| `portfolio_optimizer/preview.py` | Temporary bridge to Member 4's result mapping |
| `tests/test_optimizer.py` | Objective, constraints, failure and determinism tests |
| `tests/test_optimizer_preview.py` | Existing-interface integration, rounding and caching tests |

`preview.py` contains calculation scaffolding retained for synthetic preview tests. The real application uses `PortfolioService` in `portfolio_service/service.py`; the preview is not its runtime entrypoint. The optimizer itself imports no Flask code and needs no investment amount.

## Member 1 → Member 2 contract

```python
from portfolio_optimizer import StockAnalysis, suggest_portfolio

analysis = StockAnalysis(
    tickers=tuple(tickers),
    company_names=tuple(company_names),
    sectors=tuple(provider_sectors),
    historical_returns=historical_returns,  # numpy vector, decimals
    covariance=annualized_covariance,      # numpy square matrix
)
selection = suggest_portfolio(analysis, "Balanced")
```

All arrays and metadata must follow `tickers` order. Historical returns are first-to-last adjusted-price returns, not daily averages; 0.10 means 10%. Covariance must already be daily-return sample covariance multiplied by 252. Data acquisition, at least 240 common observations, dates and provenance remain Member 1's responsibility. This module validates finite numeric input, shapes, unique tickers, metadata, covariance symmetry and positive semidefiniteness.

Profiles match Module 4 exactly: **Conservative**, **Balanced**, **Growth** (case sensitive).

The repo now lists 16 stocks: AAPL, MSFT, NVDA, GOOGL, JPM, BAC, WFC, GS, DE, ADM, TSN, BG, JNJ, PFE, MRK, ABBV. The optimizer accepts any validated pool of at least four stocks. **Team groupings are not provider sectors.** The synthetic fixture uses the requested project groups Tech, Finance, Agriculture, and Health. These are project categories, not verified provider sector classifications; the integrated real-data path gets verified provider sector labels from Member 1’s dataset. Tests verify the exact 16-stock group mapping, accept exactly three groups, and reject only two.

## Optimization

Enumerate every four-stock combination that covers at least three distinct provider sectors. Start SLSQP at 25% each, constrain each weight to 10–40% and the total to one. Strategies minimize:

- Conservative: `w @ covariance @ w`.
- Balanced: `3 * (w @ covariance @ w) - w @ returns`.
- Growth: `-w @ returns`.

Require solver success, independently validate finite weights, bounds and sum to absolute tolerance 1e-8, and recompute objectives rather than trusting the solver's reported score. Failed candidates are skipped; if none succeeds, raise `OptimizationError`. Sorted ticker enumeration and equal starting weights make repeated selection deterministic in the same numerical environment. Scores tied within absolute 1e-10 keep the lexicographically first ticker tuple. Solver checks are numerical checks, not a formal optimality proof; independent fixtures verify known solutions.

`PortfolioSelection` contains four tickers, unrounded weights, profile, natural objective name/value (not the negated loss), historical return, annualized variance, an explanation, eligible candidate count and failed candidate count. Take the square root of annualized variance for volatility. Profiles may overlap or return identical holdings.

## Member 2 → Member 3 → Member 4

```python
selection = suggest_portfolio(analysis, profile)
# The real app supplies the analysis to PortfolioService, which calls
# suggest_portfolio internally and evaluates its selection.
from portfolio_service.app import create_real_app
app = create_real_app()
result = app.extensions["portfolio_service"].build_result(amount, profile)
```

Use `selection.tickers` to locate the selected stocks in the full analysis. Do not zip selected weights against the entire pool. Use full-precision weights for performance and comparisons. Cache selections by profile for a fixed dataset; discard the cache when the dataset changes.

Member 4 consumes `build_result(Decimal, profile) -> dict`, documented in `web-service-contract.md`. The preview demonstrates that mapping and an app-local three-profile cache. It distributes dollar cents and percentage basis points with largest remainder, breaking ties by ticker. `holding.weight` is the presentation fraction, while `holding.raw_weight` retains the numerical allocation. Financial calculations use raw weights. Tiny floating-point sum residuals are normalized only for distributing display units. The integrated service preserves this separation so the template displays 100.00% without changing calculation inputs.

The real service and verified dataset are connected. Use:

```python
from portfolio_service.app import create_real_app
app = create_real_app()
```

This factory loads the frozen dataset through `load_real_dataset`, injects
`PortfolioService` as `RESULT_BUILDER`, and disables the synthetic-data banner.

Do not disable the banner while using synthetic inputs. The preview translates optimizer failure to `ServiceUnavailable` (503); input errors remain `ValueError` (400). The integrated service makes the equivalent translation.

## Verification

Run `python -m pytest -q` from the repository root. Existing Module 4 tests remain unchanged. New tests cover known Conservative/Growth/Balanced optima, comparison with exact Growth alternatives, sector and weight constraints, invalid covariance/data, solver failures, tie ordering, all profile submissions through Module 4, cent/percentage totals, full-precision arithmetic and cache reuse.

The dataset, optimizer, service and web interface are integrated and verified on
merged main `97e27d8`: 316 Python tests and 8 Node animation tests pass. See
[final verification](interface-verification.md) for real-data acceptance evidence. Runtime calls require no network. Dependency installation requires a package source.
