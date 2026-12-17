# -*- mode: python ; coding: utf-8 -*-
r"""PyInstaller spec десктоп-приложения HomeTracker (Windows, onedir).

Сборка:  cd desktop && python -m PyInstaller desktop.spec --noconfirm
         или build_desktop.bat (сначала собирает фронтенд)
Результат: desktop\dist\HomeTracker\HomeTracker.exe (+ папка _internal с ресурсами)
Данные:   %LOCALAPPDATA%\HomeTracker\data (см. backend/app/config.py)
"""

import os

import webview  # нужен, чтобы прописать hookspath на собственные хуки pywebview

HERE = SPECPATH  # каталог desktop/

# Фронтенд: готовый SPA; бэкенд раздаёт его из _MEIPASS/frontend/dist.
datas_frontend = [(os.path.join(HERE, "..", "frontend", "dist"), "frontend/dist")]

# Бэкенд (пакет app/) лежит в ../backend —pathex, чтобы PyInstaller
# нашёл импорты desktop.py при статическом анализе.
pathex = [os.path.join(HERE, "..", "backend")]

# У pywebview есть собственные хуки (JS-мост, DLL WebView2) —
# прописываем каталог явно, чтобы они гарантированно применились.
hookspath = [os.path.join(os.path.dirname(webview.__file__), "__pyinstaller")]

# uvicorn резолвит форматтеры логов и модули протоколов через importlib.
# В desktop.py заданы явные loop="asyncio" / http="h11" / ws="none",
# поэтому нужны ровно эти модули.
hiddenimports = [
    "uvicorn.logging",
    "uvicorn.loops.asyncio",
    "uvicorn.protocols.http.h11_impl",
    # SQLAlchemy: диалекты и драйверы могут подгружаться динамически
    # (importlib), статический анализ их не видит — страхуем бандл
    "sqlalchemy",
    "sqlalchemy.dialects.sqlite",
    "sqlalchemy.dialects.sqlite.pysqlite",
]

icon_path = os.path.join(HERE, "app.ico")
icon = icon_path if os.path.exists(icon_path) else None

a = Analysis(
    [os.path.join(HERE, "desktop.py")],
    pathex=pathex,
    binaries=[],
    datas=datas_frontend,
    hiddenimports=hiddenimports,
    hookspath=hookspath,
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,  # onedir: бинарники уходят в COLLECT
    name="HomeTracker",
    debug=False,
    strip=False,
    upx=False,
    console=False,
    icon=icon,
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name="HomeTracker",
)