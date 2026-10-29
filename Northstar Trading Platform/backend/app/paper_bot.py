import asyncio
from datetime import datetime, timedelta, timezone

from app.analytics import strategy_positions
from app.database import SessionLocal
from app.models import PaperBotConfig, PaperBotEvent, SimTrade
from app.market_stream import stream_market_data
from app.portfolio import portfolio_state
from app.providers.alpaca import ProviderError, fetch_bars


def add_bot_event(db, config: PaperBotConfig, event_type: str, detail: str, price=None):
    db.add(
        PaperBotEvent(
            symbol=config.symbol,
            event_type=event_type,
            detail=detail[:240],
            price=price,
        )
    )


def parse_timestamp(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def completed_minute_bars(bars: list[dict], now: datetime):
    minute = timedelta(minutes=1)
    return [
        bar
        for bar in bars
        if bar.get("timestamp")
        and parse_timestamp(bar["timestamp"]) + minute <= now
        and bar.get("close") is not None
    ]


def execute_paper_order(db, config: PaperBotConfig, side: str, bar: dict):
    portfolio_config, _, cash, positions, _ = portfolio_state(db)
    position = positions.get(config.symbol, {"quantity": 0.0})
    fee_rate = config.fee_bps / 10000
    slippage_rate = config.slippage_bps / 10000
    market_price = float(bar["close"])

    if side == "buy":
        budget = min(cash, portfolio_config.initial_cash * config.max_allocation_pct / 100)
        fill_price = market_price * (1 + slippage_rate)
        quantity = round(budget / (fill_price * (1 + fee_rate)), 6) if budget > 0 else 0
        if quantity <= 0:
            add_bot_event(db, config, "signal", "Señal de compra ignorada: no hay efectivo disponible.", market_price)
            return
    else:
        available = min(config.position_qty, position["quantity"])
        quantity = round(available, 6)
        fill_price = market_price * (1 - slippage_rate)
        if quantity <= 0:
            config.position_qty = 0
            return

    fee = quantity * fill_price * fee_rate
    db.add(
        SimTrade(
            symbol=config.symbol,
            side=side,
            quantity=quantity,
            price=fill_price,
            fee=fee,
        )
    )
    db.flush()
    if side == "buy":
        config.position_qty += quantity
        detail = (
            f"Compra simulada de {quantity:g} unidades tras señal {config.strategy.upper()}. "
            f"Presupuesto máximo: {config.max_allocation_pct:g}% del capital inicial."
        )
    else:
        config.position_qty = max(0, config.position_qty - quantity)
        detail = f"Venta simulada de {quantity:g} unidades tras señal bajista {config.strategy.upper()}."
    add_bot_event(db, config, side, detail, fill_price)


class PaperBotManager:
    def __init__(self):
        self._task: asyncio.Task | None = None
        self._stop_event: asyncio.Event | None = None
        self._lock = asyncio.Lock()
        self._history: list[float] = []
        self._live_minute: str | None = None
        self._live_minute_close: float | None = None

    async def start(self):
        async with self._lock:
            if self._task and not self._task.done():
                raise RuntimeError("Paper bot is already running")
            self._history = []
            self._live_minute = None
            self._live_minute_close = None
            self._stop_event = asyncio.Event()
            self._task = asyncio.create_task(self._run(self._stop_event))

    async def stop(self):
        async with self._lock:
            task, stop_event = self._task, self._stop_event
            if stop_event:
                stop_event.set()
        if task and not task.done():
            await task

    async def _run(self, stop_event: asyncio.Event):
        try:
            await self._initialize()
            while not stop_event.is_set():
                try:
                    await self._connect_stream(stop_event)
                except ProviderError:
                    self._set_error("No se pudo conectar al flujo de operaciones de Alpaca.")
                    return
                except Exception:
                    self._set_error("El bot se detuvo por un error de conexión. Revisa el backend.")
                    return
                if not stop_event.is_set():
                    await self._set_stream_status("reconnecting", "Flujo interrumpido; reintentando conexión.")
                    try:
                        await asyncio.wait_for(stop_event.wait(), timeout=3)
                    except TimeoutError:
                        continue
        except ProviderError:
            self._set_error("No se pudieron consultar barras recientes de Alpaca.")
        except Exception:
            self._set_error("El bot se detuvo por un error. Revisa los registros del backend.")

    async def _initialize(self):
        with SessionLocal() as db:
            config = db.get(PaperBotConfig, 1)
            if not config or not config.active:
                return
            symbol, asset_type = config.symbol, config.asset_type
            fast, slow, strategy = config.fast, config.slow, config.strategy
        bars, _ = await fetch_bars(symbol, asset_type, "1Min", 3)
        completed = completed_minute_bars(bars, datetime.now(timezone.utc))

        with SessionLocal() as db:
            config = db.get(PaperBotConfig, 1)
            if not config or not config.active:
                return
            closes = [float(bar["close"]) for bar in completed]
            self._history = closes[-200:]
            self._live_minute = None
            self._live_minute_close = None
            config.status = "warming" if len(completed) < slow + 1 else "waiting"
            config.message = (
                f"Cargando al menos {slow + 1} minutos cerrados para preparar la estrategia."
                if len(completed) < slow + 1
                else "Historial listo; esperando el siguiente precio en tiempo real."
            )
            if len(completed) < slow + 1:
                db.commit()
                return

            if not closes:
                db.commit()
                return
            states = strategy_positions(closes, strategy, fast, slow)
            config.last_price = closes[-1]
            config.last_bar_timestamp = completed[-1]["timestamp"]
            if config.last_signal is None and len(completed) >= slow + 1:
                config.last_signal = int(states[-1])
                add_bot_event(
                    db,
                    config,
                    "started",
                    "Historial de 1 minuto cargado; el bot evaluará cada operación recibida por WebSocket.",
                    closes[-1],
                )
            db.commit()

    async def _connect_stream(self, stop_event: asyncio.Event):
        with SessionLocal() as db:
            config = db.get(PaperBotConfig, 1)
            if not config or not config.active:
                return
            symbol, asset_type = config.symbol, config.asset_type
        await stream_market_data(
            symbol,
            asset_type,
            lambda message: self._handle_market_message(message, stop_event),
            include_bars=False,
        )

    async def _handle_market_message(self, message: dict, stop_event: asyncio.Event):
        if message.get("type") == "status":
            status = message.get("status")
            if status == "error":
                self._set_error("Alpaca rechazó el flujo de datos. Revisa el acceso al feed.")
                stop_event.set()
            elif status == "connected":
                await self._set_stream_status(
                    "running", "Conectado; estrategia evaluada con cada operación recibida en vivo."
                )
            return
        event = message.get("event", {})
        if event.get("T") == "t" and event.get("p") is not None:
            self._evaluate_tick(float(event["p"]), event.get("t"))

    def _evaluate_tick(self, price: float, timestamp: str | None):
        if not self._history:
            return
        if timestamp:
            minute_key = timestamp[:16]
            if self._live_minute and minute_key != self._live_minute:
                if self._live_minute_close is not None:
                    self._history.append(self._live_minute_close)
                    self._history = self._history[-200:]
            self._live_minute = minute_key
        self._live_minute_close = price
        with SessionLocal() as db:
            config = db.get(PaperBotConfig, 1)
            if not config or not config.active:
                return
            config.last_price = price
            config.last_trade_timestamp = timestamp
            if len(self._history) < config.slow:
                config.status = "warming"
                config.message = f"Esperando {config.slow} cierres de minuto para preparar la estrategia."
                db.commit()
                return
            states = strategy_positions(
                self._history + [price], config.strategy, config.fast, config.slow
            )
            current_target = int(states[-1])
            previous_target = config.last_signal
            config.status = "running"
            config.message = "Precio en vivo recibido; la estrategia se revisa en cada operación del feed."
            if previous_target is None:
                config.last_signal = current_target
            elif previous_target != current_target:
                direction = "alcista" if current_target else "bajista"
                add_bot_event(
                    db,
                    config,
                    "signal",
                    f"Señal {direction} detectada en tiempo real, antes del cierre del minuto.",
                    price,
                )
                if current_target and config.position_qty <= 1e-9:
                    execute_paper_order(db, config, "buy", {"close": price})
                elif not current_target and config.position_qty > 1e-9:
                    execute_paper_order(db, config, "sell", {"close": price})
                config.last_signal = current_target
            db.commit()

    async def _set_stream_status(self, status: str, message: str):
        with SessionLocal() as db:
            config = db.get(PaperBotConfig, 1)
            if config and config.active:
                config.status = status
                config.message = message
                db.commit()

    def _set_error(self, message: str):
        with SessionLocal() as db:
            config = db.get(PaperBotConfig, 1)
            if config:
                config.active = False
                config.status = "error"
                config.message = message
                add_bot_event(db, config, "error", message)
                db.commit()
