"""Логика расчётов: расход, суммы по тарифам, итог (аналог формул из Excel)."""
from sqlalchemy.orm import Session

from app import models, schemas


def get_settings(db: Session) -> models.AppSettings:
    settings = db.get(models.AppSettings, 1)
    if settings is None:
        settings = models.AppSettings(id=1, rent=0.0)
        db.add(settings)
        db.commit()
        db.refresh(settings)
    return settings


def find_tariff(db: Session, year: int, month: int) -> models.Tariff | None:
    """Тариф, действующий для месяца: самый свежий с effective_from <= период."""
    period = f"{year:04d}-{month:02d}"
    return (
        db.query(models.Tariff)
        .filter(models.Tariff.effective_from <= period)
        .order_by(models.Tariff.effective_from.desc())
        .first()
    )


def compute_records(db: Session, year: int | None = None) -> list[schemas.RecordOut]:
    """Полный пересчёт журнала.

    Расход = текущее показание − предыдущее (по хронологии, даже через год).
    Сумма = расход × тариф. Итого = ХВС + ГВС + Элек + аренда.
    У первой записи расхода нет — суммы равны 0 (как в Excel).
    """
    all_records = (
        db.query(models.Record).order_by(models.Record.year, models.Record.month).all()
    )
    rent = get_settings(db).rent

    result: list[schemas.RecordOut] = []
    prev: dict[str, float] = {}

    for r in all_records:
        tariff = find_tariff(db, r.year, r.month)
        readings = {"hvs": r.hvs, "gvs": r.gvs, "elec": r.elec}
        consumption = {
            key: (round(value - prev[key], 3) if key in prev else None)
            for key, value in readings.items()
        }

        def cost(key: str, price: float | None) -> float:
            c = consumption[key]
            if c is None or price is None:
                return 0.0
            return round(c * price, 2)

        hvs_cost = cost("hvs", tariff.hvs_price if tariff else None)
        gvs_cost = cost("gvs", tariff.gvs_price if tariff else None)
        elec_cost = cost("elec", tariff.elec_price if tariff else None)
        total = round(hvs_cost + gvs_cost + elec_cost + rent, 2)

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
                )
            )
        prev = readings

    return result
