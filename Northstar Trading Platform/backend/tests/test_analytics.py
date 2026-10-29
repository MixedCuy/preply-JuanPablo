import pytest
from app.analytics import indicators, run_backtest


def bars(n=100):
    return [
        {
            "timestamp": f"2025-01-{(i % 28) + 1:02d}",
            "close": 100 + i * 0.4,
            "open": 99 + i * 0.4,
            "high": 101 + i * 0.4,
            "low": 98 + i * 0.4,
            "volume": 1000,
        }
        for i in range(n)
    ]


def test_indicators_are_added_and_ordered():
    result = indicators(list(reversed(bars(40))))
    assert len(result) == 40
    assert {"sma20", "ema20", "rsi14", "macd", "bb_upper", "bb_lower"} <= result[-1].keys()
    assert result[0]["timestamp"] <= result[-1]["timestamp"]


def test_backtest_metrics_are_finite():
    result = run_backtest(bars(), initial_cash=10000)
    assert result["final_equity"] > 0
    assert result["trade_count"] >= 0
    assert len(result["equity_curve"]) == 100


def test_backtest_rejects_short_series():
    with pytest.raises(ValueError):
        run_backtest(bars(2))
