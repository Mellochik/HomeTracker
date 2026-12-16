"""HomeTracker — API для учёта коммунальных расходов + раздача фронтенда."""
import uuid
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, File, HTTPException, Response, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from app import excel_io, models, schemas, services
from app.config import ATTACHMENTS_DIR, RESOURCE_DIR
from app.database import get_db, init_db

FRONTEND_DIST = RESOURCE_DIR / "frontend" / "dist"
XLSX_MEDIA = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

# Типы изображений, которые можно прикрепить к записи: MIME → расширение
IMAGE_TYPES = {"image/jpeg": ".jpg", "image/png": ".png", "image/webp": ".webp"}
MAX_ATTACHMENT_BYTES = 10 * 1024 * 1024  # 10 МБ


@asynccontextmanager
async def lifespan(app: FastAPI):
    # БД создаётся пустой; данные загружаются импортом через интерфейс
    # (кнопка «Импортировать Excel» на странице «Настройки»).
    init_db()
    yield


app = FastAPI(title="HomeTracker", lifespan=lifespan)

# CORS нужен только для разработки (vite dev server на :5173)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------- Журнал показаний ----------

@app.get("/api/records", response_model=list[schemas.RecordOut])
def list_records(year: int | None = None, db: Session = Depends(get_db)):
    return services.compute_records(db, year)


@app.post("/api/records", response_model=schemas.RecordOut, status_code=201)
def create_record(payload: schemas.RecordIn, db: Session = Depends(get_db)):
    dup = (
        db.query(models.Record)
        .filter_by(year=payload.year, month=payload.month)
        .first()
    )
    if dup:
        raise HTTPException(
            409, f"Запись за {payload.month:02d}.{payload.year} уже существует"
        )
    db.add(models.Record(**payload.model_dump()))
    db.commit()
    record = next(
        (
            r
            for r in services.compute_records(db)
            if r.year == payload.year and r.month == payload.month
        ),
        None,
    )
    if record is None:  # после успешного commit практически невозможно
        raise HTTPException(500, "Запись сохранена, но не найдена при пересчёте")
    return record


@app.put("/api/records/{record_id}", response_model=schemas.RecordOut)
def update_record(
    record_id: int, payload: schemas.RecordIn, db: Session = Depends(get_db)
):
    record = db.get(models.Record, record_id)
    if record is None:
        raise HTTPException(404, "Запись не найдена")
    dup = (
        db.query(models.Record)
        .filter(
            models.Record.year == payload.year,
            models.Record.month == payload.month,
            models.Record.id != record_id,
        )
        .first()
    )
    if dup:
        raise HTTPException(409, "Такой месяц уже есть в журнале")
    record.year = payload.year
    record.month = payload.month
    record.hvs = payload.hvs
    record.gvs = payload.gvs
    record.elec = payload.elec
    db.commit()
    db.refresh(record)  # страховка: значения из БД (Numeric) вместо входных
    updated = next(
        (r for r in services.compute_records(db) if r.id == record_id), None
    )
    if updated is None:  # после успешного commit практически невозможно
        raise HTTPException(500, "Запись сохранена, но не найдена при пересчёте")
    return updated


@app.delete("/api/records/{record_id}", status_code=204)
def delete_record(record_id: int, db: Session = Depends(get_db)):
    record = db.get(models.Record, record_id)
    if record is None:
        raise HTTPException(404, "Запись не найдена")
    # Стираем вложения: сначала собираем пути файлов, потом удаляем
    # строки БД и саму запись, затем файлы с диска
    paths = [
        ATTACHMENTS_DIR / a.stored_name
        for a in db.query(models.Attachment).filter_by(record_id=record_id).all()
    ]
    db.query(models.Attachment).filter_by(record_id=record_id).delete()
    db.delete(record)
    db.commit()
    for p in paths:
        p.unlink(missing_ok=True)


# ---------- Фото показаний (вложения к записям) ----------

@app.get(
    "/api/records/{record_id}/attachments",
    response_model=list[schemas.AttachmentOut],
)
def list_attachments(record_id: int, db: Session = Depends(get_db)):
    if db.get(models.Record, record_id) is None:
        raise HTTPException(404, "Запись не найдена")
    return (
        db.query(models.Attachment)
        .filter_by(record_id=record_id)
        .order_by(models.Attachment.id)
        .all()
    )


@app.post(
    "/api/records/{record_id}/attachments",
    response_model=schemas.AttachmentOut,
    status_code=201,
)
async def upload_attachment(
    record_id: int, file: UploadFile = File(...), db: Session = Depends(get_db)
):
    if db.get(models.Record, record_id) is None:
        raise HTTPException(404, "Запись не найдена")
    ext = IMAGE_TYPES.get(file.content_type or "")
    if ext is None:
        raise HTTPException(400, "Можно прикреплять только фото: JPEG, PNG или WebP")
    data = await file.read()
    if not data:
        raise HTTPException(400, "Файл пустой")
    if len(data) > MAX_ATTACHMENT_BYTES:
        raise HTTPException(400, "Фото больше 10 МБ")
    # На диск — под UUID-именем (безопасно для путей, без коллизий);
    # исходное имя хранится в БД для отображения
    stored_name = f"{uuid.uuid4().hex}{ext}"
    (ATTACHMENTS_DIR / stored_name).write_bytes(data)
    attachment = models.Attachment(
        record_id=record_id,
        stored_name=stored_name,
        filename=(file.filename or "photo")[:255],
        content_type=file.content_type or "",
        size=len(data),
    )
    db.add(attachment)
    db.commit()
    db.refresh(attachment)
    return attachment


