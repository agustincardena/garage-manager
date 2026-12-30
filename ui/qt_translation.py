"""Qt's own texts (OK, Cancel, Yes, No, text field menus) in the app language."""

from __future__ import annotations

import logging

from PySide6.QtCore import QCoreApplication, QLibraryInfo, QTranslator

_state: dict[str, QTranslator | None] = {"translator": None}


def apply_qt_translation(language: str) -> None:
    """Load the translation shipped with Qt. English is what Qt shows without one."""
    app = QCoreApplication.instance()
    if app is None:
        return
    if _state["translator"] is not None:
        app.removeTranslator(_state["translator"])
        _state["translator"] = None
    if language == "en":
        return
    translator = QTranslator()
    folder = QLibraryInfo.path(QLibraryInfo.LibraryPath.TranslationsPath)
    if translator.load(f"qtbase_{language}", folder):
        app.installTranslator(translator)
        _state["translator"] = translator
    else:
        logging.getLogger(__name__).warning("Qt translation for %r not found", language)
