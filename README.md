# HomeTracker — учёт коммунальных расходов

Замена Excel-таблицы «Счетчики.xlsx»: FastAPI (SQLite + SQLAlchemy) + Vue 3 / Vite / Tailwind / Chart.js в стиле shadcn/ui.

## Возможности

- **Дашборд** — графики: расход воды/электричества и суммы по месяцам, итоговые затраты с учётом аренды.
- **Записи** — журнал показаний (ХВС / ГВС / электричество), расход и суммы считаются автоматически по формулам Excel: расход = текущее показание − предыдущее, сумма = расход × тариф, итого = сумма + аренда. Добавление / редактирование / удаление записей.
- **Тарифы** — справочник тарифов с датой вступления в силу (2025-01, 2026-01, 2026-10); для каждого месяца подбирается актуальный тариф.
- **Настройки** — размер аренды, ₽/мес; импорт данных из Excel (при первом
  запуске база пустая — данные загружаются импортом) и выгрузка в Excel.
- **Шаблон импорта** — на странице «Настройки» можно скачать готовый .xlsx
  с правильной структурой и примерами строк.

## Структура

```
app/            — бэкенд FastAPI
  main.py       — API + раздача собранного фронтенда
  config.py     — пути и каталог данных (env-настройки, Docker/десктоп)
  models.py     — SQLAlchemy-модели (Record, Tariff, AppSettings)
  services.py   — расчёты (расход, суммы, итог)
  excel_io.py   — импорт/экспорт .xlsx (openpyxl)
  schemas.py    — Pydantic-схемы
data/           — hometracker.db (SQLite), создаётся автоматически
frontend/       — Vue-приложение (исходники + dist/ после сборки)
Dockerfile      — образ для локальной сети (multi-stage: Node → Python)
docker-compose.yml — запуск контейнера с persistent-томом для БД
desktop.py      — десктопный клиент Windows (pywebview + WebView2)
desktop.spec    — конфиг PyInstaller (onedir)
build_desktop.bat — полная сборка exe (фронтенд + PyInstaller)
tools/make_icon.py — генератор app.ico
requirements-desktop.txt — зависимости десктоп-версии
```

## Настройки (переменные окружения)

- `HOMETRACKER_DATA_DIR` — каталог с базой данных.
  По умолчанию — `data/` рядом с проектом. В Docker-версии задаётся
  автоматически (`/data`, см. docker-compose.yml), в десктопной —
  `%LOCALAPPDATA%\HomeTracker\data`.
- `HOMETRACKER_PORT` — порт сервера. По умолчанию выбирается свободный
  (в десктопной версии); для uvicorn используйте флаг `--port`.

## Запуск

### Вариант 1 — готовый скрипт

```
run.bat
```

Затем открыть http://127.0.0.1:8000

### Вариант 2 — вручную

1. Установить зависимости бэкенда (один раз):

```
pip install -r requirements.txt
```

2. Собрать фронтенд (один раз, нужен Node.js):

```
cd frontend
npm install
npm run build
cd ..
```

3. Запустить сервер:

```
python -m uvicorn app.main:app --port 8000
```

Открыть http://127.0.0.1:8000

## Docker-версия (доступ из локальной сети)

Для Linux-сервера / NAS / Raspberry Pi. Нужны только Docker и Docker Compose —
Node.js и Python на хосте не требуются (всё собирается внутри образа).

### Сборка и запуск

```bash
git clone <репозиторий> && cd HomeTracker
docker compose up -d --build     # собрать образ и запустить контейнер
docker compose logs -f           # смотреть логи (остановка — Ctrl+C)
```

### Доступ из сети

1. Узнать IP сервера: `hostname -I` (Linux) или `ipconfig` (Windows).
2. Открыть с любого устройства в сети: `http://<IP>:8080`.
3. Если на сервере включён firewall — открыть порт:
   `sudo ufw allow 8080/tcp` (или аналог для firewalld/iptables).
4. На роутере можно закрепить IP сервера (DHCP-резервация), чтобы адрес
   не менялся.

### Данные и бэкап

База лежит в папке `./data` рядом с `docker-compose.yml` (bind mount) и
переживает пересборку образа и `docker compose down`. Бэкап — просто скопировать
файл `./data/hometracker.db` в любое безопасное место.

В CasaOS проект разворачивается в `/DATA/AppData/HomeTracker` и автоматически
появляется во вкладке «Приложения»:

```bash
git clone https://github.com/Mellochik/HomeTracker.git /DATA/AppData/HomeTracker
mkdir -p /DATA/AppData/HomeTracker/data
# положить туда hometracker.db и chown 1000:1000 (uid appuser в контейнере)
cd /DATA/AppData/HomeTracker && docker compose up -d --build
```

### Управление

```bash
docker compose restart hometracker   # перезапуск
docker compose down                  # остановить (данные в ./data сохранятся)
docker compose up -d --build         # обновить после изменений кода
```

## Десктопная версия (Windows)

Нативное окно (pywebview + WebView2) с тем же FastAPI-бэкендом внутри:
не нужны браузер и терминал, запуск одним exe. Защита от двух экземпляров
через системный мьютекс.

### Сборка

Нужны Python 3.13 (или 3.11+), Node.js и Docker не нужен:

```
pip install -r requirements-desktop.txt
build_desktop.bat
```

Скрипт сгенерирует иконку (если её нет), соберёт фронтенд и запустит
PyInstaller. Результат — `dist\HomeTracker\HomeTracker.exe` (папка `_internal`
рядом нужна для работы; переносить приложение можно целиком).

### Запуск и данные

- Двойной клик по `dist\HomeTracker\HomeTracker.exe` — откроется окно
  HomeTracker. Сервер поднимается на свободном порту 127.0.0.1 (наружу не
  смотрит).
- База — `%LOCALAPPDATA%\HomeTracker\data\hometracker.db`. При первом
  запуске пустая: данные импортируются через «Настройки» → «Импортировать
  Excel» (шаблон — кнопка «Скачать шаблон»).
- Экспорт/бэкап — кнопка «Выгрузить Excel» или копирование файла БД.

### Запуск из исходников (без сборки)

```
.venv\Scripts\python.exe desktop.py
```

## Разработка фронтенда (опционально)

```
cd frontend
npm run dev
```

Vite поднимется на http://localhost:5173 и проксирует `/api` на бэкенд (его надо запустить отдельно: `python -m uvicorn app.main:app --port 8000`).

## API

| Метод | Путь | Назначение |
|---|---|---|
| GET | `/api/records?year=` | журнал с расчётами |
| POST / PUT / DELETE | `/api/records[/{id}]` | CRUD записей |
| GET / POST / PUT / DELETE | `/api/tariffs[/{id}]` | CRUD тарифов |
| GET / PUT | `/api/settings` | аренда |
| GET | `/api/import-template` | скачать шаблон .xlsx для импорта |
| POST | `/api/import` | импорт .xlsx (multipart, поле `file`) |
| GET | `/api/export` | выгрузка в .xlsx |

Интерактивная документация: http://127.0.0.1:8000/docs
