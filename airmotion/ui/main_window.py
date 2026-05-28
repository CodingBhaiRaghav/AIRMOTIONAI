"""
AirMotion AI — Main Window (v2 — Premium UI).

Redesigned with gesture reference cards, polished dashboard,
and modern glass-morphism aesthetics.
"""

import sys
import os
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QStackedWidget, QFrame, QGridLayout,
    QScrollArea, QSizePolicy, QSpacerItem, QComboBox,
)
from PySide6.QtCore import Qt, QObject, Signal, Slot, QPoint, QSize, QTimer
from PySide6.QtGui import QIcon, QPixmap, QImage, QColor, QPainter, QBrush, QPen, QLinearGradient

from airmotion.constants import (
    APP_NAME, APP_VERSION, Colors, WINDOW_MIN_WIDTH, WINDOW_MIN_HEIGHT,
    SIDEBAR_WIDTH, TITLE_BAR_HEIGHT, GestureType, ActionType,
    CARD_BORDER_RADIUS,
)
from airmotion.ui.widgets.sensitivity_slider import SensitivitySlider
from airmotion.ui.widgets.toggle_switch import ToggleSwitch
from airmotion.ui.widgets.camera_preview import CameraPreview
from airmotion.ui.widgets.fps_counter import FPSCounter
from airmotion.ui.widgets.status_indicator import StatusIndicator
from airmotion.config import Config


GESTURE_ASSET_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "gestures")


class UISignals(QObject):
    """Signals to cross from processing thread to UI thread safely."""
    frame_ready = Signal(object)        # np.ndarray BGR
    landmarks_ready = Signal(list)       # list of landmark lists
    gesture_detected = Signal(str, float) # gesture_type, confidence
    fps_updated = Signal(float)
    status_changed = Signal(str)
    engine_ready = Signal()


# ─── Title Bar ──────────────────────────────────────────────────────

