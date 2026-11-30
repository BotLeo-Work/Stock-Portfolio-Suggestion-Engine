# StockAnalysis contract change — for Member 2 review

**Status:** proposed by Member 1, branch `stock-analysis/download-dataset`, not merged.
Written as if Member 2 agrees; merge only after Member 2 confirms or amends it.

## Summary

`portfolio_optimizer/contracts.py` (owned by Member 2) gains six **optional**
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

## Decisions for Member 2 to confirm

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
   rule will use these, so real selections will differ from the
   Tech/Finance/Agriculture/Health fixture. The fixture can stay as it is for
   synthetic tests.
3. **Who validates the new fields:** Member 1's `analyze_stocks()` checks
   their shapes, finiteness and consistency. The optimizer's own validation is not
   extended, because it does not use them.
4. **Cache key:** Member 3 should key the per-profile selection cache on
   `dataset_id`. The cache is discarded when the dataset changes, as Module 2 requires.
5. **Errors:** `portfolio_data.DatasetError` (bad or altered dataset) is not a
   `ValueError`. Member 3 should map it to `ServiceUnavailable` (503), like
   `OptimizationError`, so a data fault is never shown as a form error.

## Files changed

- `portfolio_optimizer/contracts.py`: six optional fields added after the originals.
- `tests/test_contracts.py`: new; covers defaults, positional compatibility,
  that results are identical across all profiles with and without the fields, and
  that the dataclass is still frozen.

## Verification

`python -m pytest -q`: 130 passed. Existing `tests/test_optimizer.py` and
`tests/test_optimizer_preview.py` are unmodified and pass.

## If Member 2 disagrees

Revert the `contracts.py` hunk and delete `tests/test_contracts.py`. Member 1
would then return the extra values in a separate object alongside an unchanged
`StockAnalysis` (option 2). No other module depends on the new fields yet.
