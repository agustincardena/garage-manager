# Garage Manager

Desktop application for **automotive workshops**: clients, vehicles, work orders, appointments, expenses, income, and reports. Business logic lives in a **service layer** over **SQLite**; the UI is built with **PySide6** (Qt for Python).

## Features

- Workshop / work orders workflow (pending → completed or cancelled), walk-in orders without an appointment, and corrections of completed orders  
- Agenda and scheduling, with a configurable number of cars per time slot (sidebar); appointments sent to the workshop ("In workshop") or marked "Did not attend" stay as history  
- Client and vehicle editing from the Agenda contact list  
- Reports (charts via **matplotlib**); ledgers list manual entries (editable) and the completed orders behind the totals  
- Client search that ignores accents and case  
- **SQLite** database with versioned migrations (`PRAGMA user_version`), applied once at startup  
- **English / Spanish** UI strings via `locale/` and `LanguageService`; the chosen language is remembered (first start: system language, Spanish by default), and amounts/dates follow it (`$ 1.234,56`, `31/10/2026`)  
- Themed desktop UI (`ui/theme/`)

## Screenshots

All data shown is fictitious.

| Workshop | Agenda |
|---|---|
| ![Workshop: vehicles in progress and job details](docs/screenshots/workshop.png) | ![Agenda: month calendar and the day's appointments](docs/screenshots/agenda.png) |

![Reports: monthly totals, chart and ledgers](docs/screenshots/reports.png)

## Download (Windows)

No Python needed.

1. Get `GarageManager-<version>-windows.zip` from the
   [latest release](https://github.com/agustincardena/garage-manager/releases/latest).
2. Extract the whole folder. The app does not work from inside the zip, and
   `GarageManager.exe` needs the `_internal` folder next to it.
3. Run `GarageManager.exe`.

The executable is not signed, so Windows SmartScreen may warn the first time:
choose **More info → Run anyway** if you downloaded it from the link above.

To update, close the app and replace the folder with the new one. Your data is
stored elsewhere (see [Data, backups and logs](#data-backups-and-logs)) and is
upgraded on the first start.

## Run from source

Requires **Python 3.13** (the version used for tests and builds; 3.12 is the
minimum the pinned dependencies accept). Developed and tested on Windows.

```bash
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python -m ui
```

`python main.py` is a console demo of the service layer. **It adds sample
records to the real database**, so do not run it on a computer with workshop data.

## Tests

```bash
pip install -r requirements-dev.txt
pytest
```

GitHub Actions runs them on Windows for every pull request.

Tests use a temporary database, never your real data. `tests/test_known_bugs.py`
lists known bugs as `xfail(strict=True)`: they are expected to fail until fixed.
When a fix makes one pass, pytest reports it as an error so the marker gets removed.

## Changing the database schema

1. Update `database/schema.sql` (used to create new databases at the latest version).
2. Add a function with the next version number to `MIGRATIONS` in
   `database/migrations.py` (used to upgrade existing databases).
3. Add a test in `tests/test_migrations.py` that upgrades an older database.

Each migration runs once, inside a transaction together with the version bump.
A database written by a newer app version is refused instead of being modified.

## Data, backups and logs

Everything lives in `%LOCALAPPDATA%\GarageManager\`:

| File | Purpose |
|---|---|
| `garage_manager.db` | The SQLite database |
| `backups\garage_manager_YYYY-MM-DD.db` | Automatic copy made on the first start of each day; the 14 most recent are kept |
| `garage_manager.log` | Startup info and any unexpected error with its full traceback (rotates at 1 MB, 5 files) |

To restore a backup: close the app, replace `garage_manager.db` with the chosen
copy (renamed to `garage_manager.db`), and start the app again.

Backups are stored on the same disk as the database: they protect against mistakes
and corrupted files, not against a disk failure. Copy the `backups` folder
elsewhere from time to time.

## Project layout

```
garage-manager/
├── .github/workflows/tests.yml   # pytest on every pull request
├── database/
│   ├── connection.py             # Connections, transactions, one-time setup
│   ├── schema.sql                # Schema for new databases
│   ├── migrations.py             # Numbered upgrades for existing databases
│   ├── backup.py                 # Daily backup
│   └── text.py                   # Accent-insensitive text comparison
├── services/                     # Business rules
│   ├── appointment_service.py
│   ├── client_service.py
│   ├── vehicle_service.py
│   ├── customer_resolution.py    # Client + vehicle of a booking or walk-in order
│   ├── order_service.py
│   ├── order_status.py
│   ├── order_item_service.py     # Not used by the UI yet (planned for quotes)
│   ├── expense_service.py
│   ├── income_service.py
│   ├── report_service.py
│   ├── settings_service.py
│   ├── language_service.py
│   ├── clock.py                  # Current date and time
│   └── money.py                  # Rounding
├── ui/                           # PySide6 application (python -m ui)
│   ├── main_window.py
│   ├── formatting.py             # Dates and amounts per language
│   ├── qt_translation.py         # Qt's own texts (OK, Cancel...)
│   ├── error_handling.py         # Log file and handler for unexpected errors
│   ├── views/                    # Workshop, agenda, reports and dialogs
│   ├── widgets/
│   └── theme/                    # Colors, stylesheet and icons
├── locale/                       # en.json, es.json
├── tests/
├── docs/screenshots/
├── main.py                       # Console demo of the services
├── requirements.txt              # App dependencies
├── requirements-dev.txt          # Tests, linter and build
├── pyproject.toml                # pytest configuration
├── GarageManager.spec            # PyInstaller build
└── CHANGELOG.md
```

## Building the Windows executable

```bash
pip install -r requirements-dev.txt
pyinstaller GarageManager.spec
```

The result is the folder `dist/GarageManager/`. The version number comes from
`__version__` in `ui/__init__.py`. Do not commit `build/` or `dist/`.

## Architecture notes

- **Separation of concerns:** `services/` holds business rules; persistence goes through `database/connection.py`.  
- **UI** consumes services and does not own domain rules.  
- **Scalability:** the same service layer can back other front ends (e.g. web) if added later.
