@echo off
setlocal
cd /d "%~dp0"

rem Сборка десктоп-версии HomeTracker: фронтенд -> PyInstaller (onedir).
rem Результат: desktop\dist\HomeTracker\HomeTracker.exe

set "PY=%~dp0..\backend\.venv\Scripts\python.exe"
if not exist "%PY%" (
    echo [ERROR] backend\.venv не найден. Создайте его и установите зависимости:
    echo     cd ..\backend ^&^& uv sync
    echo     .venv\Scripts\python.exe -m pip install -r ..\desktop\requirements-desktop.txt
    pause
    exit /b 1
)

rem --- Фронтенд ---
pushd ..\frontend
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
echo Готово: desktop\dist\HomeTracker\HomeTracker.exe
echo Данные приложения: %LOCALAPPDATA%\HomeTracker\data
pause