# Northstar Trading Platform

Dark market analysis and virtual portfolio application. It never sends real orders. Without Alpaca credentials it runs in clearly labeled demo mode; demo OHLCV bars are deterministic synthetic illustrations and must not be used for investment decisions.

## Requirements

- Python 3.12+ (Python 3.13 supported)
- Node.js 20+
- Docker Desktop for persistent PostgreSQL (optional; SQLite is used as a local fallback)

## Start on Windows PowerShell

1. Copy `.env.example` to `.env`. Leave the Alpaca keys blank to use demo mode. Add keys locally when ready to test read-only market data; never commit `.env`.
2. Start PostgreSQL: `docker compose up -d postgres`. The compose credentials are for local development only.
3. In a PowerShell terminal:

   ```powershell
   cd backend
   py -3.12 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install -e ".[dev]"
   alembic upgrade head
   uvicorn app.main:app --reload --port 8000
   ```

   To use the installed Python version, replace `py -3.12` with `python`.

4. In another PowerShell terminal (or start it with `./scripts/start-frontend.ps1` after installation):

   ```powershell
   cd frontend
   npm install
   npm run dev
   ```

For the API, you can also use `./scripts/start-backend.ps1` after creating the virtual environment and installing dependencies. Open http://localhost:5173. API docs are at http://localhost:8000/docs. API uses port 8000, Vite 5173, PostgreSQL 5432.

For a local SQLite fallback, remove/comment `DATABASE_URL` in `.env` and start Alembic and the API from `backend`; a `backend/trading.db` file is used. PostgreSQL is the persistent default when using the provided `.env.example`.

## Alpaca data

Set `APCA_API_KEY_ID`, `APCA_API_SECRET_KEY`, and `DEMO_MODE=false` in `.env` to enable Alpaca; keep `APCA_DATA_FEED=iex` for the free stock feed. The application loads chart history through REST and opens a backend-to-Alpaca WebSocket for the selected symbol's trades and bars. The browser receives relayed market events; API credentials stay in the backend. The free Basic stocks feed is IEX-only and has a 30-symbol stream limit; it does not represent the consolidated US market. Crypto uses Alpaca's separate crypto stream. The app never sends real orders. Missing credentials keep the app in labeled demo mode; provider authorization and network failures are returned without secret values.

## Functionality

- Historical bars, candlesticks, volume and SMA overlay; selectable symbol and periods. The Overview includes “Hoy en vivo” with minute bars from the current session and trades received over Alpaca WebSocket. Update frequency depends on available trades and feed entitlements; a new price every second is not guaranteed.
- RSI, EMA, MACD and Bollinger Band calculations in the API.
- Persistent watchlist.
- Virtual long-only portfolio with cash/position checks, fees, realized P&L and estimated unrealized P&L.
- Automated paper-trading bot for the selected symbol. It loads recent completed 1-minute bars to initialize the configured strategy, then evaluates every trade received over Alpaca WebSocket without waiting for the minute to close. Its displayed last price refreshes once per second while active; actual updates depend on trades delivered by the free IEX feed, so a new tick every second is not guaranteed. The bot starts with the virtual portfolio balance (default $100,000), caps each position at 10% by default, logs decisions, and never sends broker orders. It requires active Alpaca market data.
- SMA crossover, RSI threshold, and trend-following backtests. Signals use prior close and fill at the next close; fees and slippage are configurable through the API.
- Backtest Sharpe uses a zero risk-free rate; annualization approximates 252 stock sessions, 365 crypto days, or 52 weeks per year and is shown in the result assumptions.
- No authentication is provided. This is intended for a trusted local environment, not deployment as a multi-user service.
- Open “Guía del panel” in the header for a plain-language explanation of dashboard controls.

## Quality checks

```powershell
cd backend
pytest
ruff check app tests
cd ..\frontend
npm run lint
npm run build
```

No tests or checks are implied to have passed until run locally. Unit tests use local inputs and do not require Alpaca credentials.
