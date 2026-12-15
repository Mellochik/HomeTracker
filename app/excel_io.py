"""Импорт данных из Excel (формат \"Счетчики.xlsx\") и выгрузка в Excel.

Структура исходного файла:
- колонка A: год (числом) или название месяца;
- колонки B/C/D: показания ХВС / ГВС / Электроэнергия;
- колонка L: аренда, ₽/мес;
- колонки M/N/O: тарифы (три числа в строке), колонка P: дата начала действия;
- колонка I (\"Пометки\") НЕ импортируется.
"""
import io
import re
from collections import Counter
from datetime import date, datetime
from pathlib import Path

import openpyxl
from openpyxl.styles import Font
from openpyxl.utils import get_column_letter
from sqlalchemy.orm import Session

from app import models, schemas
from app.services import get_settings

MONTHS_RU = {
    "январь": 1, "февраль": 2, "март": 3, "апрель": 4, "май": 5, "июнь": 6,
    "июль": 7, "август": 8, "сентябрь": 9, "октябрь": 10, "ноябрь": 11,
    "декабрь": 12,
    "янв": 1, "фев": 2, "мар": 3, "апр": 4, "июн": 6, "июл": 7,
    "авг": 8, "сен": 9, "окт": 10, "ноя": 11, "дек": 12,
}
MONTH_NAMES = [
    "Январь", "Февраль", "Март", "Апрель", "Май", "Июнь", "Июль",
    "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь",
]


