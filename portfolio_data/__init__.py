"""Member 1: frozen historical dataset and stock analytics.

Runtime code in this package must work offline. Only ``acquire`` uses the
network, and it is run once by hand to produce the committed dataset.
"""

# Fixed pool order. Every array and metadata field downstream follows it.
TICKERS = (
    "AAPL", "MSFT", "NVDA", "GOOGL",
    "JPM", "BAC", "WFC", "GS",
    "DE", "ADM", "TSN", "BG",
    "JNJ", "PFE", "MRK", "ABBV",
)

from .dataset import Dataset, DatasetError, load_dataset  # noqa: E402  (needs TICKERS)
from .analytics import analyze_stocks, load_analysis  # noqa: E402
