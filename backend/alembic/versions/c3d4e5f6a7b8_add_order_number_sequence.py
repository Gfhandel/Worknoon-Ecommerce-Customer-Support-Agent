"""add_order_number_sequence

Revision ID: c3d4e5f6a7b8
Revises: b2c3d4e5f6a7
Create Date: 2026-12-09 20:25:00.000000

"""
from typing import Sequence, Union

from alembic import op


revision: str = "c3d4e5f6a7b8"
down_revision: Union[str, Sequence[str], None] = "b2c3d4e5f6a7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        "CREATE SEQUENCE IF NOT EXISTS order_number_seq START WITH 0 MINVALUE 0 INCREMENT BY 1"
    )
    op.execute(
        "ALTER TABLE orders ALTER COLUMN order_number "
        "SET DEFAULT ('ORD-' || nextval('order_number_seq')::text)"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE orders ALTER COLUMN order_number DROP DEFAULT")
    op.execute("DROP SEQUENCE IF EXISTS order_number_seq")
