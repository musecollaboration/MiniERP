from __future__ import annotations

import enum
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Enum, Index, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from accounting.core.database import Base


class AccountType(str, enum.Enum):
    ASSET = "asset"
    LIABILITY = "liability"
    EQUITY = "equity"
    REVENUE = "revenue"
    EXPENSE = "expense"


class Account(Base):
    __tablename__ = "accounts"
    __table_args__ = (Index("ix_accounts_code", "code", unique=True),)

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    code: Mapped[str] = mapped_column(String(32), nullable=False, unique=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    type: Mapped[AccountType] = mapped_column(
        Enum(AccountType, name="account_type", create_type=False),
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    entry_lines: Mapped[list["EntryLine"]] = relationship(back_populates="account", cascade="all,delete-orphan")

    def __repr__(self) -> str:  # pragma: no cover - simple repr
        return f"Account(id={self.id!r}, code={self.code!r}, type={self.type!r})"


if TYPE_CHECKING:  # pragma: no cover
    from accounting.models.entry import EntryLine
