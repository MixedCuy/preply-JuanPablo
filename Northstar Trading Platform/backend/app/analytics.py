import numpy as np
import pandas as pd


def strategy_positions(close, strategy: str = "sma", fast: int = 20, slow: int = 50):
    """Return the long/flat target used by both backtests and the paper bot."""
    prices = pd.Series(close, dtype=float)
    if strategy == "rsi":
        delta = prices.diff()
        avg_gain = delta.clip(lower=0).ewm(alpha=1 / 14, min_periods=14, adjust=False).mean()
        avg_loss = -delta.clip(upper=0).ewm(alpha=1 / 14, min_periods=14, adjust=False).mean()
        rsi = (100 - 100 / (1 + avg_gain / avg_loss.replace(0, np.nan))).fillna(50)
        desired = (rsi < 30).astype(int)
    elif strategy == "trend":
        desired = (prices > prices.ewm(span=slow, adjust=False).mean()).astype(int)
    else:
        fast_average = prices.rolling(fast, min_periods=1).mean()
        slow_average = prices.rolling(slow, min_periods=1).mean()
        desired = (fast_average > slow_average).astype(int)
    return desired.to_numpy(dtype=int)


def indicators(bars: list[dict]) -> list[dict]:
    if not bars:
        return []
    df = pd.DataFrame(bars).sort_values("timestamp").reset_index(drop=True)
    close = pd.to_numeric(df["close"], errors="coerce")
    df["sma20"] = close.rolling(20, min_periods=1).mean()
    df["ema20"] = close.ewm(span=20, adjust=False).mean()
    delta = close.diff()
    gain, loss = delta.clip(lower=0), -delta.clip(upper=0)
    avg_gain, avg_loss = (
        gain.ewm(alpha=1 / 14, min_periods=14, adjust=False).mean(),
        loss.ewm(alpha=1 / 14, min_periods=14, adjust=False).mean(),
    )
    rs = avg_gain / avg_loss.replace(0, np.nan)
    df["rsi14"] = (100 - 100 / (1 + rs)).fillna(50)
    ema12, ema26 = close.ewm(span=12, adjust=False).mean(), close.ewm(span=26, adjust=False).mean()
    df["macd"] = ema12 - ema26
    df["macd_signal"] = df["macd"].ewm(span=9, adjust=False).mean()
    middle = close.rolling(20, min_periods=1).mean()
    std = close.rolling(20, min_periods=1).std().fillna(0)
    df["bb_upper"], df["bb_lower"] = middle + 2 * std, middle - 2 * std
    return df.replace({np.nan: None}).to_dict(orient="records")


def run_backtest(
    bars: list[dict],
    strategy: str = "sma",
    initial_cash: float = 10000,
    fee_pct: float = 0.001,
    slippage_pct: float = 0.0005,
    fast: int = 20,
    slow: int = 50,
    periods_per_year: int = 252,
) -> dict:
    """Signals use close[t], fills use next close; one long position, costs on each fill."""
    df = pd.DataFrame(bars).sort_values("timestamp")
    close = (
        pd.to_numeric(df.get("close", pd.Series(dtype=float)), errors="coerce").dropna().to_numpy()
    )
    if len(close) < 3 or initial_cash <= 0:
        raise ValueError("At least three valid bars and positive initial cash are required")
    desired = strategy_positions(close, strategy, fast, slow)
    cash, qty, equity, trades = float(initial_cash), 0.0, [float(initial_cash)], []
    round_trips = []
    entry_cost = 0.0
    for i in range(1, len(close)):
        target = int(desired[i - 1])
        price = close[i] * (1 + slippage_pct if target else 1 - slippage_pct)
        if target and qty == 0:
            qty = cash / (price * (1 + fee_pct))
            fee = qty * price * fee_pct
            cash -= qty * price + fee
            entry_cost = qty * price + fee
            trades.append(
                {
                    "side": "buy",
                    "timestamp": df.iloc[i].get("timestamp"),
                    "price": price,
                    "quantity": qty,
                    "fee": fee,
                }
            )
        elif not target and qty:
            proceeds = qty * price
            fee = proceeds * fee_pct
            cash += proceeds - fee
            round_trips.append(proceeds - fee - entry_cost)
            trades.append(
                {
                    "side": "sell",
                    "timestamp": df.iloc[i].get("timestamp"),
                    "price": price,
                    "quantity": qty,
                    "fee": fee,
                }
            )
            qty = 0
        equity.append(cash + qty * close[i])
    curve = np.asarray(equity)
    returns = np.diff(curve) / curve[:-1]
    peak = np.maximum.accumulate(curve)
    drawdown = curve / peak - 1
    years = len(returns) / periods_per_year
    total = curve[-1] / initial_cash - 1
    return {
        "initial_cash": initial_cash,
        "final_equity": float(curve[-1]),
        "total_return": float(total),
        "annualized_return": float((curve[-1] / initial_cash) ** (1 / years) - 1)
        if years >= 1
        else None,
        "max_drawdown": float(drawdown.min()),
        "volatility": float(np.std(returns, ddof=1) * np.sqrt(periods_per_year))
        if len(returns) > 1
        else 0,
        "sharpe": float(np.mean(returns) / np.std(returns, ddof=1) * np.sqrt(periods_per_year))
        if len(returns) > 1 and np.std(returns, ddof=1) > 0
        else None,
        "trades": trades,
        "trade_count": len(trades),
        "round_trip_count": len(round_trips),
        "win_rate": float(sum(pnl > 0 for pnl in round_trips) / len(round_trips))
        if round_trips
        else None,
        "average_gain": float(np.mean([pnl for pnl in round_trips if pnl > 0]))
        if any(pnl > 0 for pnl in round_trips)
        else None,
        "average_loss": float(np.mean([pnl for pnl in round_trips if pnl < 0]))
        if any(pnl < 0 for pnl in round_trips)
        else None,
        "benchmark_return": float(close[-1] / close[0] - 1),
        "annualization_periods": periods_per_year,
        "equity_curve": [float(v) for v in curve],
    }
