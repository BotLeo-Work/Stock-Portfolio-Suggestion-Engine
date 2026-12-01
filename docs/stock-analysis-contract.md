# StockAnalysis shared contract

**Status:** implemented and merged. All six optional fields are present in
`portfolio_optimizer/contracts.py` on merged main `97e27d8` and populated by the
real dataset adapter. Compatibility and real-data integration tests pass; see
[final verification](interface-verification.md). The rationale below originated
with Member 1's `stock-analysis/download-dataset` proposal.

## Summary

`portfolio_optimizer/contracts.py` (owned by Member 2) contains six **optional**
fields on `StockAnalysis`, all defaulting to `None`. Nothing else in Module 2
changes. Existing code, the synthetic fixture, and all optimizer tests run
unchanged; the optimizer ignores the new fields.

**Why:** the team plan says `analyze_stocks()` returns daily returns and
volatility, and Member 3's `build_result` must show `data_period` and
`data_source`. The original five fields had no place for these. Carrying
them on the existing object avoids Member 3 passing two objects that could get
out of step (option chosen over a separate Member 1 object, or dropping them).

## Fields

The original five fields are unchanged in order and meaning. The new fields follow
them, so positional construction with five arguments still works.

| Field | Type | Definition |
|---|---|---|
| `volatility` | `ndarray (n,)` or `None` | `sqrt(diag(covariance))`, annualized, decimal (0.20 = 20%) |
| `daily_returns` | `ndarray (len(dates)-1, n)` or `None` | simple returns `p_t / p_{t-1} - 1` between consecutive common dates |
| `dates` | `tuple[str, ...]` or `None` | ISO `YYYY-MM-DD` dates the prices cover, ascending |
| `data_period` | `str` or `None` | `"<first date> to <last date>"` for display |
| `data_source` | `str` or `None` | provider, price field, retrieval date, dataset ID |
| `dataset_id` | `str` or `None` | `"sha256:<12 hex>"` fingerprint of the frozen CSVs |

All arrays follow `tickers` order, as before.

## Implemented contract decisions

1. **Calculation definitions (unchanged from `docs/module-2.md`, now pinned):**
   - Historical return = (Final Adj Closing Price − Initial Adj Closing Price)
     ÷ Initial Adj Closing Price. Initial and final are the first and last of
     the common dates in `dates`. The result is a decimal (0.10 = 10%). Code
     computes it in exactly this form, so hand-checked values match to the
     last digit.
   - Covariance = sample covariance (`ddof=1`) of **simple** daily returns × 252.
     Returns are not log returns.
   - Both are computed only after dates are aligned, so every stock uses the same days.
2. **Sector labels are provider labels, not team groups.** Yahoo gives 6 sectors
   for the 16-stock pool: Technology (AAPL, MSFT, NVDA), Communication Services
   (GOOGL), Financial Services (JPM, BAC, WFC, GS), Industrials (DE), Consumer
   Defensive (ADM, TSN, BG), Healthcare (JNJ, PFE, MRK, ABBV). The three-sector
   rule uses these, so real selections can differ from the
   Tech/Finance/Agriculture/Health fixture. The fixture can stay as it is for
   synthetic tests.
3. **Who validates the new fields:** Member 1's `analyze_stocks()` checks
   their shapes, finiteness and consistency. The optimizer's own validation is not
   extended, because it does not use them.
4. **Cache key:** the service fingerprints the dataset content, including tickers,
   metadata and numerical arrays. `reload()` invalidates selections when that
   fingerprint changes. After replacing frozen files, clear the analysis cache
   before reloading the service, or restart the app.
5. **Errors:** `portfolio_data.DatasetError` (bad or altered dataset) is not a
   `ValueError`. The integrated service maps it to `ServiceUnavailable` (503), like
   `OptimizationError`, so a data fault is never shown as a form error.

## Files changed

- `portfolio_optimizer/contracts.py`: six optional fields added after the originals.
- `tests/test_contracts.py`: new; covers defaults, positional compatibility,
  that results are identical across all profiles with and without the fields, and
  that the dataclass is still frozen.

## Verification

Historical contract-stage run: `python -m pytest -q`: 130 passed. Existing `tests/test_optimizer.py` and
`tests/test_optimizer_preview.py` are unmodified and pass.

## Alternative considered

Returning the extra values in a separate object was considered at proposal time.
The merged implementation keeps them on `StockAnalysis`, so dates, provenance
and arrays share one ticker order. The integrated adapter now uses these fields;
removing them would require changing downstream code and its tests.
