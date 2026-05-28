"""
AirMotion AI — Stylized FPS Counter Widget.

Displays current FPS as a large number with a label.
Color changes based on performance thresholds.
"""

from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QPainter, QColor, QFont
from PySide6.QtWidgets import QWidget, QHBoxLayout, QLabel, QSizePolicy

from airmotion.constants import Colors


class FPSCounter(QWidget):
    """Compact FPS display widget with performance-based color coding."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("fpsCounter")
        self.setFixedHeight(36)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)

        self._fps = 0.0

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 4, 10, 4)
        layout.setSpacing(4)

        self._value_label = QLabel("0")
        self._value_label.setObjectName("fpsValue")
        self._value_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        font = self._value_label.font()
        font.setPixelSize(18)
        font.setWeight(QFont.Weight.Bold)
        self._value_label.setFont(font)

        self._unit_label = QLabel("FPS")
        self._unit_label.setObjectName("fpsUnit")
        self._unit_label.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignBottom)
        unit_font = self._unit_label.font()
        unit_font.setPixelSize(9)
        unit_font.setWeight(QFont.Weight.Medium)
        self._unit_label.setFont(unit_font)
        self._unit_label.setStyleSheet(f"color: {Colors.TEXT_MUTED};")

        layout.addWidget(self._value_label)
        layout.addWidget(self._unit_label)

        self._update_color()

    # ── Public API ─────────────────────────────────────
    def updateFPS(self, value: float):
        """Update the displayed FPS value."""
        self._fps = value
        self._value_label.setText(str(int(round(value))))
        self._update_color()

    def fps(self) -> float:
        return self._fps

    # ── Internal ───────────────────────────────────────
    def _update_color(self):
        if self._fps > 30:
            color = Colors.SUCCESS
        elif self._fps >= 20:
            color = Colors.WARNING
        else:
            color = Colors.ERROR
        self._value_label.setStyleSheet(f"color: {color}; background: transparent;")

    def paintEvent(self, event):
        """Draw rounded background."""
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(Colors.BG_CARD))
        painter.drawRoundedRect(self.rect(), 8, 8)
        painter.end()
        super().paintEvent(event)

    def sizeHint(self):
        return QSize(80, 36)
