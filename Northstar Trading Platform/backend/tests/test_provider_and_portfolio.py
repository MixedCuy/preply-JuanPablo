from datetime import datetime, timezone

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.main import portfolio_state, safe_symbol
from app.models import PortfolioConfig, SimTrade
from app.providers.alpaca import normalize_bars


def test_symbol_validation():
    assert safe_symbol(" btc/usd ") == "BTC/USD"
    with pytest.raises(Exception):
        safe_symbol("AAPL?secret=true")


def test_provider_bar_normalization():
    raw = [{"t": "2025-01-01T00:00:00Z", "o": 1, "h": 2, "l": 0.5, "c": 1.5, "v": 10, "vw": 1.4}]
    assert normalize_bars(raw) == [
        {
            "timestamp": "2025-01-01T00:00:00Z",
            "open": 1,
            "high": 2,
            "low": 0.5,
            "close": 1.5,
            "volume": 10,
            "vwap": 1.4,
        }
    ]


def test_virtual_portfolio_uses_weighted_average_cost():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add(PortfolioConfig(id=1, initial_cash=1000))
        session.add_all(
            [
                SimTrade(
                    id=1,
                    symbol="AAPL",
                    side="buy",
                    quantity=2,
                    price=100,
                    fee=1,
                    executed_at=datetime.now(timezone.utc),
                ),
                SimTrade(
                    id=2,
                    symbol="AAPL",
                    side="buy",
                    quantity=1,
                    price=200,
                    fee=2,
                    executed_at=datetime.now(timezone.utc),
                ),
                SimTrade(
                    id=3,
                    symbol="AAPL",
                    side="sell",
                    quantity=1,
                    price=180,
                    fee=1,
                    executed_at=datetime.now(timezone.utc),
                ),
            ]
        )
        session.commit()
        config, _, cash, positions, realized = portfolio_state(session)
        assert config.initial_cash == 1000
        assert cash == pytest.approx(776)
        assert positions["AAPL"]["quantity"] == pytest.approx(2)
        assert realized == pytest.approx(44.6666667)
