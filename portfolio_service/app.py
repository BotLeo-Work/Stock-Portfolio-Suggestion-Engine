"""Runnable entrypoints that connect Member 3's service to Member 4's interface.

Synthetic data until Member 1's dataset arrives (demo banner stays on):
    python -m flask --app portfolio_service.app:create_synthetic_app run

With Member 1's loader (a callable returning MarketDataset), banner off:
    app = create_service_app(load_dataset)
"""
from portfolio_optimizer.demo_data import make_demo_analysis
from portfolio_web import create_app
from .service import MarketDataset, PortfolioService

SYNTHETIC_SOURCE = "Module 2 synthetic 16-stock fixture; not provider data"
SYNTHETIC_NOTICE = ("The application service and optimizer are connected to invented test inputs. "
                    "Returns and sector labels are synthetic; the historical dataset is not connected yet.")


def load_synthetic_dataset() -> MarketDataset:
    return MarketDataset(make_demo_analysis(), source=SYNTHETIC_SOURCE)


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
