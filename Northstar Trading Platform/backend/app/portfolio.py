from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import PortfolioConfig, SimTrade


def portfolio_state(db: Session):
    config = db.get(PortfolioConfig, 1)
    if not config:
        config = PortfolioConfig(id=1, initial_cash=100000)
        db.add(config)
        db.commit()
    trades = db.scalars(select(SimTrade).order_by(SimTrade.executed_at, SimTrade.id)).all()
    cash, positions = config.initial_cash, {}
    realized = 0.0
    for trade in trades:
        position = positions.setdefault(trade.symbol, {"quantity": 0.0, "cost": 0.0})
        if trade.side == "buy":
            cash -= trade.quantity * trade.price + trade.fee
            position["cost"] += trade.quantity * trade.price + trade.fee
            position["quantity"] += trade.quantity
        else:
            if trade.quantity > position["quantity"]:
                continue
            average_cost = position["cost"] / position["quantity"] if position["quantity"] else 0
            realized += trade.quantity * (trade.price - average_cost) - trade.fee
            position["cost"] -= average_cost * trade.quantity
            position["quantity"] -= trade.quantity
            cash += trade.quantity * trade.price - trade.fee
    positions = {symbol: pos for symbol, pos in positions.items() if pos["quantity"] > 1e-9}
    return config, trades, cash, positions, realized
