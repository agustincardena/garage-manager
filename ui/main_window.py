import logging
import sys
from pathlib import Path

from PySide6.QtCore import QLocale, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from database import connection
from database.backup import BackupError, create_daily_backup
from database.migrations import DatabaseTooNewError
from services.language_service import LanguageService
from services.settings_service import (
    MAX_SLOT_CAPACITY,
    MIN_SLOT_CAPACITY,
    SettingsService,
    resolve_language,
)
from ui import __version__, error_handling
from ui.qt_translation import apply_qt_translation
from ui.theme import apply_application_theme
from ui.views.agenda_view import AgendaView
from ui.views.reports_view import ReportsView
from ui.views.workshop_view import WorkshopView
from ui.widgets import NoWheelSpinBox, apply_field_padding

APP_ICON_PATH = Path(__file__).resolve().parent / "theme" / "icons" / "app.ico"


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        # U1: start in the language the user picked last time; the first time,
        # in the system language (Spanish if it is not supported).
        self._settings = SettingsService()
        self._lang = LanguageService(
            resolve_language(self._settings.get_language(), QLocale.system().name()),
            self,
        )

        apply_qt_translation(self._lang.locale_code())

        self.setWindowTitle(self._lang.tr("app.window_title"))
        self.resize(1150, 720)

        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(210)
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(12, 20, 12, 16)
        side_layout.setSpacing(6)

        self._brand = QLabel()
        self._brand.setObjectName("sidebarBrand")
        side_layout.addWidget(self._brand)
        side_layout.addSpacing(20)

        self._stack = QStackedWidget()
        self._workshop = WorkshopView(self._lang)
        self._agenda = AgendaView(self._lang)
        self._reports = ReportsView(self._lang)
        self._stack.addWidget(self._workshop)
        self._stack.addWidget(self._agenda)
        self._stack.addWidget(self._reports)

        self._nav_buttons: list[QPushButton] = []
        nav_group = QButtonGroup(self)
        nav_group.setExclusive(True)
        self._nav_keys = ("nav.workshop", "nav.agenda", "nav.reports")
        for index, _key in enumerate(self._nav_keys):
            btn = QPushButton()
            btn.setObjectName("navButton")
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda checked, i=index: self._show_section(i))
            nav_group.addButton(btn)
            side_layout.addWidget(btn)
            self._nav_buttons.append(btn)

        # V12: navigation on top; rarely used settings at the bottom, below a line.
        side_layout.addStretch(1)
        separator = QFrame()
        separator.setObjectName("sidebarSeparator")
        separator.setFrameShape(QFrame.Shape.NoFrame)
        side_layout.addWidget(separator)
        side_layout.addSpacing(8)

        lang_row = QHBoxLayout()
        self._lbl_language = QLabel()
        self._lbl_language.setObjectName("sidebarSettingLabel")
        self._cb_language = QComboBox()
        self._cb_language.addItem("English", "en")
        self._cb_language.addItem("Español", "es")
        self._cb_language.setCursor(Qt.CursorShape.PointingHandCursor)
        self._cb_language.currentIndexChanged.connect(self._on_language_index_changed)
        lang_row.addWidget(self._lbl_language)
        lang_row.addWidget(self._cb_language, stretch=1)
        side_layout.addLayout(lang_row)

        # Appointments allowed at the same date and time (lifts / mechanics).
        capacity_row = QHBoxLayout()
        self._lbl_slot_capacity = QLabel()
        self._lbl_slot_capacity.setObjectName("sidebarSettingLabel")
        self._lbl_slot_capacity.setWordWrap(True)
        self._sb_slot_capacity = NoWheelSpinBox()
        self._sb_slot_capacity.setRange(MIN_SLOT_CAPACITY, MAX_SLOT_CAPACITY)
        self._sb_slot_capacity.setValue(self._settings.get_slot_capacity())
        self._sb_slot_capacity.valueChanged.connect(self._on_slot_capacity_changed)
        capacity_row.addWidget(self._lbl_slot_capacity, stretch=1)
        capacity_row.addWidget(self._sb_slot_capacity)
        apply_field_padding(self._sb_slot_capacity)
        side_layout.addLayout(capacity_row)

        root.addWidget(sidebar)
        root.addWidget(self._stack, stretch=1)

        self._cb_language.blockSignals(True)
        for i in range(self._cb_language.count()):
            if self._cb_language.itemData(i) == self._lang.locale_code():
                self._cb_language.setCurrentIndex(i)
                break
        self._cb_language.blockSignals(False)

        self._lang.language_changed.connect(self._on_language_changed)
        self._apply_translations()
        self._show_section(0)

    def language_service(self) -> LanguageService:
        return self._lang

    def _on_slot_capacity_changed(self, value: int) -> None:
        try:
            self._settings.set_slot_capacity(value)
        except ValueError as e:
            QMessageBox.warning(self, self._lang.tr("common.error"), self._lang.tr(str(e)))
            self._sb_slot_capacity.blockSignals(True)
            self._sb_slot_capacity.setValue(self._settings.get_slot_capacity())
            self._sb_slot_capacity.blockSignals(False)

    def _on_language_index_changed(self, index: int) -> None:
        code = self._cb_language.itemData(index)
        if code:
            self._lang.set_locale(code)
            try:
                self._settings.set_language(code)  # remembered for the next start
            except ValueError:
                logging.getLogger(__name__).warning("Unsupported language %r", code)

    def _on_language_changed(self, code: str) -> None:
        apply_qt_translation(code)
        self._sync_language_combo(code)
        self._apply_translations()

    def _sync_language_combo(self, code: str) -> None:
        self._cb_language.blockSignals(True)
        for i in range(self._cb_language.count()):
            if self._cb_language.itemData(i) == code:
                self._cb_language.setCurrentIndex(i)
                break
        self._cb_language.blockSignals(False)

    def _apply_translations(self) -> None:
        self.setWindowTitle(self._lang.tr("app.window_title"))
        self._brand.setText(self._lang.tr("app.brand"))
        self._lbl_language.setText(self._lang.tr("settings.language_label"))
        self._lbl_slot_capacity.setText(self._lang.tr("settings.slot_capacity_label"))
        self._sb_slot_capacity.setToolTip(self._lang.tr("settings.slot_capacity_tooltip"))
        for btn, key in zip(self._nav_buttons, self._nav_keys):
            btn.setText(self._lang.tr(key))
        self._workshop.apply_translations()
        self._agenda.apply_translations()
        self._reports.apply_translations()

    def _show_section(self, index: int) -> None:
        self._stack.setCurrentIndex(index)
        if 0 <= index < len(self._nav_buttons):
            self._nav_buttons[index].setChecked(True)


