r"""HomeTracker — десктопный клиент Windows.

Запускает FastAPI-бэкенд в фоновом потоке и открывает нативное окно
(pywebview + WebView2). Не требует браузер, терминал и Python —
только собранный exe.

Источники и сборка (каталог desktop/):
    build_desktop.bat                               — полная сборка (фронтенд + exe)
    python -m PyInstaller desktop.spec              — только PyInstaller
    ..\backend\.venv\Scripts\python.exe desktop.py — запуск из исходников

Переменные окружения (необязательные):
    HOMETRACKER_PORT     — фиксированный порт вместо автоподбора свободного
                           (удобно для тестов);
    HOMETRACKER_DATA_DIR — каталог данных. В собранном exe по умолчанию
                           %LOCALAPPDATA%\HomeTracker\data (см. backend/app/config.py).
"""
import ctypes
import os
import socket
import sys
import threading
import time

import uvicorn
import webview

# Запуск из исходников: пакет app лежит в ../backend (в PyInstaller-сборке
# путь к нему прописан в pathex внутри desktop.spec).
_BACKEND_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "backend")
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)

from app.main import app  # noqa: E402,F401 — бэкенд должен быть виден PyInstaller

ERROR_ALREADY_EXISTS = 183
MB_ICONINFORMATION = 0x40000


def find_free_port() -> int:
    """Свободный порт на 127.0.0.1: биндим порт 0 — выбирает ОС."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def acquire_single_instance() -> None:
    """Защита от запуска двух копий (Windows-мьютекс)."""
    if sys.platform != "win32":
        return
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel32.CreateMutexW.restype = ctypes.c_void_p
    handle = kernel32.CreateMutexW(None, False, r"Local\HomeTrackerDesktop")
    if handle and ctypes.get_last_error() == ERROR_ALREADY_EXISTS:
        kernel32.MessageBoxW(
            None, "HomeTracker уже запущен.", "HomeTracker", MB_ICONINFORMATION
        )
        sys.exit(1)
    # Дескриптор намеренно не закрываем: живёт всё время процесса.


def main() -> None:
    acquire_single_instance()

    port = int(os.environ.get("HOMETRACKER_PORT") or 0) or find_free_port()

    # Явные loop/protocol: без динамического "auto"-резолва uvicorn'а —
    # в сборку попадают ровно нужные модули (см. hiddenimports в desktop.spec).
    config = uvicorn.Config(
        app,
        host="127.0.0.1",
        port=port,
        log_level="warning",
        loop="asyncio",
        http="h11",
        ws="none",
    )
    server = uvicorn.Server(config)
    server_thread = threading.Thread(target=server.run, name="uvicorn", daemon=True)
    server_thread.start()

    # Ждём запуска сервера (до 30 секунд).
    deadline = time.monotonic() + 30
    while not server.started and time.monotonic() < deadline:
        time.sleep(0.1)
    if not server.started:
        sys.exit(1)

    webview.create_window(
        "HomeTracker",
        f"http://127.0.0.1:{port}",
        width=1280,
        height=800,
        min_size=(900, 600),
    )
    webview.start()  # блокирует до закрытия окна
    server.should_exit = True
    server_thread.join(timeout=5)


if __name__ == "__main__":
    main()
