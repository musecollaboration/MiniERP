from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Date, DateTime, ForeignKey, Index, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from accounting.core.database import Base


class Entry(Base):
    __tablename__ = "entries"
    __table_args__ = (
        Index("ix_entries_date", "date"),
        Index("ix_entries_document_id", "document_id"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    date: Mapped[date] = mapped_column(Date, nullable=False)
    description: Mapped[str] = mapped_column(String(512), nullable=False)
    document_id: Mapped[int | None] = mapped_column(ForeignKey("documents.id"), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)

    lines: Mapped[list["EntryLine"]] = relationship(
        back_populates="entry",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    document: Mapped["Document | None"] = relationship(back_populates="entries", lazy="selectin")


class EntryLine(Base):
    __tablename__ = "entry_lines"
    __table_args__ = (
        Index("ix_entry_lines_account_id", "account_id"),
        CheckConstraint("debit >= 0", name="ck_entry_lines_debit_positive"),
        CheckConstraint("credit >= 0", name="ck_entry_lines_credit_positive"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    entry_id: Mapped[int] = mapped_column(ForeignKey("entries.id", ondelete="CASCADE"), nullable=False)
    account_id: Mapped[int] = mapped_column(ForeignKey("accounts.id", ondelete="RESTRICT"), nullable=False)
    debit: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)
    credit: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False, default=0)

    entry: Mapped[Entry] = relationship(back_populates="lines", lazy="selectin")
    account: Mapped["Account"] = relationship(back_populates="entry_lines", lazy="selectin")


if TYPE_CHECKING:  # pragma: no cover
    from accounting.models.account import Account
    from accounting.models.document import Document
