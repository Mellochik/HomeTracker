"""Pydantic-схемы (входные и выходные данные API)."""
import re
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator

EFFECTIVE_FROM_RE = re.compile(r"\d{4}-(0[1-9]|1[0-2])")


class RecordIn(BaseModel):
    """Показания счётчиков.

    Decimal, а не float: значения уезжают в колонки SQLAlchemy Numeric и
    затем в Decimal-арифметику services.py. При float-полях в БД попадал
    Decimal с одним масштабом, а в ответе/API — float, и вычитание
    `Decimal - float` падало с TypeError (500-я при редактировании).
    Pydantic v2 парсит JSON-числа в Decimal точно, по строке ввода.
    """

    year: int = Field(ge=2000, le=2100)
    month: int = Field(ge=1, le=12)
    hvs: Decimal = Field(ge=0)
    gvs: Decimal = Field(ge=0)
    elec: Decimal = Field(ge=0)


class TariffIn(BaseModel):
    """Тарифы (₽ за единицу). Decimal — по той же причине, что и RecordIn."""

    effective_from: str  # "YYYY-MM"
    hvs_price: Decimal = Field(ge=0)
    gvs_price: Decimal = Field(ge=0)
    elec_price: Decimal = Field(ge=0)

    @field_validator("effective_from")
    @classmethod
    def check_effective_from(cls, v: str) -> str:
        if not EFFECTIVE_FROM_RE.fullmatch(v):
            raise ValueError("Дата начала тарифа должна быть в формате YYYY-MM")
        return v


class TariffOut(TariffIn):
    model_config = ConfigDict(from_attributes=True)

    id: int
    # В JSON цены уезжают числами, а не строками (Decimal pydantic
    # сериализует строкой) — фронтенд ожидает number.
    hvs_price: float
    gvs_price: float
    elec_price: float


class AttachmentOut(BaseModel):
    """Метаданные фото, привязанного к записи (файл отдаётся отдельно)."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    record_id: int
    filename: str  # исходное имя файла
    content_type: str  # image/jpeg | image/png | image/webp
    size: int  # байтов


class RecordOut(BaseModel):
    """Запись журнала с уже посчитанными расходом, суммами и итогом."""

    id: int
    year: int
    month: int
    period: str  # "YYYY-MM"
    hvs: float
    gvs: float
    elec: float
    hvs_consumption: float | None  # None — для первого месяца (нет предыдущего показания)
    gvs_consumption: float | None
    elec_consumption: float | None
    hvs_cost: float
    gvs_cost: float
    elec_cost: float
    rent: float
    total: float
    tariff: TariffOut | None  # None — если на этот месяц нет тарифа
    attachments: list[AttachmentOut]  # прикреплённые фото показаний


class SettingsIn(BaseModel):
    rent: Decimal = Field(ge=0)  # Decimal — как в RecordIn/TariffIn


class SettingsOut(BaseModel):
    rent: float
