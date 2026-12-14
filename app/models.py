"""Модели SQLAlchemy."""
from sqlalchemy import Float, Integer, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Record(Base):
    """Показания счётчиков за месяц."""

    __tablename__ = "records"
    __table_args__ = (UniqueConstraint("year", "month", name="uq_record_period"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    year: Mapped[int] = mapped_column(Integer, index=True)
    month: Mapped[int] = mapped_column(Integer)
    hvs: Mapped[float] = mapped_column(Float)  # ХВС, м³ (накопительные показания)
    gvs: Mapped[float] = mapped_column(Float)  # ГВС, м³
    elec: Mapped[float] = mapped_column(Float)  # Электроэнергия, кВт·ч


class Tariff(Base):
    """Тарифы, действующие с указанного месяца (включительно)."""

    __tablename__ = "tariffs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    effective_from: Mapped[str] = mapped_column(String(7), unique=True)  # "YYYY-MM"
    hvs_price: Mapped[float] = mapped_column(Float)  # ₽/м³
    gvs_price: Mapped[float] = mapped_column(Float)  # ₽/м³
    elec_price: Mapped[float] = mapped_column(Float)  # ₽/кВт·ч


class AppSettings(Base):
    """Настройки приложения (синглтон, id=1)."""

    __tablename__ = "settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    rent: Mapped[float] = mapped_column(Float, default=0.0)  # Аренда, ₽/мес
