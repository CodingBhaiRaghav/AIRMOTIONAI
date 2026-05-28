"""
AirMotion AI — Gesture Illustration Cards.

Programmatically draws hand gesture diagrams using QPainter,
showing finger positions for each gesture type.
"""

import math
from PySide6.QtCore import Qt, QRectF, QPointF, QSize
from PySide6.QtGui import (
    QPainter, QColor, QPen, QBrush, QLinearGradient, QFont, QPainterPath,
)
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QSizePolicy

from airmotion.constants import Colors


# ─── Finger states for each gesture ─────────────────────────────────
# (thumb, index, middle, ring, pinky) — True = extended, False = curled
GESTURE_FINGER_STATES = {
    "pinch":            (True,  True,  False, False, False),
    "double_pinch":     (True,  True,  False, False, False),
    "middle_pinch":     (True,  False, True,  False, False),
    "index_click":      (False, True,  False, False, False),
    "thumb_click":      (True,  False, False, False, False),
    "index_thumb_click":(True,  True,  False, False, False),
    "scroll_up":        (False, True,  True,  False, False),
    "scroll_down":      (False, True,  True,  False, False),
    "grab":             (False, False, False, False, False),
    "open_palm":        (True,  True,  True,  True,  True ),
    "thumbs_up":        (True,  False, False, False, False),
    "thumbs_down":      (True,  False, False, False, False),
    "victory":          (False, True,  True,  False, False),
    "three_fingers":    (False, True,  True,  True,  False),
    "swipe_left":       (True,  True,  True,  True,  True ),
    "swipe_right":      (True,  True,  True,  True,  True ),
    "drag":             (True,  True,  False, False, False),
}

# Human-readable gesture labels
GESTURE_LABELS = {
    "pinch":             "Pinch",
    "double_pinch":      "Double Pinch",
    "middle_pinch":      "Middle Pinch",
    "index_click":       "Index Click",
    "thumb_click":       "Thumb Click",
    "index_thumb_click": "Index + Thumb",
    "scroll_up":         "Scroll Up",
    "scroll_down":       "Scroll Down",
    "grab":              "Grab / Fist",
    "open_palm":         "Open Palm",
    "thumbs_up":         "Thumbs Up",
    "thumbs_down":       "Thumbs Down",
    "victory":           "Victory / Peace",
    "three_fingers":     "Three Fingers",
    "swipe_left":        "Swipe Left",
    "swipe_right":       "Swipe Right",
    "drag":              "Drag (Pinch+Hold)",
}

# Action descriptions for each gesture
GESTURE_ACTIONS = {
    "pinch":             "Left Click",
    "double_pinch":      "Right Click",
    "middle_pinch":      "Right Click",
    "index_click":       "Left Click",
    "thumb_click":       "Right Click",
    "index_thumb_click": "Double Click",
    "scroll_up":         "Scroll Up",
    "scroll_down":       "Scroll Down",
    "grab":              "Toggle Tracking",
    "open_palm":         "Resume (hold 1s)",
    "thumbs_up":         "Volume Up",
    "thumbs_down":       "Volume Down",
    "victory":           "Screenshot",
    "three_fingers":     "Custom Action",
    "swipe_left":        "Previous Track",
    "swipe_right":       "Next Track",
    "drag":              "Drag & Drop",
}


