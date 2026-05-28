"""
AirMotion AI — Animated Circular Progress Bar Widget.

Custom painted arc with animated value transitions,
configurable colors, line width, and optional center text.
"""

from PySide6.QtCore import (
    Qt, QSize, QRectF, QPropertyAnimation, QEasingCurve, Property,
)
from PySide6.QtGui import (
    QPainter, QColor, QPen, QFont, QConicalGradient,
)
from PySide6.QtWidgets import QWidget, QSizePolicy

from airmotion.constants import Colors


class CircularProgress(QWidget):
    """Animated circular progress bar with center text."""

    def __init__(
        self,
        value: float = 0.0,
        max_value: float = 100.0,
        line_width: int = 6,
        size: int = 80,
        show_text: bool = True,
        suffix: str = "%",
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self.setObjectName("circularProgress")
        self.setFixedSize(size, size)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

        self._value = value
        self._max_value = max_value
        self._display_value = value  # animated display value
        self._line_width = line_width
        self._show_text = show_text
        self._suffix = suffix

        # Colors
        self._track_color = QColor(Colors.BG_HOVER)
        self._progress_start = QColor(Colors.ACCENT_PRIMARY)
        self._progress_end = QColor(Colors.ACCENT_SECONDARY)
        self._text_color = QColor(Colors.TEXT_PRIMARY)
        self._center_text: str | None = None

        # Animation
        self._animation = QPropertyAnimation(self, b"displayValue", self)
        self._animation.setDuration(400)
        self._animation.setEasingCurve(QEasingCurve.Type.OutCubic)

    # ── Qt Property for animation ─────────────────────
    def _get_display_value(self) -> float:
        return self._display_value

    def _set_display_value(self, v: float):
        self._display_value = v
        self.update()

    displayValue = Property(float, _get_display_value, _set_display_value)

    # ── Public API ─────────────────────────────────────
    def setValue(self, value: float, animated: bool = True):
        """Set progress value (0 to max_value)."""
        value = max(0.0, min(self._max_value, value))
        self._value = value
        if animated:
            self._animation.stop()
            self._animation.setStartValue(self._display_value)
            self._animation.setEndValue(value)
            self._animation.start()
        else:
            self._display_value = value
            self.update()

    def value(self) -> float:
        return self._value

    def setMaxValue(self, v: float):
        self._max_value = v
        self.update()

    def setCenterText(self, text: str | None):
        """Override center text. Pass None to show value."""
        self._center_text = text
        self.update()

    def setColors(self, start: str, end: str):
        self._progress_start = QColor(start)
        self._progress_end = QColor(end)
        self.update()

    def setLineWidth(self, w: int):
        self._line_width = w
        self.update()

    # ── Painting ───────────────────────────────────────
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        size = min(self.width(), self.height())
        margin = self._line_width / 2.0 + 2
        rect = QRectF(margin, margin, size - 2 * margin, size - 2 * margin)

        # Track (background circle)
        track_pen = QPen(self._track_color, self._line_width)
        track_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(track_pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawEllipse(rect)

        # Progress arc
        if self._max_value > 0 and self._display_value > 0:
            fraction = min(self._display_value / self._max_value, 1.0)
            span_angle = int(-fraction * 360 * 16)  # negative = clockwise
            start_angle = 90 * 16  # 12 o'clock

            # Gradient pen for progress
            gradient = QConicalGradient(rect.center(), 90)
            gradient.setColorAt(0.0, self._progress_start)
            gradient.setColorAt(1.0, self._progress_end)

            progress_pen = QPen(gradient, self._line_width)
            progress_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(progress_pen)
            painter.drawArc(rect, start_angle, span_angle)

        # Center text
        if self._show_text:
            painter.setPen(self._text_color)
            if self._center_text is not None:
                text = self._center_text
                font = QFont("Segoe UI", max(8, size // 7))
            else:
                if self._suffix == "%":
                    pct = (self._display_value / self._max_value * 100) if self._max_value else 0
                    text = f"{int(pct)}{self._suffix}"
                else:
                    text = f"{self._display_value:.0f}{self._suffix}"
                font = QFont("Segoe UI", max(10, size // 5))
                font.setWeight(QFont.Weight.Bold)

            painter.setFont(font)
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, text)

        painter.end()

    def sizeHint(self):
        s = self.width() or 80
        return QSize(s, s)
