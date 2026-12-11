"""add_tracking_number_sequence

Revision ID: d4e5f6a7b8c9
Revises: c3d4e5f6a7b8
Create Date: 2026-12-10 10:50:00.000000

"""
from typing import Sequence, Union

from alembic import op


revision: str = "d4e5f6a7b8c9"
down_revision: Union[str, Sequence[str], None] = "c3d4e5f6a7b8"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute(
        "CREATE SEQUENCE IF NOT EXISTS tracking_number_seq START WITH 0 MINVALUE 0 INCREMENT BY 1"
    )
    op.execute(
        "ALTER TABLE orders ALTER COLUMN tracking_number "
        "SET DEFAULT ('FX-' || nextval('tracking_number_seq')::text)"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE orders ALTER COLUMN tracking_number DROP DEFAULT")
    op.execute("DROP SEQUENCE IF EXISTS tracking_number_seq")
