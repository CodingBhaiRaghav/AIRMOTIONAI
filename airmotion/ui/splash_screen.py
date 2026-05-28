"""
AirMotion AI — Premium Splash Screen.
"""

from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QProgressBar
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QPainter, QColor, QLinearGradient, QBrush, QPen, QFont, QRadialGradient
from airmotion.constants import APP_NAME, APP_VERSION, Colors


class SplashScreen(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.SplashScreen)
        self.setFixedSize(500, 350)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, False)

        self._progress = 0
        self._status = "Starting..."

        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 50, 40, 40)
        layout.setSpacing(12)

        # Title
        title = QLabel(APP_NAME)
        title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        title.setStyleSheet(f"""
            font-size: 36px;
            font-weight: bold;
            color: {Colors.ACCENT_PRIMARY_LIGHT};
            background: transparent;
            border: none;
            letter-spacing: 2px;
        """)
        layout.addWidget(title, stretch=2)

        # Subtitle
        subtitle = QLabel("HAND GESTURE CONTROL SYSTEM")
        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)
        subtitle.setStyleSheet(f"""
            font-size: 10px;
            color: {Colors.TEXT_MUTED};
            letter-spacing: 3px;
            background: transparent;
            border: none;
        """)
        layout.addWidget(subtitle)

        # Status
        self.status_label = QLabel("Initializing...")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.status_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; font-size: 11px; background: transparent; border: none;")
        layout.addWidget(self.status_label)

        # Progress bar
        self.progress = QProgressBar()
        self.progress.setStyleSheet(f"""
            QProgressBar {{
                border: none;
                background-color: {Colors.BG_CARD};
                height: 4px;
                border-radius: 2px;
            }}
            QProgressBar::chunk {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
                    stop:0 {Colors.ACCENT_PRIMARY}, stop:1 {Colors.ACCENT_SECONDARY});
                border-radius: 2px;
            }}
        """)
        self.progress.setTextVisible(False)
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        layout.addWidget(self.progress)

        # Version
        ver = QLabel(f"v{APP_VERSION}")
        ver.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ver.setStyleSheet(f"color: {Colors.TEXT_MUTED}; font-size: 9px; background: transparent; border: none;")
        layout.addWidget(ver)

    def set_status(self, text: str):
        self._status = text
        self.status_label.setText(text)

    def set_progress(self, value: int):
        self._progress = value
        self.progress.setValue(value)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Background
        painter.setBrush(QColor(Colors.BG_PRIMARY))
        painter.setPen(QPen(QColor(Colors.ACCENT_PRIMARY), 1))
        painter.drawRoundedRect(self.rect(), 16, 16)

        # Top accent line
        gradient = QLinearGradient(0, 0, self.width(), 0)
        gradient.setColorAt(0, QColor(Colors.ACCENT_PRIMARY))
        gradient.setColorAt(1, QColor(Colors.ACCENT_SECONDARY))
        painter.setPen(QPen(QBrush(gradient), 2))
        painter.drawLine(0, 1, self.width(), 1)

        painter.end()
