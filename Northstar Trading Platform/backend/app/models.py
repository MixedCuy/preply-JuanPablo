from datetime import datetime, timezone
from sqlalchemy import DateTime, Float, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


class WatchItem(Base):
    __tablename__ = "watchlist"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    symbol: Mapped[str] = mapped_column(String(32), unique=True, index=True)
    asset_type: Mapped[str] = mapped_column(String(16), default="stock")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class WatchlistState(Base):
    __tablename__ = "watchlist_state"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    initialized: Mapped[bool] = mapped_column(default=False)


class PortfolioConfig(Base):
    __tablename__ = "portfolio_config"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    initial_cash: Mapped[float] = mapped_column(Float, default=100000.0)


class SimTrade(Base):
    __tablename__ = "simulated_trades"
    __table_args__ = (UniqueConstraint("id"),)
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    symbol: Mapped[str] = mapped_column(String(32), index=True)
    side: Mapped[str] = mapped_column(String(4))
    quantity: Mapped[float] = mapped_column(Float)
    price: Mapped[float] = mapped_column(Float)
    fee: Mapped[float] = mapped_column(Float, default=0)
    executed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class PaperBotConfig(Base):
    __tablename__ = "paper_bot_config"
    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    active: Mapped[bool] = mapped_column(default=False)
    symbol: Mapped[str] = mapped_column(String(32), default="AAPL")
    asset_type: Mapped[str] = mapped_column(String(16), default="stock")
    strategy: Mapped[str] = mapped_column(String(16), default="sma")
    fast: Mapped[int] = mapped_column(Integer, default=20)
    slow: Mapped[int] = mapped_column(Integer, default=50)
    max_allocation_pct: Mapped[float] = mapped_column(Float, default=10.0)
    fee_bps: Mapped[float] = mapped_column(Float, default=10.0)
    slippage_bps: Mapped[float] = mapped_column(Float, default=5.0)
    position_qty: Mapped[float] = mapped_column(Float, default=0.0)
    last_bar_timestamp: Mapped[str | None] = mapped_column(String(40), nullable=True)
    last_trade_timestamp: Mapped[str | None] = mapped_column(String(40), nullable=True)
    last_signal: Mapped[int | None] = mapped_column(Integer, nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="stopped")
    message: Mapped[str] = mapped_column(String(240), default="Bot detenido.")
    last_price: Mapped[float | None] = mapped_column(Float, nullable=True)


class PaperBotEvent(Base):
    __tablename__ = "paper_bot_events"
    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    symbol: Mapped[str] = mapped_column(String(32), index=True)
    event_type: Mapped[str] = mapped_column(String(20))
    detail: Mapped[str] = mapped_column(String(240))
    price: Mapped[float | None] = mapped_column(Float, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
