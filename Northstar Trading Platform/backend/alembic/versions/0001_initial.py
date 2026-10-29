"""Create local watchlist and simulation tables."""
from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("watchlist", sa.Column("id",sa.Integer(),primary_key=True), sa.Column("symbol",sa.String(32),nullable=False), sa.Column("asset_type",sa.String(16),nullable=False), sa.Column("created_at",sa.DateTime(timezone=True),nullable=False))
    op.create_index("ix_watchlist_symbol","watchlist",["symbol"],unique=True)
    op.create_table("portfolio_config", sa.Column("id",sa.Integer(),primary_key=True),sa.Column("initial_cash",sa.Float(),nullable=False))
    op.create_table("simulated_trades", sa.Column("id",sa.Integer(),primary_key=True),sa.Column("symbol",sa.String(32),nullable=False),sa.Column("side",sa.String(4),nullable=False),sa.Column("quantity",sa.Float(),nullable=False),sa.Column("price",sa.Float(),nullable=False),sa.Column("fee",sa.Float(),nullable=False),sa.Column("executed_at",sa.DateTime(timezone=True),nullable=False))
    op.create_index("ix_simulated_trades_symbol","simulated_trades",["symbol"])

def downgrade():
    op.drop_index("ix_simulated_trades_symbol",table_name="simulated_trades"); op.drop_table("simulated_trades")
    op.drop_table("portfolio_config"); op.drop_index("ix_watchlist_symbol",table_name="watchlist"); op.drop_table("watchlist")
