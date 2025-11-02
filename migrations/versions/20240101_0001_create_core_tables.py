"""Create core accounting tables

Revision ID: 20240101_0001
Revises: 
Create Date: 2025-11-01 00:00:00
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


# revision identifiers, used by Alembic.
revision: str = "20240101_0001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


account_type_enum = sa.Enum(
    "asset",
    "liability",
    "equity",
    "revenue",
    "expense",
    name="account_type",
    create_type=False,
)
document_status_enum = sa.Enum(
    "pending",
    "processed",
    "failed",
    name="document_status",
    create_type=False,
)


def upgrade() -> None:
    op.execute(
        """
        DO $$
        BEGIN
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'account_type') THEN
                CREATE TYPE account_type AS ENUM ('asset', 'liability', 'equity', 'revenue', 'expense');
            END IF;
            IF NOT EXISTS (SELECT 1 FROM pg_type WHERE typname = 'document_status') THEN
                CREATE TYPE document_status AS ENUM ('pending', 'processed', 'failed');
            END IF;
        END
        $$;
        """
    )

    op.create_table(
        "accounts",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("code", sa.String(length=32), nullable=False, unique=True),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("type", sa.String(), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.text("true")),
    )
    op.execute("ALTER TABLE accounts ALTER COLUMN type TYPE account_type USING type::account_type;")
    op.create_index("ix_accounts_code", "accounts", ["code"], unique=True)

    op.create_table(
        "documents",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("file_path", sa.String(length=512), nullable=False),
        sa.Column("file_type", sa.String(length=128), nullable=False),
        sa.Column("uploaded_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.Column("status", sa.String(), nullable=False),
    )
    op.execute("ALTER TABLE documents ALTER COLUMN status TYPE document_status USING status::document_status;")
    op.execute("ALTER TABLE documents ALTER COLUMN status SET DEFAULT 'pending'::document_status;")
    op.create_index("ix_documents_status", "documents", ["status"])

    op.create_table(
        "entries",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("date", sa.Date(), nullable=False),
        sa.Column("description", sa.String(length=512), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_entries_date", "entries", ["date"])

    op.create_table(
        "entry_lines",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("entry_id", sa.Integer(), sa.ForeignKey("entries.id", ondelete="CASCADE"), nullable=False),
        sa.Column("account_id", sa.Integer(), sa.ForeignKey("accounts.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("debit", sa.Numeric(10, 2), nullable=False, server_default="0"),
        sa.Column("credit", sa.Numeric(10, 2), nullable=False, server_default="0"),
        sa.CheckConstraint("debit >= 0", name="ck_entry_lines_debit_positive"),
        sa.CheckConstraint("credit >= 0", name="ck_entry_lines_credit_positive"),
    )
    op.create_index("ix_entry_lines_account_id", "entry_lines", ["account_id"])


def downgrade() -> None:
    op.drop_index("ix_entry_lines_account_id", table_name="entry_lines")
    op.drop_table("entry_lines")

    op.drop_index("ix_entries_date", table_name="entries")
    op.drop_table("entries")

    op.drop_index("ix_documents_status", table_name="documents")
    op.drop_table("documents")

    op.drop_index("ix_accounts_code", table_name="accounts")
    op.drop_table("accounts")

    op.execute("DROP TYPE IF EXISTS document_status;")
    op.execute("DROP TYPE IF EXISTS account_type;")
