"""Left padding of number and time fields.

Qt 6.12 ignores the stylesheet's left padding in spin boxes, so their text
touches the border. The missing part is measured and added as a text margin:
nothing changes on Qt versions that apply the padding.
"""

from __future__ import annotations

from PySide6.QtWidgets import QAbstractSpinBox, QLineEdit, QStyle, QStyleOptionSpinBox

from ui.theme import get_theme

_BORDER_PX = 1


def apply_field_padding(field: QAbstractSpinBox) -> None:
    field.ensurePolished()
    option = QStyleOptionSpinBox()
    option.initFrom(field)
    option.subControls = QStyle.SubControl.SC_All
    text_left = (
        field.style()
        .subControlRect(
            QStyle.ComplexControl.CC_SpinBox,
            option,
            QStyle.SubControl.SC_SpinBoxEditField,
            field,
        )
        .x()
    )
    missing = get_theme().spacing.md + _BORDER_PX - text_left
    if missing > 0:
        field.findChild(QLineEdit).setTextMargins(missing, 0, 0, 0)