def _is_number(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _period_from_cell(v) -> str | None:
    """Дата в любом виде -> строка \"YYYY-MM\" или None."""
    if isinstance(v, datetime):
        return f"{v.year:04d}-{v.month:02d}"
    if isinstance(v, date):
        return f"{v.year:04d}-{v.month:02d}"
    if isinstance(v, str):
        m = re.fullmatch(r"\s*(\d{4})-(0[1-9]|1[0-2])\s*", v)
        if m:
            return f"{m.group(1)}-{m.group(2)}"
    return None


def parse_xlsx(data: bytes) -> dict:
    """Разбирает книгу и возвращает {records, tariffs, rent}."""
    wb = openpyxl.load_workbook(io.BytesIO(data), data_only=True)
    ws = wb.worksheets[0]

    records: dict[tuple[int, int], dict] = {}
    dated_tariffs: dict[str, dict] = {}
    undated_tariffs: list[dict] = []
    rents: list[float] = []
    current_year: int | None = None
    first_year: int | None = None

    def cell(row, idx):
        return row[idx].value if len(row) > idx else None

    for row in ws.iter_rows(min_row=1):
        a = cell(row, 0)
        b, c, d = cell(row, 1), cell(row, 2), cell(row, 3)
        rent_cell = cell(row, 11)
        m, n, o = cell(row, 12), cell(row, 13), cell(row, 14)
        p = cell(row, 15)

        # Тариф: три числа в M/N/O, дата начала — в P (если есть)
        if _is_number(m) and _is_number(n) and _is_number(o):
            tariff = {
                "effective_from": _period_from_cell(p),
                "hvs_price": float(m),
                "gvs_price": float(n),
                "elec_price": float(o),
            }
            if tariff["effective_from"]:
                dated_tariffs[tariff["effective_from"]] = tariff
            else:
                undated_tariffs.append(tariff)

        # Аренда (колонка L)
        if _is_number(rent_cell) and rent_cell > 0:
            rents.append(float(rent_cell))

        # Год-разделитель (колонка A)
        if _is_number(a) and float(a).is_integer() and 2000 <= a <= 2100:
            current_year = int(a)
        elif isinstance(a, str) and a.strip().isdigit():
            year = int(a.strip())
            if 2000 <= year <= 2100:
                current_year = year

        # Строка месяца: название в A, показания в B/C/D
        if isinstance(a, str):
            month = MONTHS_RU.get(a.strip().lower())
            if (
                month
                and current_year
                and _is_number(b)
                and _is_number(c)
                and _is_number(d)
            ):
                records[(current_year, month)] = {
                    "year": current_year,
                    "month": month,
                    "hvs": float(b),
                    "gvs": float(c),
                    "elec": float(d),
                }
                if first_year is None:
                    first_year = current_year

    # Тариф без даты считаем действующим с января первого года данных
    if first_year is not None:
        for tariff in undated_tariffs:
            key = f"{first_year}-01"
            if key not in dated_tariffs:
                tariff["effective_from"] = key
                dated_tariffs[key] = tariff

    tariffs = [dated_tariffs[k] for k in sorted(dated_tariffs)]
    rent = Counter(rents).most_common(1)[0][0] if rents else None
    return {"records": list(records.values()), "tariffs": tariffs, "rent": rent}


def import_data(db: Session, data: bytes) -> dict:
    """Полностью заменяет данные в БД содержимым Excel-файла."""
    parsed = parse_xlsx(data)
    if not parsed["records"]:
        raise ValueError("В файле не найдено ни одной строки с показаниями")

    db.query(models.Record).delete()
    db.query(models.Tariff).delete()
    for record in parsed["records"]:
        db.add(models.Record(**record))
    for tariff in parsed["tariffs"]:
        db.add(models.Tariff(**tariff))

    settings = get_settings(db)
    if parsed["rent"] is not None:
        settings.rent = parsed["rent"]
    db.commit()
    return {
        "records": len(parsed["records"]),
        "tariffs": len(parsed["tariffs"]),
        "rent": parsed["rent"],
    }


def build_template_xlsx() -> bytes:
    """Шаблон .xlsx для импорта: заголовки + демонстрационные строки.

    Формат строго соответствует parse_xlsx():
    - A: год-разделитель (числом) или название месяца (на русском);
    - B/C/D: показания ХВС / ГВС / electricity (накопительные);
    - L: аренда, ₽/мес (берётся из любой строки, обычно первой);
    - M/N/O: три тарифа в одной строке; P: «YYYY-MM», с какого месяца действует.
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Счетчики"

    # Заголовки (парсер их пропускает: в A не месяц, в M–O не числа)
    headers = {
        1: "Год / Месяц",
        2: "ХВС, м³",
        3: "ГВС, м³",
        4: "Электричество, кВт·ч",
        12: "Аренда, ₽/мес",
        13: "Тариф ХВС, ₽/м³",
        14: "Тариф ГВС, ₽/м³",
        15: "Тариф Эл., ₽/кВт·ч",
        16: "Тариф действует с",
    }
    for col, text in headers.items():
        cell = ws.cell(row=1, column=col, value=text)
        cell.font = Font(bold=True)

    # Пример данных: 2025 (январь–март) с тарифом и арендой, затем 2026.
    # Раскладка по столбцам: A=1, B=2, C=3, D=4, L=12, M=13, N=14, O=15, P=16.
    example_rows = [
        {1: 2025},  # год-разделитель
        {  # показания + аренда + тариф одним блоком
            1: "январь", 2: 120.0, 3: 60.0, 4: 250.0, 12: 2500.0,
            13: 8.5, 14: 45.0, 15: 6.2, 16: "2025-01",
        },
        {1: "февраль", 2: 135.0, 3: 72.0, 4: 270.0},
        {1: "март", 2: 150.0, 3: 85.0, 4: 290.0},
        {1: 2026},  # год-разделитель
        {1: "январь", 2: 160.0, 3: 90.0, 4: 300.0},
    ]
    for i, row_values in enumerate(example_rows, start=2):
        for col, value in row_values.items():
            ws.cell(row=i, column=col, value=value)

    widths = {1: 18, 2: 10, 3: 10, 4: 14, 12: 14, 13: 15, 14: 15, 15: 15, 16: 16}
    for col, width in widths.items():
        ws.column_dimensions[get_column_letter(col)].width = width
    ws.freeze_panes = "A2"

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def build_xlsx(
    records: list[schemas.RecordOut],
    tariffs: list[models.Tariff],
    rent: float,
) -> bytes:
    """Собирает Excel-книжку с журналом и тарифами (выгрузка из приложения)."""
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Показания"

    headers = [
        "Год", "Месяц", "ХВС м³", "ГВС м³", "Элек кВт·ч",
        "Расход ХВС м³", "Расход ГВС м³", "Расход Элек кВт·ч",
        "Сумма ХВС ₽", "Сумма ГВС ₽", "Сумма Элек ₽", "Аренда ₽", "Итого ₽",
    ]
    ws.append(headers)
    for c in ws[1]:
        c.font = Font(bold=True)
    for r in records:
        ws.append([
            r.year, MONTH_NAMES[r.month - 1], r.hvs, r.gvs, r.elec,
            r.hvs_consumption, r.gvs_consumption, r.elec_consumption,
            r.hvs_cost, r.gvs_cost, r.elec_cost, r.rent, r.total,
        ])
    for i, width in enumerate(
        [7, 11, 9, 9, 11, 13, 13, 15, 12, 12, 12, 10, 12], start=1
    ):
        ws.column_dimensions[get_column_letter(i)].width = width
    ws.freeze_panes = "A2"

    ws2 = wb.create_sheet("Тарифы")
    ws2.append(["Действует с", "ХВС ₽/м³", "ГВС ₽/м³", "Элек ₽/кВт·ч"])
    for c in ws2[1]:
        c.font = Font(bold=True)
    for t in tariffs:
        ws2.append([t.effective_from, t.hvs_price, t.gvs_price, t.elec_price])
    for i, width in enumerate([12, 11, 11, 13], start=1):
        ws2.column_dimensions[get_column_letter(i)].width = width

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


if __name__ == "__main__":
    # CLI-импорт: python -m app.excel_io [путь к xlsx]
    import argparse

    from app.database import SessionLocal, init_db

    parser = argparse.ArgumentParser(description="Импорт Счетчики.xlsx в базу данных")
    parser.add_argument("xlsx", nargs="?", default="Счетчики.xlsx")
    args = parser.parse_args()

    init_db()
    db = SessionLocal()
    try:
        summary = import_data(db, Path(args.xlsx).read_bytes())
        print("Импортировано:", summary)
    finally:
        db.close()
