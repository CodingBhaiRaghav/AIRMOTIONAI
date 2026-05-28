"""
AirMotion AI — Live Webcam Camera Preview Widget.

Displays video frames from the camera, handles BGR→QImage conversion,
aspect-ratio scaling, placeholder state, and optional hand landmark overlay.
"""

import numpy as np

from PySide6.QtCore import Qt, QSize, QRect, QPointF, QTimer
from PySide6.QtGui import (
    QPainter, QColor, QImage, QPixmap, QPen, QBrush, QFont,
    QLinearGradient,
)
from PySide6.QtWidgets import QWidget, QSizePolicy

from airmotion.constants import Colors, HAND_CONNECTIONS


class CameraPreview(QWidget):
    """Live camera preview with optional hand skeleton overlay."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("cameraPreview")
        self.setMinimumSize(320, 240)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

        self._pixmap: QPixmap | None = None
        self._landmarks: list | None = None
        self._show_skeleton = True

        # Throttle rendering
        self._frame_pending = False

    # ── Public API ─────────────────────────────────────
    def updateFrame(self, bgr_array: np.ndarray):
        """Accept a BGR numpy array and convert to QPixmap for display."""
        if bgr_array is None or bgr_array.size == 0:
            self._pixmap = None
            self.update()
            return

        h, w, ch = bgr_array.shape
        # BGR → RGB
        rgb = bgr_array[:, :, ::-1].copy()
        bytes_per_line = ch * w
        qimg = QImage(rgb.data, w, h, bytes_per_line, QImage.Format.Format_RGB888)
        self._pixmap = QPixmap.fromImage(qimg)
        self.update()

    def drawLandmarks(self, landmarks_list: list | None):
        """Set hand landmarks for skeleton overlay.

        landmarks_list: list of (x_norm, y_norm) tuples for 21 landmarks,
        with coordinates normalized to 0..1 relative to the frame.
        Pass None to clear.
        """
        self._landmarks = landmarks_list
        self.update()

    def setShowSkeleton(self, show: bool):
        self._show_skeleton = show
        self.update()

    def clearFrame(self):
        self._pixmap = None
        self._landmarks = None
        self.update()

    # ── Painting ───────────────────────────────────────
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        rect = self.rect()

        # Background
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(Colors.BG_TERTIARY))
        painter.drawRoundedRect(rect, 12, 12)

        if self._pixmap and not self._pixmap.isNull():
            # Scale pixmap to fit while maintaining aspect ratio
            scaled = self._pixmap.scaled(
                rect.size(),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            # Center the scaled image
            x = rect.x() + (rect.width() - scaled.width()) // 2
            y = rect.y() + (rect.height() - scaled.height()) // 2
            dest = QRect(x, y, scaled.width(), scaled.height())

            # Clip to rounded rect
            from PySide6.QtGui import QPainterPath
            clip_path = QPainterPath()
            clip_path.addRoundedRect(rect.toRectF(), 12, 12)
            painter.setClipPath(clip_path)

            painter.drawPixmap(dest, scaled)

            # Skeleton overlay
            if self._show_skeleton and self._landmarks and len(self._landmarks) >= 21:
                self._draw_skeleton(painter, dest)

            painter.setClipping(False)
        else:
            self._draw_placeholder(painter, rect)

        painter.end()

    def _draw_placeholder(self, painter: QPainter, rect: QRect):
        """Draw 'No Camera' placeholder."""
        # Icon
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(Colors.BG_SURFACE))
        cx, cy = rect.center().x(), rect.center().y()
        painter.drawEllipse(int(cx - 30), int(cy - 40), 60, 60)

        # Camera emoji
        painter.setPen(QColor(Colors.TEXT_MUTED))
        font = QFont("Segoe UI Emoji", 24)
        painter.setFont(font)
        painter.drawText(
            QRect(int(cx - 30), int(cy - 40), 60, 60),
            Qt.AlignmentFlag.AlignCenter,
            "📷",
        )

        # Text
        painter.setPen(QColor(Colors.TEXT_SECONDARY))
        font = QFont("Segoe UI", 11)
        painter.setFont(font)
        painter.drawText(
            QRect(rect.x(), cy + 30, rect.width(), 24),
            Qt.AlignmentFlag.AlignCenter,
            "No Camera Feed",
        )

        painter.setPen(QColor(Colors.TEXT_MUTED))
        font.setPixelSize(10)
        painter.setFont(font)
        painter.drawText(
            QRect(rect.x(), cy + 52, rect.width(), 20),
            Qt.AlignmentFlag.AlignCenter,
            "Waiting for camera input…",
        )

    def _draw_skeleton(self, painter: QPainter, dest: QRect):
        """Draw hand landmark skeleton overlay."""
        lm = self._landmarks
        if not lm:
            return

        # Convert normalized coords to pixel coords within dest rect
        def to_px(idx: int) -> QPointF:
            nx, ny = lm[idx]
            return QPointF(dest.x() + nx * dest.width(),
                           dest.y() + ny * dest.height())

        # Draw connections
        pen = QPen(QColor(Colors.SKELETON_LINE), 2)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        for start_idx, end_idx in HAND_CONNECTIONS:
            if start_idx < len(lm) and end_idx < len(lm):
                painter.drawLine(to_px(start_idx), to_px(end_idx))

        # Draw landmark points
        painter.setPen(Qt.PenStyle.NoPen)
        point_color = QColor(Colors.SKELETON_POINT)
        for i in range(min(21, len(lm))):
            pt = to_px(i)
            r = 4.0 if i in (4, 8, 12, 16, 20) else 3.0  # bigger for fingertips
            painter.setBrush(QColor(Colors.SKELETON_ACTIVE) if i in (4, 8, 12, 16, 20) else point_color)
            painter.drawEllipse(pt, r, r)

    def sizeHint(self):
        return QSize(480, 360)