@app.get("/api/attachments/{attachment_id}")
def download_attachment(attachment_id: int, db: Session = Depends(get_db)):
    """Отдаёт файл фото (для превью в интерфейсе)."""
    attachment = db.get(models.Attachment, attachment_id)
    if attachment is None:
        raise HTTPException(404, "Фото не найдено")
    path = ATTACHMENTS_DIR / attachment.stored_name
    if not path.exists():
        raise HTTPException(404, "Файл фото отсутствует на диске")
    return FileResponse(path, media_type=attachment.content_type)


@app.delete("/api/attachments/{attachment_id}", status_code=204)
def delete_attachment(attachment_id: int, db: Session = Depends(get_db)):
    attachment = db.get(models.Attachment, attachment_id)
    if attachment is None:
        raise HTTPException(404, "Фото не найдено")
    db.delete(attachment)
    db.commit()
    (ATTACHMENTS_DIR / attachment.stored_name).unlink(missing_ok=True)


# ---------- Тарифы ----------

@app.get("/api/tariffs", response_model=list[schemas.TariffOut])
def list_tariffs(db: Session = Depends(get_db)):
    return db.query(models.Tariff).order_by(models.Tariff.effective_from).all()


@app.post("/api/tariffs", response_model=schemas.TariffOut, status_code=201)
def create_tariff(payload: schemas.TariffIn, db: Session = Depends(get_db)):
    dup = (
        db.query(models.Tariff)
        .filter_by(effective_from=payload.effective_from)
        .first()
    )
    if dup:
        raise HTTPException(
            409, f"Тариф, действующий с {payload.effective_from}, уже есть"
        )
    tariff = models.Tariff(**payload.model_dump())
    db.add(tariff)
    db.commit()
    db.refresh(tariff)
    return tariff


@app.put("/api/tariffs/{tariff_id}", response_model=schemas.TariffOut)
def update_tariff(
    tariff_id: int, payload: schemas.TariffIn, db: Session = Depends(get_db)
):
    tariff = db.get(models.Tariff, tariff_id)
    if tariff is None:
        raise HTTPException(404, "Тариф не найден")
    dup = (
        db.query(models.Tariff)
        .filter(
            models.Tariff.effective_from == payload.effective_from,
            models.Tariff.id != tariff_id,
        )
        .first()
    )
    if dup:
        raise HTTPException(409, "Тариф с такой датой уже существует")
    tariff.effective_from = payload.effective_from
    tariff.hvs_price = payload.hvs_price
    tariff.gvs_price = payload.gvs_price
    tariff.elec_price = payload.elec_price
    db.commit()
    db.refresh(tariff)
    return tariff


@app.delete("/api/tariffs/{tariff_id}", status_code=204)
def delete_tariff(tariff_id: int, db: Session = Depends(get_db)):
    tariff = db.get(models.Tariff, tariff_id)
    if tariff is None:
        raise HTTPException(404, "Тариф не найден")
    db.delete(tariff)
    db.commit()


# ---------- Настройки ----------

@app.get("/api/settings", response_model=schemas.SettingsOut)
def read_settings(db: Session = Depends(get_db)):
    return schemas.SettingsOut(rent=services.get_settings(db).rent)


@app.put("/api/settings", response_model=schemas.SettingsOut)
def update_settings(payload: schemas.SettingsIn, db: Session = Depends(get_db)):
    settings = services.get_settings(db)
    settings.rent = payload.rent
    db.commit()
    return schemas.SettingsOut(rent=settings.rent)


# ---------- Excel: импорт и экспорт ----------

@app.get("/api/import-template")
def import_template():
    """Шаблон .xlsx для импорта: заголовки + демонстрационные строки."""
    return Response(
        content=excel_io.build_template_xlsx(),
        media_type=XLSX_MEDIA,
        headers={"Content-Disposition": 'attachment; filename="hometracker-template.xlsx"'},
    )


@app.post("/api/import")
async def import_excel(file: UploadFile = File(...), db: Session = Depends(get_db)):
    filename = file.filename or ""
    if not filename.lower().endswith(".xlsx"):
        raise HTTPException(400, "Нужен файл формата .xlsx")
    data = await file.read()
    try:
        summary = excel_io.import_data(db, data)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    except Exception as exc:  # noqa: BLE001
        db.rollback()
        raise HTTPException(422, f"Не удалось разобрать файл: {exc}") from exc
    return summary


@app.get("/api/export")
def export_excel(db: Session = Depends(get_db)):
    records = services.compute_records(db)
    tariffs = db.query(models.Tariff).order_by(models.Tariff.effective_from).all()
    rent = services.get_settings(db).rent
    data = excel_io.build_xlsx(records, tariffs, rent)
    return Response(
        content=data,
        media_type=XLSX_MEDIA,
        headers={"Content-Disposition": 'attachment; filename="hometracker.xlsx"'},
    )


# ---------- Фронтенд (статика) ----------

if (FRONTEND_DIST / "index.html").exists():
    app.mount("/", StaticFiles(directory=FRONTEND_DIST, html=True), name="spa")
else:

    @app.get("/")
    def root():  # pragma: no cover
        return PlainTextResponse(
            "Фронтенд ещё не собран. Выполните: "
            "cd frontend && npm install && npm run build"
        )
