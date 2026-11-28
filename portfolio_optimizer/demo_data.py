"""Team's 16 tickers with INVENTED inputs; never use as provider data."""
import numpy as np
from .contracts import StockAnalysis


def make_demo_analysis():
    tickers = ("AAPL", "MSFT", "NVDA", "GOOGL", "JPM", "BAC", "WFC", "GS",
               "DE", "ADM", "TSN", "BG", "JNJ", "PFE", "MRK", "ABBV")
    return StockAnalysis(
        tickers=tickers,
        company_names=tuple(f"{t} (synthetic metadata)" for t in tickers),
        # User-selected project groups for synthetic tests, not provider sector labels.
        sectors=("Tech",) * 4 + ("Finance",) * 4
                + ("Agriculture",) * 4 + ("Health",) * 4,
        historical_returns=np.array([.12, .18, .08, .21, .06, .09, .15, .05,
                                      .04, .07, .11, .02, -.03, .10, .16, .13]),
        covariance=np.diag(np.array([.22, .30, .18, .32, .16, .20, .25, .19,
                                      .12, .15, .19, .14, .28, .23, .31, .24]) ** 2)
                   + np.full((16, 16), .0025),
    )
