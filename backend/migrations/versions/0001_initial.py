"""Create operation history table."""

from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    bind = op.get_bind()
    if "operations" not in inspect(bind).get_table_names():
        op.create_table(
            "operations",
            sa.Column("id", sa.Integer(), primary_key=True),
            sa.Column("operation_type", sa.String(length=30), nullable=False),
            sa.Column("media_type", sa.String(length=20), nullable=False),
            sa.Column("filename", sa.String(length=255), nullable=False),
            sa.Column("success", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        )
        op.create_index("ix_operations_id", "operations", ["id"], unique=False)


def downgrade():
    bind = op.get_bind()
    if "operations" in inspect(bind).get_table_names():
        op.drop_index("ix_operations_id", table_name="operations")
        op.drop_table("operations")
