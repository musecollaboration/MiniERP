"""Add document foreign key to entries

Revision ID: 20240101_0002
Revises: 20240101_0001
Create Date: 2025-11-01 00:10:00
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = "20240101_0002"
down_revision: Union[str, None] = "20240101_0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("entries", sa.Column("document_id", sa.Integer(), nullable=True))
    op.create_index("ix_entries_document_id", "entries", ["document_id"])
    op.create_foreign_key(
        "fk_entries_document_id_documents",
        source_table="entries",
        referent_table="documents",
        local_cols=["document_id"],
        remote_cols=["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    op.drop_constraint("fk_entries_document_id_documents", "entries", type_="foreignkey")
    op.drop_index("ix_entries_document_id", table_name="entries")
    op.drop_column("entries", "document_id")
