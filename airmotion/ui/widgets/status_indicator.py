"""
AirMotion AI — Pulsing LED Status Indicator Widget.

Small circular widget with four states:
active (green pulsing), paused (yellow steady),
inactive (red steady), no_hand (gray steady).
"""

import math
from PySide6.QtCore import Qt, QTimer, QSize
from PySide6.QtGui import QPainter, QColor, QRadialGradient, QPen
from PySide6.QtWidgets import QWidget, QSizePolicy

from airmotion.constants import Colors


class StatusIndicator(QWidget):
    """Pulsing LED status indicator with four visual states."""

    # Status → base color mapping
    _STATUS_COLORS = {
        "active":  QColor(Colors.SUCCESS),
        "paused":  QColor(Colors.WARNING),
        "inactive": QColor(Colors.ERROR),
        "no_hand": QColor(Colors.TEXT_MUTED),
    }

    def __init__(self, status: str = "inactive", parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("statusIndicator")
        self.setFixedSize(16, 16)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

        self._status = status
        self._pulse_phase = 0.0

        # Pulse timer (~60 fps for smooth animation)
        self._timer = QTimer(self)
        self._timer.setInterval(33)
        self._timer.timeout.connect(self._tick)

        if status == "active":
            self._timer.start()

    # ── Public API ─────────────────────────────────────
    def setStatus(self, status: str):
        """Set the indicator status: 'active', 'paused', 'inactive', 'no_hand'."""
        if status == self._status:
            return
        self._status = status
        if status == "active" and not self._timer.isActive():
            self._pulse_phase = 0.0
            self._timer.start()
        elif status != "active" and self._timer.isActive():
            self._timer.stop()
        self.update()

    def status(self) -> str:
        return self._status

    # ── Internal ───────────────────────────────────────
    def _tick(self):
        self._pulse_phase += 0.08
        if self._pulse_phase > 2 * math.pi:
            self._pulse_phase -= 2 * math.pi
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        base_color = self._STATUS_COLORS.get(self._status, QColor(Colors.TEXT_MUTED))

        cx, cy = self.width() / 2.0, self.height() / 2.0
        radius = min(cx, cy) - 1.0

        # Glow opacity for active pulse
        glow_alpha = 1.0
        if self._status == "active":
            glow_alpha = 0.5 + 0.5 * math.sin(self._pulse_phase)

        # Outer glow
        glow_color = QColor(base_color)
        glow_color.setAlphaF(0.35 * glow_alpha)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(glow_color)
        painter.drawEllipse(int(cx - radius), int(cy - radius),
                            int(radius * 2), int(radius * 2))

        # Inner bright circle
        inner_radius = radius * 0.6
        gradient = QRadialGradient(cx, cy, inner_radius)
        bright = QColor(base_color)
        bright.setAlphaF(glow_alpha)
        gradient.setColorAt(0, bright.lighter(140))
        gradient.setColorAt(1, bright)

        painter.setBrush(gradient)
        painter.drawEllipse(int(cx - inner_radius), int(cy - inner_radius),
                            int(inner_radius * 2), int(inner_radius * 2))

        painter.end()

    def sizeHint(self):
        return QSize(16, 16)
