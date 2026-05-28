"""
AirMotion AI — Animated iOS-style Toggle Switch Widget.

A custom QWidget that renders an animated sliding toggle
with smooth QPropertyAnimation transitions and an optional text label.
"""

from PySide6.QtCore import (
    Qt, QPropertyAnimation, QEasingCurve, Property, Signal, QRectF,
)
from PySide6.QtGui import QPainter, QColor, QPen, QBrush, QFont
from PySide6.QtWidgets import QWidget, QSizePolicy, QHBoxLayout, QLabel

from airmotion.constants import Colors


class ToggleSwitch(QWidget):
    """Animated iOS-style toggle switch with optional text label."""

    toggled = Signal(bool)

    def __init__(self, label: str = "", checked: bool = False, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("toggleSwitch")
        self.setFixedHeight(32)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)

        self._label_text = label
        self._checked = checked
        self._handle_position = 24.0 if checked else 2.0
        self._opacity = 1.0

        # Colors
        self._off_color = QColor(Colors.BG_HOVER)
        self._on_color = QColor(Colors.ACCENT_PRIMARY)
        self._handle_color = QColor("#ffffff")
        self._off_border = QColor(Colors.TEXT_MUTED)
        self._on_border = QColor(Colors.ACCENT_PRIMARY_LIGHT)

        # Track dimensions
        self._track_w = 46
        self._track_h = 22

        # Animation
        self._animation = QPropertyAnimation(self, b"handle_position", self)
        self._animation.setDuration(200)
        self._animation.setEasingCurve(QEasingCurve.Type.InOutCubic)

    # -- Qt Property for animation ----------------------------------------
    def _get_handle_position(self) -> float:
        return self._handle_position

    def _set_handle_position(self, pos: float):
        self._handle_position = pos
        self.update()

    handle_position = Property(float, _get_handle_position, _set_handle_position)

    # -- Public API -------------------------------------------------------
    def isChecked(self) -> bool:
        return self._checked

    def setChecked(self, checked: bool, animated: bool = True):
        if self._checked == checked:
            return
        self._checked = checked

        end = 24.0 if checked else 2.0
        if animated:
            self._animation.stop()
            self._animation.setStartValue(self._handle_position)
            self._animation.setEndValue(end)
            self._animation.start()
        else:
            self._handle_position = end
            self.update()

        self.toggled.emit(checked)

    def setText(self, text: str):
        self._label_text = text
        self.update()

    # -- Sizing -----------------------------------------------------------
    def sizeHint(self):
        from PySide6.QtCore import QSize
        label_w = 0
        if self._label_text:
            fm = self.fontMetrics()
            label_w = fm.horizontalAdvance(self._label_text) + 12
        return QSize(label_w + self._track_w + 8, 32)

    # -- Events -----------------------------------------------------------
    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.setChecked(not self._checked)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        h = self.height()
        cy = h / 2.0

        # Draw label text on the left
        label_offset = 0
        if self._label_text:
            painter.setPen(QColor(Colors.TEXT_SECONDARY))
            font = QFont("Segoe UI", 10)
            painter.setFont(font)
            fm = painter.fontMetrics()
            text_rect = QRectF(0, 0, fm.horizontalAdvance(self._label_text), h)
            painter.drawText(text_rect, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft, self._label_text)
            label_offset = int(text_rect.width()) + 8

        # Draw track on the right
        track_x = self.width() - self._track_w
        track_y = (h - self._track_h) / 2.0
        radius = self._track_h / 2.0

        t = (self._handle_position - 2.0) / 22.0  # 0.0 -> 1.0
        track_color = QColor(
            int(self._off_color.red()   + (self._on_color.red()   - self._off_color.red())   * t),
            int(self._off_color.green() + (self._on_color.green() - self._off_color.green()) * t),
            int(self._off_color.blue()  + (self._on_color.blue()  - self._off_color.blue())  * t),
        )
        border_color = QColor(
            int(self._off_border.red()   + (self._on_border.red()   - self._off_border.red())   * t),
            int(self._off_border.green() + (self._on_border.green() - self._off_border.green()) * t),
            int(self._off_border.blue()  + (self._on_border.blue()  - self._off_border.blue())  * t),
        )

        painter.setPen(QPen(border_color, 1))
        painter.setBrush(QBrush(track_color))
        painter.drawRoundedRect(QRectF(track_x + 0.5, track_y + 0.5, self._track_w - 1, self._track_h - 1), radius, radius)

        # Handle
        handle_size = self._track_h - 4.0
        handle_x = track_x + self._handle_position
        handle_rect = QRectF(handle_x, track_y + 2.0, handle_size, handle_size)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QBrush(self._handle_color))
        painter.drawEllipse(handle_rect)

        painter.end()