def draw_hand(painter: QPainter, rect: QRectF, finger_states: tuple,
              accent_color: QColor = None, muted_color: QColor = None):
    """
    Draw a stylized hand diagram within *rect*.

    Args:
        painter: QPainter instance (antialiasing should be on).
        rect: Bounding rectangle for the hand.
        finger_states: (thumb, index, middle, ring, pinky) — True = up.
        accent_color: Color for extended fingers.
        muted_color: Color for curled fingers.
    """
    if accent_color is None:
        accent_color = QColor(Colors.ACCENT_SECONDARY)
    if muted_color is None:
        muted_color = QColor(Colors.TEXT_MUTED)

    cx = rect.center().x()
    cy = rect.center().y()
    w = rect.width()
    h = rect.height()

    # Scale factor relative to a 120x140 design size
    sx = w / 120.0
    sy = h / 140.0

    # ── Draw palm (rounded rectangle) ───────────────────────────────
    palm_w = 52 * sx
    palm_h = 46 * sy
    palm_x = cx - palm_w / 2
    palm_y = cy + 10 * sy

    palm_pen = QPen(QColor(Colors.BORDER_HOVER), 1.5 * min(sx, sy))
    palm_pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    painter.setPen(palm_pen)
    painter.setBrush(QBrush(QColor(Colors.BG_CARD)))
    painter.drawRoundedRect(QRectF(palm_x, palm_y, palm_w, palm_h),
                            10 * sx, 10 * sy)

    # ── Finger drawing config ───────────────────────────────────────
    # Each finger: (base_x_offset, base_y_offset, length, angle_deg, width)
    # Angles: 0 = straight up, negative = left, positive = right
    finger_configs = [
        # Thumb — angled to the left
        (-28 * sx, 18 * sy, 30 * sx, -55, 10 * min(sx, sy)),
        # Index
        (-14 * sx, -2 * sy, 42 * sy, -6, 9 * min(sx, sy)),
        # Middle
        (0, -6 * sy, 46 * sy, 0, 9 * min(sx, sy)),
        # Ring
        (14 * sx, -2 * sy, 40 * sy, 6, 8.5 * min(sx, sy)),
        # Pinky
        (26 * sx, 4 * sy, 32 * sy, 12, 7.5 * min(sx, sy)),
    ]

    line_cap = Qt.PenCapStyle.RoundCap

    for i, (dx, dy, length, angle_deg, width) in enumerate(finger_configs):
        is_up = finger_states[i]
        color = accent_color if is_up else muted_color

        base_x = cx + dx
        base_y = palm_y + dy if i == 0 else palm_y + palm_h * 0.15 + dy

        if i == 0:
            # Thumb originates from the side of the palm
            base_x = palm_x + 4 * sx
            base_y = palm_y + palm_h * 0.45

        angle_rad = math.radians(angle_deg - 90)  # -90 because 0deg = up
        end_x = base_x + length * math.cos(angle_rad)
        end_y = base_y + length * math.sin(angle_rad)

        if not is_up:
            # Curled finger: draw a short stub that curves back down
            stub_len = length * 0.35
            mid_x = base_x + stub_len * math.cos(angle_rad)
            mid_y = base_y + stub_len * math.sin(angle_rad)
            # Curve towards palm
            curl_angle = angle_rad + math.radians(120)
            end_x = mid_x + stub_len * 0.6 * math.cos(curl_angle)
            end_y = mid_y + stub_len * 0.6 * math.sin(curl_angle)

            pen = QPen(color, width * 0.8)
            pen.setCapStyle(line_cap)
            painter.setPen(pen)
            path = QPainterPath()
            path.moveTo(base_x, base_y)
            path.quadTo(mid_x, mid_y, end_x, end_y)
            painter.drawPath(path)

            # Draw fingertip dot
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(color))
            painter.drawEllipse(QPointF(end_x, end_y), width * 0.4, width * 0.4)
        else:
            # Extended finger: draw straight line with rounded tip
            pen = QPen(color, width)
            pen.setCapStyle(line_cap)
            painter.setPen(pen)
            painter.drawLine(QPointF(base_x, base_y), QPointF(end_x, end_y))

            # Fingertip circle
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QBrush(color.lighter(130)))
            painter.drawEllipse(QPointF(end_x, end_y), width * 0.5, width * 0.5)


class GestureCard(QWidget):
    """A card showing a gesture illustration, name, and action mapping."""

    def __init__(self, gesture_key: str, action_label: str = "",
                 parent: QWidget | None = None):
        super().__init__(parent)
        self.gesture_key = gesture_key
        self._action = action_label or GESTURE_ACTIONS.get(gesture_key, "")
        self._label = GESTURE_LABELS.get(gesture_key, gesture_key)
        self._finger_states = GESTURE_FINGER_STATES.get(
            gesture_key, (False, False, False, False, False)
        )
        self._active = False

        self.setFixedSize(150, 170)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

    def setActive(self, active: bool):
        if self._active != active:
            self._active = active
            self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = self.rect()
        r = 14.0

        # ── Background ──────────────────────────────────────────────
        bg_color = QColor(Colors.BG_CARD)
        if self._active:
            bg_color = QColor(Colors.BG_HOVER)

        pen_color = QColor(Colors.BORDER)
        if self._active:
            pen_color = QColor(Colors.ACCENT_PRIMARY)

        painter.setPen(QPen(pen_color, 1.5 if self._active else 1))
        painter.setBrush(QBrush(bg_color))
        painter.drawRoundedRect(rect.adjusted(1, 1, -1, -1), r, r)

        # ── Hand illustration ───────────────────────────────────────
        hand_rect = QRectF(15, 10, rect.width() - 30, 80)
        accent = QColor(Colors.ACCENT_SECONDARY) if not self._active else QColor(Colors.ACCENT_PRIMARY_LIGHT)
        draw_hand(painter, hand_rect, self._finger_states, accent_color=accent)

        # ── Gesture name ────────────────────────────────────────────
        painter.setPen(QColor(Colors.TEXT_PRIMARY))
        font = QFont("Segoe UI", 9)
        font.setWeight(QFont.Weight.DemiBold)
        painter.setFont(font)
        text_rect = QRectF(4, 95, rect.width() - 8, 20)
        painter.drawText(text_rect, Qt.AlignmentFlag.AlignCenter, self._label)

        # ── Action label ────────────────────────────────────────────
        if self._action:
            painter.setPen(QColor(Colors.ACCENT_PRIMARY_LIGHT))
            font2 = QFont("Segoe UI", 8)
            font2.setWeight(QFont.Weight.Normal)
            painter.setFont(font2)
            action_rect = QRectF(4, 115, rect.width() - 8, 40)
            painter.drawText(action_rect,
                             Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap,
                             self._action)

        painter.end()

    def sizeHint(self):
        return QSize(150, 170)
