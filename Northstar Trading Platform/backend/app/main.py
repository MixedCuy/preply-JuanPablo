import asyncio
from datetime import datetime, timedelta, timezone
from typing import Literal
from fastapi import Depends, FastAPI, HTTPException, Query, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.analytics import indicators, run_backtest
from app.config import settings
from app.database import Base, SessionLocal, engine, get_db
from app.models import PaperBotConfig, PaperBotEvent, PortfolioConfig, SimTrade, WatchItem, WatchlistState
from app.paper_bot import PaperBotManager, add_bot_event
from app.portfolio import portfolio_state
from app.market_stream import stream_market_data
from app.providers.alpaca import ProviderError, fetch_bars

app = FastAPI(
    title="Trading Platform API",
    version="0.1.0",
    description="Market analysis and simulation only; no real orders.",
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[x.strip() for x in settings.cors_origins.split(",")],
    allow_methods=["*"],
    allow_headers=["*"],
)
Base.metadata.create_all(bind=engine)
paper_bot_manager = PaperBotManager()
DEFAULTS = [
    ("AAPL", "stock"),
    ("MSFT", "stock"),
    ("AMZN", "stock"),
    ("NVDA", "stock"),
    ("TSLA", "stock"),
    ("BTC/USD", "crypto"),
    ("ETH/USD", "crypto"),
]


class WatchIn(BaseModel):
    symbol: str = Field(min_length=1, max_length=32)
    asset_type: Literal["stock", "crypto"] = "stock"


class CashIn(BaseModel):
    initial_cash: float = Field(gt=0, le=100_000_000)


class TradeIn(BaseModel):
    symbol: str = Field(min_length=1, max_length=32)
    side: str
    quantity: float = Field(gt=0)
    price: float = Field(gt=0)
    fee: float = Field(default=0, ge=0)


class BacktestIn(BaseModel):
    symbol: str = Field(default="AAPL", min_length=1, max_length=32)
    asset_type: Literal["stock", "crypto"] = "stock"
    timeframe: Literal["1Min", "5Min", "15Min", "1Hour", "1Day", "1Week"] = "1Day"
    days: int = Field(default=365, ge=10, le=365)
    strategy: Literal["sma", "rsi", "trend"] = "sma"
    initial_cash: float = Field(default=10000, gt=0, le=100_000_000)
    fee_pct: float = Field(default=0.001, ge=0, le=0.05)
    slippage_pct: float = Field(default=0.0005, ge=0, le=0.05)
    fast: int = Field(default=20, ge=2, le=500)
    slow: int = Field(default=50, ge=3, le=1000)

    @model_validator(mode="after")
    def validate_periods(self):
        if self.fast >= self.slow:
            raise ValueError("fast period must be less than slow period")
        return self


class PaperBotStartIn(BaseModel):
    symbol: str = Field(min_length=1, max_length=32)
    asset_type: Literal["stock", "crypto"] = "stock"
    strategy: Literal["sma", "rsi", "trend"] = "sma"
    fast: int = Field(default=20, ge=2, le=500)
    slow: int = Field(default=50, ge=3, le=1000)
    max_allocation_pct: float = Field(default=10, ge=1, le=100)
    fee_bps: float = Field(default=10, ge=0, le=500)
    slippage_bps: float = Field(default=5, ge=0, le=500)

    @model_validator(mode="after")
    def validate_periods(self):
        if self.fast >= self.slow:
            raise ValueError("fast period must be less than slow period")
        return self


