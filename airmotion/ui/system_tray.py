"""
AirMotion AI — System Tray.
"""

from PySide6.QtWidgets import QSystemTrayIcon, QMenu
from PySide6.QtGui import QAction, QIcon, QPixmap, QPainter, QColor, QPen, QBrush, QLinearGradient
from PySide6.QtCore import Qt, QObject, Signal, QRectF


class SystemTray(QObject):
    tracking_toggled = Signal()
    quit_requested = Signal()

    def __init__(self, qt_app, main_window, airmotion_app=None):
        super().__init__()
        self.qt_app = qt_app
        self.main_window = main_window
        self.airmotion_app = airmotion_app

        self.tray = QSystemTrayIcon(self)

        # Create a nicer icon programmatically
        pixmap = QPixmap(64, 64)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Gradient circle
        gradient = QLinearGradient(0, 0, 64, 64)
        gradient.setColorAt(0, QColor("#6c5ce7"))
        gradient.setColorAt(1, QColor("#00cec9"))
        painter.setBrush(QBrush(gradient))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawEllipse(4, 4, 56, 56)

        # Inner hand icon (simplified)
        painter.setPen(QPen(QColor("#ffffff"), 2.5))
        painter.drawLine(32, 18, 32, 38)  # middle finger
        painter.drawLine(24, 24, 24, 40)  # index
        painter.drawLine(40, 24, 40, 40)  # ring
        painter.drawLine(18, 30, 18, 42)  # pinky
        painter.drawLine(46, 32, 42, 42)  # thumb
        painter.end()

        self.tray.setIcon(QIcon(pixmap))

        menu = QMenu()

        show_action = QAction("Show Window", self)
        show_action.triggered.connect(self.main_window.showNormal)
        show_action.triggered.connect(self.main_window.activateWindow)
        menu.addAction(show_action)

        menu.addSeparator()

        toggle_action = QAction("Toggle Tracking", self)
        toggle_action.triggered.connect(self.tracking_toggled.emit)
        menu.addAction(toggle_action)

        menu.addSeparator()

        quit_action = QAction("Quit", self)
        quit_action.triggered.connect(self.quit_requested.emit)
        menu.addAction(quit_action)

        self.tray.setContextMenu(menu)
        self.tray.setToolTip("AirMotion AI - Hand Gesture Control")
        self.tray.activated.connect(self._on_activated)
        self.tray.show()

    def _on_activated(self, reason):
        if reason == QSystemTrayIcon.ActivationReason.DoubleClick:
            self.main_window.showNormal()
            self.main_window.activateWindow()

    def show_notification(self, msg):
        self.tray.showMessage("AirMotion AI", msg, QSystemTrayIcon.MessageIcon.Information, 2000)
