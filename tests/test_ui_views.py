"""Views built with real Qt widgets, without a display (offscreen platform)."""

from __future__ import annotations

import os
from datetime import date

import pytest
from PySide6.QtCore import QDate
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication,
    QDialogButtonBox,
    QLineEdit,
    QMessageBox,
    QTableView,
    QToolButton,
)

from services.appointment_service import AppointmentService
from services.client_service import ClientService
from services.language_service import LanguageService
from services.order_service import OrderService
from services.vehicle_service import VehicleService
from ui.formatting import format_date
from ui.main_window import APP_ICON_PATH
from ui.qt_translation import apply_qt_translation
from ui.theme import apply_application_theme, get_theme
from ui.views.agenda_view import AgendaView
from ui.views.booking_dialog import BookingDialog
from ui.views.workshop_view import CompleteOrderDialog, WorkshopView


@pytest.fixture(scope="module")
def qapp():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    yield QApplication.instance() or QApplication([])


def test_agenda_calendar_follows_the_app_language(qapp, isolated_db):
    lang = LanguageService("es")
    view = AgendaView(lang)
    view.apply_translations()
    assert view._month_cal.locale() == lang.qlocale()
    lang.set_locale("en")
    view.apply_translations()  # what MainWindow does on language_changed
    assert view._month_cal.locale() == lang.qlocale()


def test_agenda_highlights_the_selected_day_after_a_language_change(qapp, isolated_db):
    """The week starts on Monday in Spanish and on Sunday in English."""
    lang = LanguageService("es")
    view = AgendaView(lang)
    grid = view._month_cal.findChild(QTableView, "qt_calendar_calendarview")
    view._month_cal.setSelectedDate(QDate(2026, 12, 30))
    for code in ("en", "es"):
        lang.set_locale(code)
        view.apply_translations()
        assert view._month_cal.selectedDate() == QDate(2026, 12, 30)
        assert grid.currentIndex().data() == 30


def test_booking_drop_down_calendar_follows_the_app_language(qapp, isolated_db):
    lang = LanguageService("es")
    dialog = BookingDialog(
        AppointmentService(),
        ClientService(),
        VehicleService(),
        lang,
        initial_date=QDate.currentDate(),
        initial_time="09:00",
    )
    assert dialog._date_edit.calendarWidget().locale() == lang.qlocale()
    lang.set_locale("en")
    dialog.apply_translations()
    assert dialog._date_edit.calendarWidget().locale() == lang.qlocale()
    assert dialog._date_edit.displayFormat() == "MM/dd/yyyy"


def test_workshop_shows_the_appointment_date_and_time(qapp, isolated_db):
    client_id = ClientService().create_client(name="Ana")
    vehicle_id = VehicleService().create_vehicle(client_id=client_id, plate="AB123CD")
    today = date.today().isoformat()
    appointment_id = AppointmentService().create_appointment(
        client_id, vehicle_id, today, "09:30", reason="Frenos"
    )
    order_id = AppointmentService().convert_to_order(appointment_id)
    expected = f"{format_date(today, 'es')} 09:30"

    view = WorkshopView(LanguageService("es"))
    view._load_detail(order_id)
    assert expected in view._detail_dates.text()
    assert view._detail_problem.toPlainText() == "Frenos"

    OrderService().complete_order(order_id, 0, 100)
    view._load_history_detail(order_id)
    assert expected in view._history_detail.toPlainText()


@pytest.fixture
def themed(qapp):
    """The app stylesheet, removed afterwards so other tests are not affected."""
    apply_application_theme(qapp)
    yield qapp
    qapp.setStyleSheet("")


@pytest.mark.parametrize(
    "language, expected", [("es", ["Aceptar", "Cancelar"]), ("en", ["OK", "Cancel"])]
)
def test_standard_buttons_follow_the_app_language(qapp, language, expected):
    apply_qt_translation("es")  # also proves that switching back to English works
    apply_qt_translation(language)
    try:
        dialog = CompleteOrderDialog(LanguageService(language))
        box = dialog.findChild(QDialogButtonBox)
        texts = [
            box.button(b).text().replace("&", "")
            for b in (QDialogButtonBox.StandardButton.Ok, QDialogButtonBox.StandardButton.Cancel)
        ]
        assert texts == expected
        question = QMessageBox()
        question.setStandardButtons(QMessageBox.StandardButton.Yes)
        yes = question.button(QMessageBox.StandardButton.Yes).text().replace("&", "")
        assert yes == {"es": "Sí", "en": "Yes"}[language]
    finally:
        apply_qt_translation("en")


def test_number_fields_keep_their_left_padding(themed, isolated_db):
    """Qt 6.12 ignores the stylesheet's left padding in spin boxes."""
    dialog = CompleteOrderDialog(LanguageService("es"))
    dialog.show()
    themed.processEvents()
    editor = dialog._parts.findChild(QLineEdit)
    text_left = editor.x() + editor.textMargins().left()
    assert abs(text_left - (get_theme().spacing.md + 1)) <= 1
    dialog.close()


def test_drop_down_calendar_has_light_month_arrows(themed, isolated_db):
    dialog = BookingDialog(
        AppointmentService(),
        ClientService(),
        VehicleService(),
        LanguageService("es"),
        initial_date=QDate.currentDate(),
        initial_time="09:00",
    )
    calendar = dialog._date_edit.calendarWidget()
    calendar.ensurePolished()
    for name in ("qt_calendar_prevmonth", "qt_calendar_nextmonth"):
        button = calendar.findChild(QToolButton, name)
        button.ensurePolished()
        image = button.icon().pixmap(16, 16).toImage()
        lightness = [
            image.pixelColor(x, y).lightness()
            for x in range(image.width())
            for y in range(image.height())
            if image.pixelColor(x, y).alpha() > 200
        ]
        assert lightness and min(lightness) > 150


def test_app_icon_can_be_loaded(qapp):
    sizes = {size.width() for size in QIcon(str(APP_ICON_PATH)).availableSizes()}
    assert {16, 32, 256} <= sizes