def _run_startup_backup() -> BackupError | None:
    """Back up the database once per day. A failure must not block the app."""
    try:
        create_daily_backup(connection.db_path)
    except BackupError as exc:
        logging.getLogger(__name__).exception("Startup backup failed")
        return exc
    return None


def main() -> None:
    app = QApplication(sys.argv)
    app.setWindowIcon(QIcon(str(APP_ICON_PATH)))

    log_path = error_handling.setup_logging(connection.get_user_data_dir())
    error_handling.install_excepthook()
    logging.getLogger(__name__).info(
        "Garage Manager %s starting (database: %s, log: %s)",
        __version__,
        connection.db_path,
        log_path,
    )
    # Before the first database connection, so the copy reflects the data
    # as it was before any migration runs.
    backup_error = _run_startup_backup()

    # Create or migrate the database once, right after the backup.
    try:
        connection.init_database()
    except DatabaseTooNewError:
        logging.getLogger(__name__).critical("Database is too new", exc_info=True)
        lang = LanguageService(resolve_language(None, QLocale.system().name()))
        apply_qt_translation(lang.locale_code())
        QMessageBox.critical(
            None,
            lang.tr("errors.database.too_new_title"),
            lang.tr("errors.database.too_new_body", path=str(connection.db_path)),
        )
        sys.exit(1)

    apply_application_theme(app)

    win = MainWindow()
    lang = win.language_service()
    error_handling.set_translator(lang.tr)
    win.show()

    if backup_error is not None:
        QMessageBox.warning(
            win,
            lang.tr("backup.failed_title"),
            lang.tr("backup.failed_body", error=str(backup_error), log_path=str(log_path)),
        )

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
