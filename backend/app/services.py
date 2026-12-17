"""Логика расчётов: расход, суммы по тарифам, итог (аналог формул из Excel).

Все денежные вычисления выполняются через Decimal (в БД суммы и тарифы
хранятся как Numeric), результат округляется до копеек ROUND_HALF_UP,
расход — до тысячных м³/кВт·ч. API отдаёт уже округлённые значения.
"""
from bisect import bisect_right
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy.orm import Session

from app import models, schemas

MONEY_STEP = Decimal("0.01")  # копейка
USAGE_STEP = Decimal("0.001")  # тысячная м³ / кВт·ч


def get_settings(db: Session) -> models.AppSettings:
    settings = db.get(models.AppSettings, 1)
    if settings is None:
        settings = models.AppSettings(id=1, rent=Decimal("0.00"))
        db.add(settings)
        db.commit()
        db.refresh(settings)
    return settings


def find_tariff(db: Session, year: int, month: int) -> models.Tariff | None:
    """Тариф, действующий для месяца: самый свежий с effective_from <= период."""
    tariffs = db.query(models.Tariff).order_by(models.Tariff.effective_from).all()
    return _tariff_at(tariffs, f"{year:04d}-{month:02d}")


def _tariff_at(tariffs: list[models.Tariff], month: str) -> models.Tariff | None:
    """Самый свежий тариф с effective_from <= month.

    `tariffs` отсортированы по возрастанию effective_from; строка "YYYY-MM"
    корректно сравнивается лексикографически, поэтому поиск подходящего
    тарифа — бисекция, а не запрос к БД на каждую запись журнала.
    """
    periods = [t.effective_from for t in tariffs]
    idx = bisect_right(periods, month) - 1
    return tariffs[idx] if idx >= 0 else None


def compute_records(db: Session, year: int | None = None) -> list[schemas.RecordOut]:
    """Полный пересчёт журнала.

    Расход = текущее показание − предыдущее (по хронологии, даже через год).
    Сумма = расход × тариф. Итого = ХВС + ГВС + Элек + аренда.
    У первой записи расхода нет — суммы равны 0 (как в Excel).

    Тарифы читаются одним запросом и выбираются бисекцией (без N+1);
    арифметика — Decimal с округлением до копеек (ROUND_HALF_UP).
    """
    all_records = (
        db.query(models.Record).order_by(models.Record.year, models.Record.month).all()
    )
    tariffs = db.query(models.Tariff).order_by(models.Tariff.effective_from).all()
    rent = get_settings(db).rent
    # Фото показаний: один запрос + группировка по record_id (без N+1)
    att_by_record: dict[int, list[models.Attachment]] = {}
    for a in db.query(models.Attachment).order_by(models.Attachment.id).all():
        att_by_record.setdefault(a.record_id, []).append(a)

    result: list[schemas.RecordOut] = []
    prev: dict[str, Decimal] = {}

    for r in all_records:
        tariff = _tariff_at(tariffs, f"{r.year:04d}-{r.month:02d}")
        readings = {"hvs": r.hvs, "gvs": r.gvs, "elec": r.elec}
        consumption = {
            key: (
                (value - prev[key]).quantize(USAGE_STEP, ROUND_HALF_UP)
                if key in prev
                else None
            )
            for key, value in readings.items()
        }

        def cost(key: str, price: Decimal | None) -> Decimal:
            c = consumption[key]
            if c is None or price is None:
                return Decimal("0.00")
            return (c * price).quantize(MONEY_STEP, ROUND_HALF_UP)

        hvs_cost = cost("hvs", tariff.hvs_price if tariff else None)
        gvs_cost = cost("gvs", tariff.gvs_price if tariff else None)
        elec_cost = cost("elec", tariff.elec_price if tariff else None)
        total = (hvs_cost + gvs_cost + elec_cost + rent).quantize(
            MONEY_STEP, ROUND_HALF_UP
        )

        if year is None or r.year == year:
            result.append(
                schemas.RecordOut(
                    id=r.id,
                    year=r.year,
                    month=r.month,
                    period=f"{r.year:04d}-{r.month:02d}",
                    hvs=r.hvs,
                    gvs=r.gvs,
                    elec=r.elec,
                    hvs_consumption=consumption["hvs"],
                    gvs_consumption=consumption["gvs"],
                    elec_consumption=consumption["elec"],
                    hvs_cost=hvs_cost,
                    gvs_cost=gvs_cost,
                    elec_cost=elec_cost,
                    rent=rent,
                    total=total,
                    tariff=(
                        schemas.TariffOut.model_validate(tariff) if tariff else None
                    ),
                    attachments=[
                        schemas.AttachmentOut.model_validate(a)
                        for a in att_by_record.get(r.id, [])
                    ],
                )
            )
        prev = readings

    return result
