"""Create persistent simulated trading bot state and event log."""

from alembic import op
import sqlalchemy as sa

revision = "0003_paper_bot"
down_revision = "0002_watchlist_state"
branch_labels = None
depends_on = None


def upgrade():
    tables = set(sa.inspect(op.get_bind()).get_table_names())
    if "paper_bot_config" not in tables:
        op.create_table(
            "paper_bot_config",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("active", sa.Boolean(), nullable=False, server_default=sa.false()),
            sa.Column("symbol", sa.String(length=32), nullable=False, server_default="AAPL"),
            sa.Column("asset_type", sa.String(length=16), nullable=False, server_default="stock"),
            sa.Column("strategy", sa.String(length=16), nullable=False, server_default="sma"),
            sa.Column("fast", sa.Integer(), nullable=False, server_default="20"),
            sa.Column("slow", sa.Integer(), nullable=False, server_default="50"),
            sa.Column("max_allocation_pct", sa.Float(), nullable=False, server_default="10"),
            sa.Column("fee_bps", sa.Float(), nullable=False, server_default="10"),
            sa.Column("slippage_bps", sa.Float(), nullable=False, server_default="5"),
            sa.Column("position_qty", sa.Float(), nullable=False, server_default="0"),
            sa.Column("last_bar_timestamp", sa.String(length=40), nullable=True),
            sa.Column("last_signal", sa.Integer(), nullable=True),
            sa.Column("status", sa.String(length=20), nullable=False, server_default="stopped"),
            sa.Column("message", sa.String(length=240), nullable=False, server_default="Bot detenido."),
            sa.Column("last_price", sa.Float(), nullable=True),
        )
    if "paper_bot_events" not in tables:
        op.create_table(
            "paper_bot_events",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("symbol", sa.String(length=32), nullable=False),
            sa.Column("event_type", sa.String(length=20), nullable=False),
            sa.Column("detail", sa.String(length=240), nullable=False),
            sa.Column("price", sa.Float(), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_paper_bot_events_symbol", "paper_bot_events", ["symbol"])


def downgrade():
    tables = set(sa.inspect(op.get_bind()).get_table_names())
    if "paper_bot_events" in tables:
        op.drop_index("ix_paper_bot_events_symbol", table_name="paper_bot_events")
        op.drop_table("paper_bot_events")
    if "paper_bot_config" in tables:
        op.drop_table("paper_bot_config")
