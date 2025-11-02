"""Increase precision for entry line amounts

Revision ID: 20240101_0003
Revises: 20240101_0002
Create Date: 2025-11-01 00:20:00
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "20240101_0003"
down_revision: Union[str, None] = "20240101_0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column(
        "entry_lines",
        "debit",
        type_=sa.Numeric(12, 2),
        existing_type=sa.Numeric(10, 2),
        postgresql_using="debit::numeric(12,2)",
    )
    op.alter_column(
        "entry_lines",
        "credit",
        type_=sa.Numeric(12, 2),
        existing_type=sa.Numeric(10, 2),
        postgresql_using="credit::numeric(12,2)",
    )


def downgrade() -> None:
    op.alter_column(
        "entry_lines",
        "credit",
        type_=sa.Numeric(10, 2),
        existing_type=sa.Numeric(12, 2),
        postgresql_using="credit::numeric(10,2)",
    )
    op.alter_column(
        "entry_lines",
        "debit",
        type_=sa.Numeric(10, 2),
        existing_type=sa.Numeric(12, 2),
        postgresql_using="debit::numeric(10,2)",
    )
