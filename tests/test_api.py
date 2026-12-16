r"""Регресс-тесты API HomeTracker (pytest + fastapi TestClient).

Запуск:  .venv\Scripts\python.exe -m pytest tests -q
Зависимости: requirements-dev.txt (pytest, httpx).

Ключевой тест — регресс 500-й ошибки при редактировании показаний:
во входных схемах Decimal (а не float), поэтому Decimal-арифметика
services.py не падает на PUT с дробными значениями.
"""
import os
import struct
import tempfile
import zlib

# Важно: чистый временный каталог данных задаём ДО импорта app —
# app.config читает HOMETRACKER_DATA_DIR один раз при импорте
os.environ["HOMETRACKER_DATA_DIR"] = tempfile.mkdtemp(prefix="hometracker-test-")

import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:  # lifespan: init_db()
        yield c


def _png_bytes() -> bytes:
    """Минимальный валидный PNG 1×1 пиксель (белый)."""

    def chunk(tag: bytes, data: bytes) -> bytes:
        return (
            struct.pack(">I", len(data))
            + tag
            + data
            + struct.pack(">I", zlib.crc32(tag + data))
        )

    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 0, 0, 0, 0)
    idat = zlib.compress(b"\x00\xff\x00\x00")  # фильтр 0 + белый пиксель
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", idat)
        + chunk(b"IEND", b"")
    )


def test_record_edit_regression(client):
    """PUT с дробными показаниями не должен возвращать 500.

    Регресс: раньше RecordIn принял float, значение оседало в ORM как
    float, а compute_records вычитал Decimal − float → TypeError (500).
    """
    created = client.post(
        "/api/records",
        json={"year": 2025, "month": 1, "hvs": 100.5, "gvs": 200.25, "elec": 300.125},
    )
    assert created.status_code == 201
    rid = created.json()["id"]

    updated = client.put(
        f"/api/records/{rid}",
        json={"year": 2025, "month": 1, "hvs": 150.75, "gvs": 250.5, "elec": 350.5},
    )
    assert updated.status_code == 200  # было 500
    body = updated.json()
    assert body["hvs"] == 150.75
    assert body["gvs"] == 250.5
    assert body["elec"] == 350.5
    assert body["hvs_consumption"] is None  # первая запись журнала
    assert body["attachments"] == []

    # Следующий месяц: расход считается от прошлых показаний (точность!)
    second = client.post(
        "/api/records",
        json={"year": 2025, "month": 2, "hvs": 210.125, "gvs": 320.0, "elec": 400.0},
    )
    assert second.status_code == 201
    assert second.json()["hvs_consumption"] == pytest.approx(59.375)

    # GET отдаёт согласованные данные; числа в JSON — именно числа
    listing = client.get("/api/records")
    assert listing.status_code == 200
    rows = listing.json()
    assert len(rows) == 2
    assert isinstance(rows[1]["hvs"], float)


def test_tariff_put_and_json_numbers(client):
    """Цены в JSON — числа (не строки от Decimal-сериализации); PUT — 200."""
    created = client.post(
        "/api/tariffs",
        json={
            "effective_from": "2025-01",
            "hvs_price": 5.5,
            "gvs_price": 10.25,
            "elec_price": 1.75,
        },
    )
    assert created.status_code == 201
    assert isinstance(created.json()["hvs_price"], float)
    tid = created.json()["id"]

    updated = client.put(
        f"/api/tariffs/{tid}",
        json={
            "effective_from": "2025-01",
            "hvs_price": 6.1,
            "gvs_price": 11.3,
            "elec_price": 2.2,
        },
    )
    assert updated.status_code == 200
    assert updated.json()["gvs_price"] == 11.3


def test_attachments_lifecycle(client):
    """Загрузка → список → скачивание → удаление фото; не-картинка — 400."""
    created = client.post(
        "/api/records",
        json={"year": 2026, "month": 1, "hvs": 10.0, "gvs": 10.0, "elec": 100.0},
    )
    assert created.status_code == 201
    rid = created.json()["id"]

    # Не изображение — 400
    bad = client.post(
        f"/api/records/{rid}/attachments",
        files={"file": ("notes.txt", b"hello", "text/plain")},
    )
    assert bad.status_code == 400

    png = _png_bytes()
    uploaded = client.post(
        f"/api/records/{rid}/attachments",
        files={"file": ("photo.png", png, "image/png")},
    )
    assert uploaded.status_code == 201
    att = uploaded.json()
    aid = att["id"]
    assert att["filename"] == "photo.png"
    assert att["content_type"] == "image/png"
    assert att["size"] == len(png)

    # Список вложений записи
    listing = client.get(f"/api/records/{rid}/attachments")
    assert listing.status_code == 200
    assert [a["id"] for a in listing.json()] == [aid]

    # Файл отдаётся байт-в-байт
    file = client.get(f"/api/attachments/{aid}")
    assert file.status_code == 200
    assert file.headers["content-type"] == "image/png"
    assert file.content == png

    # В журнале запись возвращает прикреплённое фото
    rows = client.get("/api/records").json()
    row = next(r for r in rows if r["id"] == rid)
    assert [a["id"] for a in row["attachments"]] == [aid]

    # Удаление фото и записи
    assert client.delete(f"/api/attachments/{aid}").status_code == 204
    assert client.get(f"/api/attachments/{aid}").status_code == 404
    assert client.delete(f"/api/records/{rid}").status_code == 204


def test_attachment_of_missing_record(client):
    """Вложение к несуществующей записи — 404."""
    resp = client.post(
        "/api/records/999999/attachments",
        files={"file": ("p.png", _png_bytes(), "image/png")},
    )
    assert resp.status_code == 404