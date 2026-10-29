"""Remember that the initial watchlist seed has been applied."""
from alembic import op
import sqlalchemy as sa

revision = "0002_watchlist_state"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "watchlist_state",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("initialized", sa.Boolean(), nullable=False, server_default=sa.false()),
    )


def downgrade():
    op.drop_table("watchlist_state")
