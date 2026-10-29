"""Track the latest live trade received by the simulated bot."""

from alembic import op
import sqlalchemy as sa

revision = "0004_paper_bot_live_ticks"
down_revision = "0003_paper_bot"
branch_labels = None
depends_on = None


def upgrade():
    columns = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("paper_bot_config")}
    if "last_trade_timestamp" not in columns:
        op.add_column(
            "paper_bot_config", sa.Column("last_trade_timestamp", sa.String(length=40), nullable=True)
        )


def downgrade():
    columns = {column["name"] for column in sa.inspect(op.get_bind()).get_columns("paper_bot_config")}
    if "last_trade_timestamp" in columns:
        op.drop_column("paper_bot_config", "last_trade_timestamp")
