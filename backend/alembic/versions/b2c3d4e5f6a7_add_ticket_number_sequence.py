"""add_ticket_number_sequence

Revision ID: b2c3d4e5f6a7
Revises: a1b2c3d4e5f6
Create Date: 2026-12-09 17:00:00.000000

"""
from typing import Sequence, Union

from alembic import op


revision: str = "b2c3d4e5f6a7"
down_revision: Union[str, Sequence[str], None] = "a1b2c3d4e5f6"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("DELETE FROM support_tickets")
    op.execute(
        "CREATE SEQUENCE IF NOT EXISTS ticket_number_seq START WITH 0 MINVALUE 0 INCREMENT BY 1"
    )
    op.execute(
        "ALTER TABLE support_tickets ALTER COLUMN ticket_number "
        "SET DEFAULT ('TK-' || nextval('ticket_number_seq')::text)"
    )


def downgrade() -> None:
    op.execute("ALTER TABLE support_tickets ALTER COLUMN ticket_number DROP DEFAULT")
    op.execute("DROP SEQUENCE IF EXISTS ticket_number_seq")
