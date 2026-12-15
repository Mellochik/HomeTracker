"""Модели SQLAlchemy.

Показания счётчиков и деньги хранятся как Numeric/Decimal: на SQLite нет
нативного Decimal, но SQLAlchemy конвертирует значения при чтении и записи,
а все денежные вычисления в services.py выполняются точным Decimal
(столбцы FLOAT в уже созданной БД читаются корректно, миграция не нужна).
"""
from decimal import Decimal

from sqlalchemy import Integer, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Record(Base):
    """Показания счётчиков за месяц."""

    __tablename__ = "records"
    __table_args__ = (UniqueConstraint("year", "month", name="uq_record_period"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    year: Mapped[int] = mapped_column(Integer, index=True)
    month: Mapped[int] = mapped_column(Integer)
    hvs: Mapped[Decimal] = mapped_column(Numeric(10, 3))  # ХВС, м³ (накопительные показания)
    gvs: Mapped[Decimal] = mapped_column(Numeric(10, 3))  # ГВС, м³
    elec: Mapped[Decimal] = mapped_column(Numeric(10, 3))  # Электроэнергия, кВт·ч


class Tariff(Base):
    """Тарифы, действующие с указанного месяца (включительно)."""

    __tablename__ = "tariffs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    effective_from: Mapped[str] = mapped_column(String(7), unique=True)  # "YYYY-MM"
    hvs_price: Mapped[Decimal] = mapped_column(Numeric(12, 3))  # ₽/м³
    gvs_price: Mapped[Decimal] = mapped_column(Numeric(12, 3))  # ₽/м³
    elec_price: Mapped[Decimal] = mapped_column(Numeric(12, 3))  # ₽/кВт·ч


class AppSettings(Base):
    """Настройки приложения (синглтон, id=1)."""

    __tablename__ = "settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    rent: Mapped[Decimal] = mapped_column(Numeric(12, 2), default=Decimal("0.00"))  # Аренда, ₽/мес
