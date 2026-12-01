# Module 1 verification

## Current integration status

The dataset, optimizer, service and web interface are integrated in merged main
`97e27d8`. The post-merge run passes 316 Python tests and 8 Node animation tests,
including real-data rendering and offline end-to-end checks. See
[final verification](interface-verification.md) and [test results](final-test-results.json).
The optional `StockAnalysis` fields are present in the merged shared contract.

## Historical Module 1 run

Branch `stock-analysis/download-dataset`. Verified locally on 2026-11-30.
Environment: Python 3.12.10, NumPy 2.3.5, SciPy 1.17.0, pytest 9.2.0
(download only: yfinance 1.8.0, pandas 3.1.1).

Command: `python -m pytest -q`. Result: **150 passed**, including all existing
Module 2 and Module 4 tests, which are unmodified.

## Evidence by acceptance criterion

| # | Criterion | Evidence |
|---|---|---|
| 1 | Valid adjusted prices, metadata, ≥3 sectors, ~1 year | `test_committed_dataset_is_valid`, `test_committed_dataset_agrees_with_its_provenance`, `test_committed_dataset_matches_its_recorded_fingerprint`; 41 validation and cleaning tests in `test_dataset.py` |
| 2 | Returns and covariance correct | `test_analytics.py`: a hand-calculated example and a covariance check against an independent loop (below) |
| 8 (part) | Runs offline | `test_loading_and_analysis_work_without_network` blocks sockets while loading and analysing |

The download script is tested without the network (`test_acquire.py`). The real
download was run once on 2026-11-30T10:16:23Z.

## Hand-calculated example (criterion 2)

Prices: A = 100, 110, 99, 108.9 and B = 50, 50, 55, 55.

| Quantity | By hand | Code |
|---|---|---|
| Historical return A | (108.9 − 100) ÷ 100 = 0.089 | equal to the last digit |
| Historical return B | (55 − 50) ÷ 50 = 0.10 | equal to the last digit |
| Daily returns A | 0.10, −0.10, 0.10 | within 1e-12 |
| Daily returns B | 0, 0.10, 0 | within 1e-12 |
| Variance A × 252 | (1/75) × 252 = 3.36 | within 1e-9 relative |
| Variance B × 252 | (1/300) × 252 = 0.84 | within 1e-9 relative |
| Covariance AB × 252 | (−1/150) × 252 = −1.68 | within 1e-9 relative |

Working: both daily means are 1/30. Deviations are A = 2/30, −4/30, 2/30 and
B = −1/30, 2/30, −1/30, divided by n − 1 = 2.

## Real dataset results

`python -m portfolio_data --sort return`. Period 2025-01-02 to 2025-12-31, 250 days,
dataset `sha256:157ccdb982fe`, no dates dropped.

| Ticker | Return | Volatility | Ticker | Return | Volatility |
|---|---:|---:|---|---:|---:|
| GOOGL | 65.88% | 32.41% | ADM | 18.94% | 28.68% |
| GS | 56.00% | 31.25% | BG | 18.85% | 32.18% |
| JNJ | 48.09% | 19.59% | MSFT | 16.39% | 24.30% |
| JPM | 37.10% | 24.90% | DE | 12.86% | 27.68% |
| WFC | 35.67% | 29.14% | AAPL | 11.99% | 32.46% |
| NVDA | 34.88% | 49.64% | MRK | 10.13% | 30.40% |
| ABBV | 31.79% | 25.89% | TSN | 4.39% | 23.43% |
| BAC | 27.06% | 26.76% | PFE | 0.34% | 26.13% |

The analysis passes the optimizer's own validation: 1,579 eligible combinations
per profile and 0 solver failures.

| Profile | Holdings | Return | Volatility |
|---|---|---:|---:|
| Conservative | JNJ 40%, MSFT 35.27%, TSN 14.73%, BG 10% | 27.55% | 13.22% |
| Balanced | GOOGL 40%, JNJ 40%, GS 10%, ABBV 10% | 54.37% | 17.24% |
| Growth | GOOGL 40%, GS 40%, JNJ 10%, JPM 10% | 57.27% | 23.86% |

## Limitations

- Returns include dividends (Adjusted Close), so they exceed the price-only figures many sites quote.
- The real data has no gaps, duplicates or unsorted rows. Those cleaning paths are
  verified only with synthetic files.
- These are single-year historical figures, not predictions.
- The optional fields are documented in the [merged shared contract](stock-analysis-contract.md).
- The original run above preceded service integration; current integration evidence
  is linked at the top of this document.
