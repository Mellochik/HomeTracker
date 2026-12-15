@echo off
setlocal
cd /d "%~dp0"

rem Сборка десктоп-версии HomeTracker: фронтенд -> PyInstaller (onedir).
rem Результат: dist\HomeTracker\HomeTracker.exe

set "PY=.venv\Scripts\python.exe"
if not exist "%PY%" (
    echo [ERROR] .venv не найден. Создайте окружение и установите:
    echo     pip install -r requirements-desktop.txt
    pause
    exit /b 1
)

rem --- Иконка (если ещё не сгенерирована) ---
if not exist app.ico (
    %PY% tools\make_icon.py
    if errorlevel 1 (
        echo [ERROR] Не удалось сгенерировать иконку.
        pause
        exit /b 1
    )
)

rem --- Фронтенд ---
pushd frontend
if not exist node_modules (
    call npm install
    if errorlevel 1 (
        echo [ERROR] npm install failed.
        popd
        pause
        exit /b 1
    )
)
call npm run build
if errorlevel 1 (
    echo [ERROR] Сборка фронтенда не удалась.
    popd
    pause
    exit /b 1
)
popd

rem --- EXE ---
%PY% -m PyInstaller desktop.spec --noconfirm
if errorlevel 1 (
    echo [ERROR] Сборка PyInstaller не удалась.
    pause
    exit /b 1
)

echo.
echo Готово: dist\HomeTracker\HomeTracker.exe
echo Данные приложения: %LOCALAPPDATA%\HomeTracker\data
pause
