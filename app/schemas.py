"""Pydantic-схемы (входные и выходные данные API)."""
import re

from pydantic import BaseModel, ConfigDict, Field, field_validator

EFFECTIVE_FROM_RE = re.compile(r"\d{4}-(0[1-9]|1[0-2])")


class RecordIn(BaseModel):
    year: int = Field(ge=2000, le=2100)
    month: int = Field(ge=1, le=12)
    hvs: float = Field(ge=0)
    gvs: float = Field(ge=0)
    elec: float = Field(ge=0)


class TariffIn(BaseModel):
    effective_from: str  # "YYYY-MM"
    hvs_price: float = Field(ge=0)
    gvs_price: float = Field(ge=0)
    elec_price: float = Field(ge=0)

    @field_validator("effective_from")
    @classmethod
    def check_effective_from(cls, v: str) -> str:
        if not EFFECTIVE_FROM_RE.fullmatch(v):
            raise ValueError("Дата начала тарифа должна быть в формате YYYY-MM")
        return v


class TariffOut(TariffIn):
    model_config = ConfigDict(from_attributes=True)

    id: int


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


class SettingsIn(BaseModel):
    rent: float = Field(ge=0)


class SettingsOut(BaseModel):
    rent: float