def safe_symbol(value: str):
    value = value.strip().upper()
    if not value or any(c not in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/.-_" for c in value):
        raise HTTPException(422, "Invalid symbol")
    return value


@app.get("/api/v1/health")
def health():
    return {
        "status": "ok",
        "mode": "alpaca" if settings.alpaca_active else "demo",
        "real_orders_enabled": False,
    }


@app.on_event("startup")
def stop_bot_after_backend_restart():
    # Require an explicit restart from the UI after a backend restart.
    with SessionLocal() as db:
        config = db.get(PaperBotConfig, 1)
        if config and config.active:
            config.active = False
            config.position_qty = 0
            config.status = "stopped"
            config.message = "El backend reinició; inicia el bot de nuevo cuando estés listo."
            add_bot_event(db, config, "stopped", config.message)
            db.commit()


@app.websocket("/api/v1/stream/market")
async def market_stream(websocket: WebSocket):
    symbol = websocket.query_params.get("symbol", "").strip().upper()
    asset_type = websocket.query_params.get("asset_type", "stock")
    if not symbol or any(c not in "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789/.-_" for c in symbol):
        await websocket.close(code=1008, reason="Invalid symbol")
        return
    if asset_type not in {"stock", "crypto"}:
        await websocket.close(code=1008, reason="Invalid asset type")
        return

    await websocket.accept()
    if not settings.alpaca_active:
        await websocket.send_json(
            {
                "type": "status",
                "status": "demo",
                "message": "El streaming requiere credenciales de Alpaca y DEMO_MODE=false.",
            }
        )
        await websocket.close(code=1000)
        return

    async def send(payload: dict):
        await websocket.send_json(payload)

    async def watch_client():
        while True:
            await websocket.receive_text()

    stream_task = asyncio.create_task(stream_market_data(symbol, asset_type, send))
    client_task = asyncio.create_task(watch_client())
    try:
        done, pending = await asyncio.wait(
            {stream_task, client_task}, return_when=asyncio.FIRST_COMPLETED
        )
        for task in done:
            exception = task.exception()
            if exception and not isinstance(exception, WebSocketDisconnect):
                await websocket.send_json(
                    {
                        "type": "status",
                        "status": "error",
                        "message": "No se pudo iniciar el flujo de mercado. Comprueba la conexión a Internet y las credenciales de Alpaca.",
                    }
                )
        for task in pending:
            task.cancel()
        await asyncio.gather(*pending, return_exceptions=True)
    except WebSocketDisconnect:
        pass
    finally:
        for task in (stream_task, client_task):
            if not task.done():
                task.cancel()
        await asyncio.gather(stream_task, client_task, return_exceptions=True)
        try:
            await websocket.close()
        except RuntimeError:
            pass


@app.get("/api/v1/provider")
def provider():
    return {
        "provider": "Alpaca" if settings.alpaca_active else "Demo data",
        "configured": settings.alpaca_active,
        "credentials_present": settings.alpaca_configured,
        "feed": settings.apca_data_feed if settings.alpaca_active else None,
        "message": "Historical bars; feed availability and delay depend on the Alpaca subscription."
        if settings.alpaca_active
        else "Synthetic illustrative bars are active. Configure credentials and set DEMO_MODE=false to use Alpaca.",
    }


def paper_bot_state(db: Session):
    config = db.get(PaperBotConfig, 1)
    if not config:
        config = PaperBotConfig(id=1)
        db.add(config)
        db.commit()
        db.refresh(config)
    portfolio_config, _, _, _, _ = portfolio_state(db)
    events = db.scalars(
        select(PaperBotEvent).order_by(PaperBotEvent.id.desc()).limit(10)
    ).all()
    return {
        "active": config.active,
        "status": config.status,
        "message": config.message,
        "symbol": config.symbol,
        "asset_type": config.asset_type,
        "strategy": config.strategy,
        "fast": config.fast,
        "slow": config.slow,
        "max_allocation_pct": config.max_allocation_pct,
        "position_qty": config.position_qty,
        "last_bar_timestamp": config.last_bar_timestamp,
        "last_trade_timestamp": config.last_trade_timestamp,
        "last_signal": config.last_signal,
        "last_price": config.last_price,
        "initial_cash": portfolio_config.initial_cash,
        "events": [
            {
                "id": event.id,
                "symbol": event.symbol,
                "event_type": event.event_type,
                "detail": event.detail,
                "price": event.price,
                "created_at": event.created_at,
            }
            for event in events
        ],
    }


@app.get("/api/v1/bot")
def get_paper_bot(db: Session = Depends(get_db)):
    return paper_bot_state(db)


@app.post("/api/v1/bot/start")
async def start_paper_bot(body: PaperBotStartIn, db: Session = Depends(get_db)):
    if not settings.alpaca_active:
        raise HTTPException(
            503,
            "El bot requiere datos de mercado de Alpaca. El modo demo no genera señales en vivo.",
        )
    symbol = safe_symbol(body.symbol)
    config = db.get(PaperBotConfig, 1)
    if config and config.active:
        raise HTTPException(409, "El bot ya está activo. Deténlo antes de cambiar su configuración.")
    config = config or PaperBotConfig(id=1)
    config.active = True
    config.symbol = symbol
    config.asset_type = body.asset_type
    config.strategy = body.strategy
    config.fast = body.fast
    config.slow = body.slow
    config.max_allocation_pct = body.max_allocation_pct
    config.fee_bps = body.fee_bps
    config.slippage_bps = body.slippage_bps
    config.position_qty = 0
    config.last_bar_timestamp = None
    config.last_trade_timestamp = None
    config.last_signal = None
    config.last_price = None
    config.status = "starting"
    config.message = "Iniciando y preparando el historial de 1 minuto. Solo se simulan operaciones."
    db.add(config)
    add_bot_event(db, config, "starting", config.message)
    db.commit()
    try:
        await paper_bot_manager.start()
    except RuntimeError as exc:
        config.active = False
        config.status = "error"
        config.message = "Ya existe una tarea del bot en este backend."
        db.commit()
        raise HTTPException(409, config.message) from exc
    return paper_bot_state(db)


@app.post("/api/v1/bot/stop")
async def stop_paper_bot(db: Session = Depends(get_db)):
    config = db.get(PaperBotConfig, 1)
    if config and config.active:
        config.active = False
        config.position_qty = 0
        config.status = "stopped"
        config.message = "Bot detenido. Las posiciones virtuales abiertas permanecen en la cartera."
        add_bot_event(db, config, "stopped", config.message, config.last_price)
        db.commit()
    await paper_bot_manager.stop()
    return paper_bot_state(db)


@app.get("/api/v1/assets")
def assets():
    return [{"symbol": s, "asset_type": t, "currency": "USD"} for s, t in DEFAULTS]


def demo_bars(symbol: str, days: int):
    seed = sum(map(ord, symbol))
    base = 400 if symbol == "AAPL" else 60000 if symbol.startswith("BTC") else 100 + seed
    now = datetime.now(timezone.utc).date()
    out = []
    for i in range(min(days, 365)):
        drift = ((i * 17 + seed) % 101 - 50) / 1200
        close = base * (1 + i * 0.0004 + drift)
        stamp = datetime.combine(
            now - timedelta(days=days - 1 - i), datetime.min.time(), timezone.utc
        ).isoformat()
        out.append(
            {
                "timestamp": stamp,
                "open": close * 0.995,
                "high": close * 1.012,
                "low": close * 0.988,
                "close": close,
                "volume": 1000000 + ((i * 7919 + seed) % 8000000),
                "vwap": close * 0.999,
            }
        )
    return out


@app.get("/api/v1/market/{symbol:path}")
async def market(
    symbol: str,
    asset_type: str = Query("stock", pattern="^(stock|crypto)$"),
    timeframe: str = Query("1Day", pattern="^(1Min|5Min|15Min|1Hour|1Day|1Week)$"),
    days: int = Query(180, ge=1, le=365),
):
    symbol = safe_symbol(symbol)
    if settings.alpaca_active:
        try:
            bars, truncated = await fetch_bars(symbol, asset_type, timeframe, days)
        except ProviderError as exc:
            raise HTTPException(exc.status, exc.message) from exc
        return {
            "symbol": symbol,
            "asset_type": asset_type,
            "currency": "USD",
            "source": "Alpaca historical data",
            "feed": settings.apca_data_feed if asset_type == "stock" else "US",
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "truncated": truncated,
            "message": "History capped at 10,000 bars." if truncated else None,
            "bars": bars,
        }
    bars = demo_bars(symbol, days)
    return {
        "symbol": symbol,
        "asset_type": asset_type,
        "currency": "USD",
        "source": "DEMO · synthetic illustrative data",
        "feed": None,
        "updated_at": datetime.now(timezone.utc).isoformat(),
        "bars": bars,
    }


@app.get("/api/v1/indicators/{symbol:path}")
async def indicator_route(
    symbol: str,
    asset_type: str = Query("stock", pattern="^(stock|crypto)$"),
    timeframe: str = Query("1Day", pattern="^(1Min|5Min|15Min|1Hour|1Day|1Week)$"),
    days: int = Query(180, ge=1, le=365),
):
    result = await market(symbol, asset_type, timeframe, days)
    return {**result, "bars": indicators(result["bars"])}


@app.get("/api/v1/watchlist")
def watchlist(db: Session = Depends(get_db)):
    state = db.get(WatchlistState, 1)
    if not state:
        db.add(WatchlistState(id=1, initialized=True))
        db.add_all([WatchItem(symbol=s, asset_type=t) for s, t in DEFAULTS])
        db.commit()
    items = db.scalars(select(WatchItem).order_by(WatchItem.id)).all()
    return [{"symbol": x.symbol, "asset_type": x.asset_type} for x in items]


@app.post("/api/v1/watchlist", status_code=201)
def add_watch(item: WatchIn, db: Session = Depends(get_db)):
    symbol = safe_symbol(item.symbol)
    existing = db.scalar(select(WatchItem).where(WatchItem.symbol == symbol))
    if existing:
        return {"symbol": existing.symbol, "asset_type": existing.asset_type}
    row = WatchItem(symbol=symbol, asset_type=item.asset_type)
    db.add(row)
    db.commit()
    return {"symbol": row.symbol, "asset_type": row.asset_type}


@app.delete("/api/v1/watchlist/{symbol:path}", status_code=204)
def remove_watch(symbol: str, db: Session = Depends(get_db)):
    row = db.scalar(select(WatchItem).where(WatchItem.symbol == safe_symbol(symbol)))
    if row:
        db.delete(row)
        db.commit()


@app.get("/api/v1/portfolio")
async def portfolio(db: Session = Depends(get_db)):
    config, trades, cash, positions, realized = portfolio_state(db)
    holdings = []
    for s, p in positions.items():
        latest = None
        if settings.alpaca_active:
            try:
                bars, _ = await fetch_bars(s, "crypto" if "/" in s else "stock", "1Day", 10)
                latest = bars[-1]["close"] if bars else None
            except ProviderError:
                latest = None
        else:
            latest = demo_bars(s, 2)[-1]["close"]
        holdings.append(
            {
                "symbol": s,
                "quantity": p["quantity"],
                "average_cost": p["cost"] / p["quantity"],
                "last_price": latest,
                "market_value": latest * p["quantity"] if latest is not None else None,
                "unrealized_pnl": latest * p["quantity"] - p["cost"]
                if latest is not None
                else None,
            }
        )
    return {
        "initial_cash": config.initial_cash,
        "cash": cash,
        "holdings": holdings,
        "market_value": sum(p["market_value"] or 0 for p in holdings),
        "equity": cash + sum(p["market_value"] or 0 for p in holdings),
        "realized_pnl": realized,
        "trade_count": len(trades),
        "note": "Virtual portfolio only. "
        + (
            "Synthetic demo prices; illustrative, not market data."
            if not settings.alpaca_active
            else "Historical closes; market value may be delayed and unavailable for some holdings."
        ),
    }


@app.put("/api/v1/portfolio/cash")
def set_cash(body: CashIn, db: Session = Depends(get_db)):
    if db.scalars(select(SimTrade)).first():
        raise HTTPException(409, "Initial balance cannot change after a trade is recorded")
    config = db.get(PortfolioConfig, 1) or PortfolioConfig(id=1)
    config.initial_cash = body.initial_cash
    db.add(config)
    db.commit()
    return {"initial_cash": config.initial_cash}


@app.get("/api/v1/portfolio/trades")
def list_trades(db: Session = Depends(get_db)):
    rows = db.scalars(select(SimTrade).order_by(SimTrade.executed_at.desc())).all()
    return [
        {
            "id": t.id,
            "symbol": t.symbol,
            "side": t.side,
            "quantity": t.quantity,
            "price": t.price,
            "fee": t.fee,
            "executed_at": t.executed_at,
        }
        for t in rows
    ]


@app.post("/api/v1/portfolio/trades", status_code=201)
def add_trade(body: TradeIn, db: Session = Depends(get_db)):
    side = body.side.lower()
    symbol = safe_symbol(body.symbol)
    if side not in ("buy", "sell"):
        raise HTTPException(422, "side must be buy or sell")
    _, _, cash, positions, _ = portfolio_state(db)
    bot_config = db.get(PaperBotConfig, 1)
    if side == "sell" and bot_config and bot_config.active and symbol == bot_config.symbol:
        manual_available = max(
            0.0,
            positions.get(symbol, {}).get("quantity", 0.0) - bot_config.position_qty,
        )
        if body.quantity > manual_available + 1e-9:
            raise HTTPException(
                409,
                "Some units of this asset are reserved for the active paper bot. Stop the bot before selling them manually.",
            )
    gross = body.quantity * body.price + body.fee
    if side == "buy" and gross > cash + 1e-7:
        raise HTTPException(400, "Insufficient virtual cash")
    if side == "sell" and body.quantity > positions.get(symbol, {}).get("quantity", 0) + 1e-9:
        raise HTTPException(400, "Insufficient virtual position")
    row = SimTrade(symbol=symbol, side=side, quantity=body.quantity, price=body.price, fee=body.fee)
    db.add(row)
    db.commit()
    return {
        "id": row.id,
        "symbol": symbol,
        "side": side,
        "quantity": body.quantity,
        "price": body.price,
        "fee": body.fee,
    }


@app.post("/api/v1/backtests")
async def backtest(body: BacktestIn):
    symbol = safe_symbol(body.symbol)
    bars_response = await market(symbol, body.asset_type, body.timeframe, body.days)
    periods_per_year = {
        "1Min": 252 * 390 if body.asset_type == "stock" else 365 * 1440,
        "5Min": 252 * 78 if body.asset_type == "stock" else 365 * 288,
        "15Min": 252 * 26 if body.asset_type == "stock" else 365 * 96,
        "1Hour": 252 * 6 if body.asset_type == "stock" else 365 * 24,
        "1Day": 252 if body.asset_type == "stock" else 365,
        "1Week": 52,
    }[body.timeframe]
    try:
        metrics = run_backtest(
            bars_response["bars"],
            body.strategy,
            body.initial_cash,
            body.fee_pct,
            body.slippage_pct,
            body.fast,
            body.slow,
            periods_per_year,
        )
    except (ValueError, TypeError) as exc:
        raise HTTPException(422, str(exc)) from exc
    return {
        "symbol": symbol,
        "strategy": body.strategy,
        "source": bars_response["source"],
        "execution_assumption": "Signal at prior bar close, fill at next bar close; long only.",
        "metrics_assumption": "Sharpe uses a zero risk-free rate. Annualization approximates 252 stock sessions, 365 crypto days, or 52 weeks per year.",
        "metrics": metrics,
    }
