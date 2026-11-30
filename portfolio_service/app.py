"""Runnable entrypoints that connect Member 3's service to Member 4's interface.

Synthetic data until Member 1's dataset arrives (demo banner stays on):
    python -m flask --app portfolio_service.app:create_synthetic_app run

Member 1's frozen historical dataset (demo banner off):
    python -m flask --app portfolio_service.app:create_real_app run
"""
from datetime import date

from portfolio_optimizer.demo_data import make_demo_analysis
from portfolio_web import create_app
from .service import MarketDataset, PortfolioService

SYNTHETIC_SOURCE = "Module 2 synthetic 16-stock fixture; not provider data"
SYNTHETIC_NOTICE = ("The application service and optimizer are connected to invented test inputs. "
                    "Returns and sector labels are synthetic; the historical dataset is not connected yet.")


def load_synthetic_dataset() -> MarketDataset:
    return MarketDataset(make_demo_analysis(), source=SYNTHETIC_SOURCE)


def load_real_dataset() -> MarketDataset:
    """Adapter: Member 1's cached StockAnalysis -> Member 3's MarketDataset.

    portfolio_data.DatasetError propagates; PortfolioService turns any loader
    failure into ServiceUnavailable (HTTP 503) and does not cache it.
    """
    from portfolio_data import load_analysis  # imported lazily: synthetic mode needs no data
    analysis = load_analysis()
    return MarketDataset(analysis, source=analysis.data_source,
                         first_date=date.fromisoformat(analysis.dates[0]),
                         last_date=date.fromisoformat(analysis.dates[-1]))


def create_service_app(load_dataset, *, demo=False, notice=None, config=None):
    """Flask app whose RESULT_BUILDER is a PortfolioService over load_dataset."""
    service = PortfolioService(load_dataset)
    app = create_app({"DEMO_MODE": demo, "DEMO_NOTICE": notice,
                      "RESULT_BUILDER": service, **(config or {})})
    app.extensions["portfolio_service"] = service
    return app


def create_synthetic_app(config=None):
    # Never turn the demo banner off while the data is synthetic.
    return create_service_app(load_synthetic_dataset, demo=True,
                              notice=SYNTHETIC_NOTICE, config=config)


def create_real_app(config=None):
    # Real provider data, so the synthetic-data banner is off.
    return create_service_app(load_real_dataset, demo=False, config=config)
