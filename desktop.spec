# -*- mode: python ; coding: utf-8 -*-
r"""PyInstaller spec десктоп-приложения HomeTracker (Windows, onedir).

Сборка:  python -m PyInstaller desktop.spec --noconfirm
         или build_desktop.bat (сначала собирает фронтенд)
Результат: dist\HomeTracker\HomeTracker.exe (+ папка _internal с ресурсами)
Данные:   %LOCALAPPDATA%\HomeTracker\data (см. app/config.py)
"""

import os

import webview  # нужен, чтобы прописать hookspath на собственные хуки pywebview

# Фронтенд: готовый SPA; бэкенд раздаёт его из _MEIPASS/frontend/dist.
datas_frontend = [("frontend/dist", "frontend/dist")]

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

icon = "app.ico" if os.path.exists("app.ico") else None

a = Analysis(
    ["desktop.py"],
    pathex=[],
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