class TitleBar(QFrame):
    """Custom draggable title bar."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.parent_window = parent
        self.setObjectName("titleBar")
        self.setFixedHeight(TITLE_BAR_HEIGHT)
        self._drag_pos = None

        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 0, 8, 0)
        layout.setSpacing(12)

        # App icon (gradient circle)
        icon = QLabel()
        icon.setFixedSize(22, 22)
        icon.setStyleSheet(f"""
            background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                stop:0 {Colors.ACCENT_PRIMARY}, stop:1 {Colors.ACCENT_SECONDARY});
            border-radius: 11px;
        """)
        layout.addWidget(icon)

        # Title + subtitle
        title_col = QVBoxLayout()
        title_col.setSpacing(0)
        title_col.setContentsMargins(0, 2, 0, 2)

        title_label = QLabel(APP_NAME)
        title_label.setObjectName("windowTitle")
        subtitle_label = QLabel("HAND GESTURE CONTROL")
        subtitle_label.setObjectName("appSubtitle")
        title_col.addWidget(title_label)
        title_col.addWidget(subtitle_label)
        layout.addLayout(title_col)

        layout.addStretch()

        # Window controls
        for text, slot, hover_color in [
            ("\u2014", lambda: self.parent_window.showMinimized(), "rgba(255,255,255,0.08)"),
            ("\u25a1", self.toggle_maximize, "rgba(255,255,255,0.08)"),
            ("\u2715", lambda: self.parent_window.close(), "#e81123"),
        ]:
            btn = QPushButton(text)
            btn.setFixedSize(36, 36)
            btn.setStyleSheet(f"""
                QPushButton {{ background: transparent; border: none; color: #888; font-size: 14px; }}
                QPushButton:hover {{ background: {hover_color}; border-radius: 6px; color: #fff; }}
            """)
            btn.clicked.connect(slot)
            layout.addWidget(btn)

    def toggle_maximize(self):
        if self.parent_window.isMaximized():
            self.parent_window.showNormal()
        else:
            self.parent_window.showMaximized()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_pos = event.globalPosition().toPoint() - self.parent_window.frameGeometry().topLeft()

    def mouseMoveEvent(self, event):
        if self._drag_pos and event.buttons() & Qt.MouseButton.LeftButton:
            self.parent_window.move(event.globalPosition().toPoint() - self._drag_pos)

    def mouseReleaseEvent(self, event):
        self._drag_pos = None


# ─── Sidebar ────────────────────────────────────────────────────────

class Sidebar(QFrame):
    """Navigation sidebar."""
    page_changed = Signal(int)

    BUTTONS = [
        ("Dashboard", 0),
        ("Gestures",  1),
        ("Settings",  2),
    ]

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("sidebar")
        self.setFixedWidth(SIDEBAR_WIDTH)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 12, 0, 12)
        layout.setSpacing(2)

        self._buttons: list[QPushButton] = []

        for label, idx in self.BUTTONS:
            btn = QPushButton(f"  {label}")
            btn.setCheckable(True)
            btn.setProperty("class", "SidebarButton")
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda checked, i=idx: self._on_click(i))
            btn.setMinimumHeight(40)
            layout.addWidget(btn)
            self._buttons.append(btn)

        layout.addStretch()

        ver = QLabel(f"v{APP_VERSION}")
        ver.setAlignment(Qt.AlignmentFlag.AlignCenter)
        ver.setStyleSheet(f"color: {Colors.TEXT_MUTED}; font-size: 9px;")
        layout.addWidget(ver)

    def _on_click(self, idx: int):
        for i, btn in enumerate(self._buttons):
            btn.setChecked(i == idx)
        self.page_changed.emit(idx)

    def set_active(self, idx: int):
        for i, btn in enumerate(self._buttons):
            btn.setChecked(i == idx)


# ─── Dashboard Page ─────────────────────────────────────────────────

class DashboardPage(QWidget):
    """Main dashboard with camera preview, stats, and current gesture."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.config = Config.instance()
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(16)

        # Header
        header = QHBoxLayout()
        header.setSpacing(12)

        title_col = QVBoxLayout()
        title_col.setSpacing(2)
        title = QLabel("Dashboard")
        title.setObjectName("sectionTitle")
        subtitle = QLabel("Real-time hand tracking and gesture control")
        subtitle.setObjectName("sectionSubtitle")
        title_col.addWidget(title)
        title_col.addWidget(subtitle)
        header.addLayout(title_col)
        header.addStretch()

        # Status indicator
        status_row = QHBoxLayout()
        status_row.setSpacing(6)
        self.status_indicator = StatusIndicator("inactive")
        self.status_label = QLabel("Inactive")
        self.status_label.setObjectName("statusError")
        status_row.addWidget(self.status_indicator)
        status_row.addWidget(self.status_label)
        header.addLayout(status_row)

        layout.addLayout(header)

        # Main content: camera + stats
        content = QHBoxLayout()
        content.setSpacing(16)

        # Camera preview card
        cam_card = QFrame()
        cam_card.setProperty("class", "Card")
        cam_layout = QVBoxLayout(cam_card)
        cam_layout.setContentsMargins(8, 8, 8, 8)
        cam_layout.setSpacing(8)

        cam_header = QLabel("Camera Feed")
        cam_header.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; font-weight: 600; font-size: 12px; padding: 4px;")
        cam_layout.addWidget(cam_header)

        self.camera_preview = CameraPreview()
        cam_layout.addWidget(self.camera_preview, stretch=1)

        content.addWidget(cam_card, stretch=3)

        # Right column
        right_col = QVBoxLayout()
        right_col.setSpacing(12)

        # Performance card
        stats_card = QFrame()
        stats_card.setProperty("class", "Card")
        stats_layout = QVBoxLayout(stats_card)
        stats_layout.setContentsMargins(16, 16, 16, 16)
        stats_layout.setSpacing(12)

        stats_title = QLabel("Performance")
        stats_title.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; font-weight: 600; font-size: 12px;")
        stats_layout.addWidget(stats_title)

        fps_row = QHBoxLayout()
        fps_label = QLabel("Frame Rate")
        fps_label.setStyleSheet(f"color: {Colors.TEXT_MUTED}; font-size: 11px;")
        self.fps_counter = FPSCounter()
        fps_row.addWidget(fps_label)
        fps_row.addStretch()
        fps_row.addWidget(self.fps_counter)
        stats_layout.addLayout(fps_row)

        hands_row = QHBoxLayout()
        hands_label = QLabel("Hand Tracking")
        hands_label.setStyleSheet(f"color: {Colors.TEXT_MUTED}; font-size: 11px;")
        self.hands_status = QLabel("No Hand")
        self.hands_status.setStyleSheet(f"color: {Colors.TEXT_MUTED}; font-weight: 600; font-size: 12px;")
        hands_row.addWidget(hands_label)
        hands_row.addStretch()
        hands_row.addWidget(self.hands_status)
        stats_layout.addLayout(hands_row)

        right_col.addWidget(stats_card)

        # Current gesture card
        gesture_card = QFrame()
        gesture_card.setProperty("class", "Card")
        gesture_layout = QVBoxLayout(gesture_card)
        gesture_layout.setContentsMargins(16, 16, 16, 16)
        gesture_layout.setSpacing(8)

        gesture_title = QLabel("Current Gesture")
        gesture_title.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; font-weight: 600; font-size: 12px;")
        gesture_layout.addWidget(gesture_title)

        self.gesture_name = QLabel("None")
        self.gesture_name.setStyleSheet(f"color: {Colors.ACCENT_PRIMARY_LIGHT}; font-weight: bold; font-size: 20px;")
        self.gesture_name.setAlignment(Qt.AlignmentFlag.AlignCenter)
        gesture_layout.addWidget(self.gesture_name)

        self.gesture_action = QLabel("")
        self.gesture_action.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; font-size: 12px;")
        self.gesture_action.setAlignment(Qt.AlignmentFlag.AlignCenter)
        gesture_layout.addWidget(self.gesture_action)

        self.gesture_conf = QLabel("")
        self.gesture_conf.setStyleSheet(f"color: {Colors.TEXT_MUTED}; font-size: 10px;")
        self.gesture_conf.setAlignment(Qt.AlignmentFlag.AlignCenter)
        gesture_layout.addWidget(self.gesture_conf)

        gesture_layout.addStretch()
        right_col.addWidget(gesture_card, stretch=1)

        content.addLayout(right_col, stretch=2)
        layout.addLayout(content, stretch=1)

    def update_gesture(self, gtype: str, confidence: float):
        friendly = _gesture_friendly_name(gtype)
        action = _gesture_action_name(gtype)
        self.gesture_name.setText(friendly)
        self.gesture_action.setText(action)
        self.gesture_conf.setText(f"Confidence: {confidence:.0%}")

    def update_status(self, status: str):
        if status == "active":
            self.status_indicator.setStatus("active")
            self.status_label.setText("Active")
            self.status_label.setObjectName("statusActive")
        elif status == "paused":
            self.status_indicator.setStatus("paused")
            self.status_label.setText("Paused")
            self.status_label.setObjectName("statusPaused")
        else:
            self.status_indicator.setStatus("inactive")
            self.status_label.setText("Inactive")
            self.status_label.setObjectName("statusError")
        self.status_label.style().unpolish(self.status_label)
        self.status_label.style().polish(self.status_label)

    def update_hand_detected(self, detected: bool):
        if detected:
            self.hands_status.setText("Hand Detected")
            self.hands_status.setStyleSheet(f"color: {Colors.SUCCESS}; font-weight: 600; font-size: 12px;")
        else:
            self.hands_status.setText("No Hand")
            self.hands_status.setStyleSheet(f"color: {Colors.TEXT_MUTED}; font-weight: 600; font-size: 12px;")


# ─── Gesture Reference Page ─────────────────────────────────────────

GESTURE_CARDS = [
    {"image": "point.png",           "name": "Point",        "action": "Move Cursor",           "desc": "Extend index finger only"},
    {"image": "pinch.png",           "name": "Pinch",        "action": "Left Click",            "desc": "Touch thumb to index tip"},
    {"image": "middle_pinch.png",    "name": "Mid Pinch",    "action": "Right Click",           "desc": "Touch thumb to middle tip"},
    {"image": "index_thumb_click.png","name": "L-Shape",     "action": "Double Click",          "desc": "Index + thumb extended"},
    {"image": "scroll.png",          "name": "Two Fingers",  "action": "Scroll Up/Down",        "desc": "Index + middle extended"},
    {"image": "drag.png",            "name": "Drag",         "action": "Drag & Drop",           "desc": "Hold pinch for 0.3s"},
    {"image": "thumbs_up.png",       "name": "Thumbs Up",    "action": "Volume Up",             "desc": "Thumb up, others curled"},
    {"image": "thumbs_down.png",     "name": "Thumbs Down",  "action": "Volume Down",           "desc": "Thumb down, others curled"},
    {"image": "victory.png",         "name": "Victory",      "action": "Screenshot",            "desc": "Index + middle in V"},
    {"image": "swipe.png",           "name": "Swipe",        "action": "Prev/Next Track",       "desc": "Open palm sweep"},
    {"image": "grab.png",            "name": "Grab",         "action": "Pause/Resume",          "desc": "Closed fist"},
    {"image": "open_palm.png",       "name": "Open Palm",    "action": "Confirm / Resume",      "desc": "Open palm hold 1s"},
]


class GestureRefCard(QFrame):
    """A single gesture reference card with image and labels."""

    def __init__(self, image_path: str, name: str, action: str, desc: str, parent=None):
        super().__init__(parent)
        self.setObjectName("gestureCard")
        self.setFixedSize(180, 220)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)

        img_label = QLabel()
        img_label.setFixedSize(164, 130)
        img_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        img_label.setStyleSheet("border-radius: 8px; background: rgba(10,10,18,0.5);")

        pixmap = QPixmap(image_path)
        if not pixmap.isNull():
            scaled = pixmap.scaled(164, 130, Qt.AspectRatioMode.KeepAspectRatio,
                                   Qt.TransformationMode.SmoothTransformation)
            img_label.setPixmap(scaled)
        else:
            img_label.setText("?")
            img_label.setStyleSheet(f"color: {Colors.TEXT_MUTED}; font-size: 24px;")

        layout.addWidget(img_label, alignment=Qt.AlignmentFlag.AlignCenter)

        name_lbl = QLabel(name)
        name_lbl.setObjectName("gestureName")
        name_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(name_lbl)

        action_lbl = QLabel(action)
        action_lbl.setObjectName("gestureAction")
        action_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(action_lbl)

        desc_lbl = QLabel(desc)
        desc_lbl.setObjectName("gestureShortcut")
        desc_lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        desc_lbl.setWordWrap(True)
        layout.addWidget(desc_lbl)


class GesturesPage(QWidget):
    """Gesture reference guide page."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 20, 24, 20)
        outer.setSpacing(16)

        header_col = QVBoxLayout()
        header_col.setSpacing(2)
        title = QLabel("Gesture Reference")
        title.setObjectName("sectionTitle")
        subtitle = QLabel("Learn the hand gestures to control your computer")
        subtitle.setObjectName("sectionSubtitle")
        header_col.addWidget(title)
        header_col.addWidget(subtitle)
        outer.addLayout(header_col)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")

        container = QWidget()
        container.setStyleSheet("background: transparent;")
        grid = QGridLayout(container)
        grid.setSpacing(16)
        grid.setContentsMargins(0, 0, 8, 0)

        for i, card_info in enumerate(GESTURE_CARDS):
            img_path = os.path.join(GESTURE_ASSET_DIR, card_info["image"])
            card = GestureRefCard(
                img_path,
                card_info["name"],
                card_info["action"],
                card_info["desc"],
            )
            row = i // 4
            col = i % 4
            grid.addWidget(card, row, col, Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)

        scroll.setWidget(container)
        outer.addWidget(scroll, stretch=1)


# ─── Settings Page ──────────────────────────────────────────────────

class SettingsPage(QWidget):
    """Settings page with all configuration options."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.config = Config.instance()
        self._setup_ui()

    def _setup_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 20, 24, 20)
        outer.setSpacing(16)

        title = QLabel("Settings")
        title.setObjectName("sectionTitle")
        subtitle = QLabel("Configure tracking, sensitivity, and application behavior")
        subtitle.setObjectName("sectionSubtitle")
        outer.addWidget(title)
        outer.addWidget(subtitle)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setStyleSheet("QScrollArea { border: none; background: transparent; }")

        content = QWidget()
        content.setStyleSheet("background: transparent;")
        layout = QVBoxLayout(content)
        layout.setContentsMargins(0, 0, 8, 0)
        layout.setSpacing(16)

        # Performance Profile
        perf_card = self._make_card("Performance Profile")
        p_layout = perf_card.layout()

        profile_row = QHBoxLayout()
        profile_label = QLabel("Profile:")
        profile_label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; font-size: 12px;")
        profile_row.addWidget(profile_label)

        self.profile_combo = QComboBox()
        self.profile_combo.addItems(["Power Saver", "Balanced", "Performance"])
        profile_map = {"low": 0, "medium": 1, "high": 2}
        self.profile_combo.setCurrentIndex(
            profile_map.get(self.config.get("performance_profile", "medium"), 1)
        )
        self.profile_combo.currentIndexChanged.connect(self._on_profile_changed)
        profile_row.addWidget(self.profile_combo, stretch=1)
        p_layout.addLayout(profile_row)
        layout.addWidget(perf_card)

        # Tracking
        tracking_card = self._make_card("Tracking")
        t_layout = tracking_card.layout()

        self.toggle_tracking = ToggleSwitch("Enable Tracking", self.config.get("tracking_enabled", True))
        self.toggle_tracking.toggled.connect(lambda v: self.config.set("tracking_enabled", v))
        t_layout.addWidget(self.toggle_tracking)

        self.toggle_preview = ToggleSwitch("Camera Preview", self.config.get("show_camera_preview", True))
        self.toggle_preview.toggled.connect(lambda v: self.config.set("show_camera_preview", v))
        t_layout.addWidget(self.toggle_preview)

        self.toggle_skeleton = ToggleSwitch("Skeleton Overlay", self.config.get("show_skeleton_overlay", True))
        self.toggle_skeleton.toggled.connect(lambda v: self.config.set("show_skeleton_overlay", v))
        t_layout.addWidget(self.toggle_skeleton)

        layout.addWidget(tracking_card)

        # Cursor
        cursor_card = self._make_card("Cursor Control")
        c_layout = cursor_card.layout()

        self.sensitivity_slider = SensitivitySlider(
            label="Sensitivity", min_val=0.1, max_val=3.0, step=0.1,
            initial=self.config.get("sensitivity", 1.0), suffix="", decimals=1,
        )
        self.sensitivity_slider.valueChanged.connect(lambda v: self.config.set("sensitivity", round(v, 1)))
        c_layout.addWidget(self.sensitivity_slider)

        self.smoothing_slider = SensitivitySlider(
            label="Smoothing", min_val=0.0, max_val=1.0, step=0.05,
            initial=self.config.get("smoothing", 0.5), suffix="", decimals=2,
        )
        self.smoothing_slider.valueChanged.connect(lambda v: self.config.set("smoothing", round(v, 2)))
        c_layout.addWidget(self.smoothing_slider)

        layout.addWidget(cursor_card)

        # Gestures
        gesture_card = self._make_card("Gesture Settings")
        g_layout = gesture_card.layout()

        self.pinch_slider = SensitivitySlider(
            label="Pinch Threshold", min_val=0.02, max_val=0.10, step=0.005,
            initial=self.config.get("pinch_threshold", 0.045), suffix="", decimals=3,
        )
        self.pinch_slider.valueChanged.connect(lambda v: self.config.set("pinch_threshold", round(v, 3)))
        g_layout.addWidget(self.pinch_slider)

        self.cooldown_slider = SensitivitySlider(
            label="Gesture Cooldown", min_val=0.1, max_val=1.0, step=0.05,
            initial=self.config.get("gesture_cooldown", 0.35), suffix="s", decimals=2,
        )
        self.cooldown_slider.valueChanged.connect(lambda v: self.config.set("gesture_cooldown", round(v, 2)))
        g_layout.addWidget(self.cooldown_slider)

        self.scroll_slider = SensitivitySlider(
            label="Scroll Speed", min_val=20, max_val=120, step=5,
            initial=self.config.get("scroll_speed", 60), suffix="", decimals=0,
        )
        self.scroll_slider.valueChanged.connect(lambda v: self.config.set("scroll_speed", int(v)))
        g_layout.addWidget(self.scroll_slider)

        layout.addWidget(gesture_card)

        # Application
        app_card = self._make_card("Application")
        a_layout = app_card.layout()

        self.toggle_autostart = ToggleSwitch("Start with Windows", self.config.get("auto_start", False))
        self.toggle_autostart.toggled.connect(self._on_autostart_toggled)
        a_layout.addWidget(self.toggle_autostart)

        self.toggle_tray = ToggleSwitch("Minimize to Tray", self.config.get("minimize_to_tray", True))
        self.toggle_tray.toggled.connect(lambda v: self.config.set("minimize_to_tray", v))
        a_layout.addWidget(self.toggle_tray)

        self.toggle_sounds = ToggleSwitch("Sound Effects", self.config.get("sound_effects", False))
        self.toggle_sounds.toggled.connect(lambda v: self.config.set("sound_effects", v))
        a_layout.addWidget(self.toggle_sounds)

        layout.addWidget(app_card)

        layout.addStretch()
        scroll.setWidget(content)
        outer.addWidget(scroll, stretch=1)

    def _make_card(self, title: str) -> QFrame:
        card = QFrame()
        card.setProperty("class", "Card")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(16, 16, 16, 16)
        cl.setSpacing(12)
        t = QLabel(title)
        t.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; font-weight: 600; font-size: 13px;")
        cl.addWidget(t)
        return card

    def _on_profile_changed(self, idx: int):
        profile_map = {0: "low", 1: "medium", 2: "high"}
        self.config.set("performance_profile", profile_map.get(idx, "medium"))

    def _on_autostart_toggled(self, enabled: bool):
        self.config.set("auto_start", enabled)
        try:
            from airmotion.utils.autostart import enable_autostart, disable_autostart
            if enabled:
                enable_autostart()
            else:
                disable_autostart()
        except Exception:
            pass


# ─── Main Window ────────────────────────────────────────────────────

class MainWindow(QMainWindow):
    """The primary application window."""

    toggle_tracking_requested = Signal()

    def __init__(self, signals: UISignals):
        super().__init__()
        self.signals = signals
        self.config = Config.instance()

        self._setup_window()
        self._setup_ui()
        self._connect_signals()

    def _setup_window(self):
        self.setWindowTitle(APP_NAME)
        self.setMinimumSize(WINDOW_MIN_WIDTH, WINDOW_MIN_HEIGHT)
        self.resize(1100, 720)
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, False)

    def _setup_ui(self):
        central = QWidget()
        central.setStyleSheet(f"background-color: {Colors.BG_PRIMARY};")
        self.setCentralWidget(central)

        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        self.title_bar = TitleBar(self)
        main_layout.addWidget(self.title_bar)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(0)

        self.sidebar = Sidebar()
        self.sidebar.page_changed.connect(self._switch_page)
        body.addWidget(self.sidebar)

        self.pages = QStackedWidget()
        self.pages.setStyleSheet("background: transparent;")

        self.dashboard_page = DashboardPage()
        self.gestures_page = GesturesPage()
        self.settings_page = SettingsPage()

        self.pages.addWidget(self.dashboard_page)  # 0
        self.pages.addWidget(self.gestures_page)    # 1
        self.pages.addWidget(self.settings_page)    # 2

        body.addWidget(self.pages, stretch=1)
        main_layout.addLayout(body, stretch=1)

        self.sidebar.set_active(0)
        self.pages.setCurrentIndex(0)

    def _connect_signals(self):
        self.signals.frame_ready.connect(self._on_frame)
        self.signals.gesture_detected.connect(self._on_gesture)
        self.signals.fps_updated.connect(self._on_fps)
        self.signals.status_changed.connect(self._on_status)
        self.signals.landmarks_ready.connect(self._on_landmarks)

    def _switch_page(self, idx: int):
        self.pages.setCurrentIndex(idx)

    @Slot(object)
    def _on_frame(self, frame):
        self.dashboard_page.camera_preview.updateFrame(frame)

    @Slot(str, float)
    def _on_gesture(self, gtype, confidence):
        self.dashboard_page.update_gesture(gtype, confidence)

    @Slot(float)
    def _on_fps(self, fps):
        self.dashboard_page.fps_counter.updateFPS(fps)

    @Slot(str)
    def _on_status(self, status):
        self.dashboard_page.update_status(status)

    @Slot(list)
    def _on_landmarks(self, landmarks_list):
        if landmarks_list and len(landmarks_list) >= 21:
            self.dashboard_page.update_hand_detected(True)
            flat = [(lm.x, lm.y) for lm in landmarks_list]
            self.dashboard_page.camera_preview.drawLandmarks(flat)
        else:
            self.dashboard_page.update_hand_detected(False)
            self.dashboard_page.camera_preview.drawLandmarks(None)

    def closeEvent(self, event):
        event.accept()


# ─── Helpers ────────────────────────────────────────────────────────

_GESTURE_FRIENDLY = {
    GestureType.PINCH:            "Pinch",
    GestureType.MIDDLE_PINCH:     "Middle Pinch",
    GestureType.INDEX_CLICK:      "Index Click",
    GestureType.THUMB_CLICK:      "Thumb Click",
    GestureType.INDEX_THUMB_CLICK:"L-Shape",
    GestureType.SCROLL_UP:        "Scroll Up",
    GestureType.SCROLL_DOWN:      "Scroll Down",
    GestureType.DRAG:             "Drag",
    GestureType.THUMBS_UP:        "Thumbs Up",
    GestureType.THUMBS_DOWN:      "Thumbs Down",
    GestureType.SWIPE_LEFT:       "Swipe Left",
    GestureType.SWIPE_RIGHT:      "Swipe Right",
    GestureType.GRAB:             "Grab",
    GestureType.OPEN_PALM:        "Open Palm",
    GestureType.VICTORY:          "Victory",
    GestureType.THREE_FINGERS:    "Three Fingers",
}

_GESTURE_ACTIONS = {
    GestureType.PINCH:            "Left Click",
    GestureType.MIDDLE_PINCH:     "Right Click",
    GestureType.INDEX_CLICK:      "Left Click",
    GestureType.THUMB_CLICK:      "Right Click",
    GestureType.INDEX_THUMB_CLICK:"Double Click",
    GestureType.SCROLL_UP:        "Scroll Up",
    GestureType.SCROLL_DOWN:      "Scroll Down",
    GestureType.DRAG:             "Drag & Drop",
    GestureType.THUMBS_UP:        "Volume Up",
    GestureType.THUMBS_DOWN:      "Volume Down",
    GestureType.SWIPE_LEFT:       "Previous Track",
    GestureType.SWIPE_RIGHT:      "Next Track",
    GestureType.GRAB:             "Pause Tracking",
    GestureType.OPEN_PALM:        "Resume Tracking",
    GestureType.VICTORY:          "Screenshot",
    GestureType.THREE_FINGERS:    "Custom Action",
}


def _gesture_friendly_name(gtype: str) -> str:
    return _GESTURE_FRIENDLY.get(gtype, gtype)


def _gesture_action_name(gtype: str) -> str:
    return _GESTURE_ACTIONS.get(gtype, "")
