"""
AirMotion AI — Application-wide constants.

Central repository for all magic numbers, landmark indices, 
default thresholds, color palette, and performance targets.
"""

import os
import sys

# ─── Application Metadata ──────────────────────────────────────────────
APP_NAME = "AirMotion AI"
APP_VERSION = "1.0.0"
APP_AUTHOR = "AirMotion Team"
APP_DESCRIPTION = "Futuristic Hand Gesture Control System"

# ─── Paths ──────────────────────────────────────────────────────────────
APP_DATA_DIR = os.path.join(os.environ.get("APPDATA", ""), "AirMotion")
CONFIG_FILE = os.path.join(APP_DATA_DIR, "config.json")
LOG_FILE = os.path.join(APP_DATA_DIR, "airmotion.log")
ASSETS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
ICONS_DIR = os.path.join(ASSETS_DIR, "icons")
SOUNDS_DIR = os.path.join(ASSETS_DIR, "sounds")
FONTS_DIR = os.path.join(ASSETS_DIR, "fonts")

# ─── MediaPipe Hand Landmark Indices ────────────────────────────────────
# 21 landmarks per hand
WRIST = 0
THUMB_CMC = 1
THUMB_MCP = 2
THUMB_IP = 3
THUMB_TIP = 4
INDEX_MCP = 5
INDEX_PIP = 6
INDEX_DIP = 7
INDEX_TIP = 8
MIDDLE_MCP = 9
MIDDLE_PIP = 10
MIDDLE_DIP = 11
MIDDLE_TIP = 12
RING_MCP = 13
RING_PIP = 14
RING_DIP = 15
RING_TIP = 16
PINKY_MCP = 17
PINKY_PIP = 18
PINKY_DIP = 19
PINKY_TIP = 20

# Finger tip indices for quick access
FINGER_TIPS = [THUMB_TIP, INDEX_TIP, MIDDLE_TIP, RING_TIP, PINKY_TIP]
FINGER_PIPS = [THUMB_IP, INDEX_PIP, MIDDLE_PIP, RING_PIP, PINKY_PIP]
FINGER_MCPS = [THUMB_MCP, INDEX_MCP, MIDDLE_MCP, RING_MCP, PINKY_MCP]

# Landmark connections for skeleton drawing
HAND_CONNECTIONS = [
    (WRIST, THUMB_CMC), (THUMB_CMC, THUMB_MCP), (THUMB_MCP, THUMB_IP), (THUMB_IP, THUMB_TIP),
    (WRIST, INDEX_MCP), (INDEX_MCP, INDEX_PIP), (INDEX_PIP, INDEX_DIP), (INDEX_DIP, INDEX_TIP),
    (WRIST, MIDDLE_MCP), (MIDDLE_MCP, MIDDLE_PIP), (MIDDLE_PIP, MIDDLE_DIP), (MIDDLE_DIP, MIDDLE_TIP),
    (WRIST, RING_MCP), (RING_MCP, RING_PIP), (RING_PIP, RING_DIP), (RING_DIP, RING_TIP),
    (WRIST, PINKY_MCP), (PINKY_MCP, PINKY_PIP), (PINKY_PIP, PINKY_DIP), (PINKY_DIP, PINKY_TIP),
    (INDEX_MCP, MIDDLE_MCP), (MIDDLE_MCP, RING_MCP), (RING_MCP, PINKY_MCP),
]

# ─── Performance Targets ───────────────────────────────────────────────
class PerformanceProfile:
    """Performance profiles for different hardware capabilities."""
    
    # Low-end profile (Intel HD / older integrated)
    LOW = {
        "name": "Power Saver",
        "camera_width": 424,
        "camera_height": 240,
        "model_complexity": 0,
        "target_fps": 20,
        "process_every_n_frames": 2,  # skip every other frame
        "ui_update_fps": 15,
        "min_detection_confidence": 0.6,
        "min_tracking_confidence": 0.5,
        "enable_camera_preview": False,
        "enable_skeleton_overlay": False,
    }
    
    MEDIUM = {
        "name": "Balanced",
        "camera_width": 640,
        "camera_height": 360,
        "model_complexity": 0,
        "target_fps": 30,
        "process_every_n_frames": 2,
        "ui_update_fps": 24,
        "min_detection_confidence": 0.6,
        "min_tracking_confidence": 0.6,
        "enable_camera_preview": True,
        "enable_skeleton_overlay": True,
    }
    
    # High-end profile (dedicated GPU)
    HIGH = {
        "name": "Performance",
        "camera_width": 1280,
        "camera_height": 720,
        "model_complexity": 1,
        "target_fps": 60,
        "process_every_n_frames": 1,
        "ui_update_fps": 30,
        "min_detection_confidence": 0.7,
        "min_tracking_confidence": 0.7,
        "enable_camera_preview": True,
        "enable_skeleton_overlay": True,
    }
    
    ALL_PROFILES = {"low": LOW, "medium": MEDIUM, "high": HIGH}


# ─── Gesture Thresholds ────────────────────────────────────────────────
# Distance thresholds are in normalized coordinates (0.0 to 1.0)
PINCH_THRESHOLD = 0.045           # Thumb-Index distance for left click
MIDDLE_PINCH_THRESHOLD = 0.045    # Thumb-Middle distance for right click
SCROLL_ACTIVATION_THRESHOLD = 0.005  # Minimum Y delta to trigger scroll
SCROLL_SPEED_MULTIPLIER = 60     # Scroll sensitivity
DRAG_HOLD_TIME = 0.3             # Seconds to hold pinch before drag starts
GESTURE_COOLDOWN = 0.35          # Seconds between same gesture triggers
DOUBLE_CLICK_WINDOW = 0.4        # Seconds window for double click detection
PALM_HOLD_TIME = 1.0             # Seconds to hold open palm for pause/resume
SWIPE_THRESHOLD = 0.12           # Minimum X delta for swipe detection
SWIPE_SPEED_THRESHOLD = 0.5      # Minimum speed for swipe (units/sec)

# ─── Cursor Mapping ────────────────────────────────────────────────────
EDGE_ZONE = 0.08                 # % of frame edges to ignore (active area mapping)
EDGE_ZONE_X = 0.10              # Horizontal edge zone (wider for 16:9 FOV)
EDGE_ZONE_Y = 0.06              # Vertical edge zone
DEFAULT_SENSITIVITY = 1.0        # Cursor sensitivity multiplier (0.1 – 3.0)
DEFAULT_SMOOTHING = 0.5          # Smoothing factor (0.0=none, 1.0=max)
CURSOR_DEAD_ZONE = 5             # Pixels — ignore movement smaller than this
PRE_AVERAGE_WINDOW = 3           # Number of raw landmark frames to average

# ─── One-Euro Filter Defaults ──────────────────────────────────────────
ONE_EURO_MIN_CUTOFF = 0.8        # Lower = more smoothing at rest, higher = less lag
ONE_EURO_BETA = 0.01             # Speed-adaptive: higher = reacts faster to motion
ONE_EURO_D_CUTOFF = 1.0          # Derivative smoothing cutoff

# ─── UI Color Palette ──────────────────────────────────────────────────
class Colors:
    """Futuristic dark theme color palette."""
    
    # Backgrounds
    BG_PRIMARY = "#0a0a12"
    BG_SECONDARY = "#11111b"
    BG_TERTIARY = "#161625"
    BG_SURFACE = "#1a1a2e"
    BG_CARD = "#1e1e32"
    BG_HOVER = "#252540"
    BG_INPUT = "#141422"
    
    # Accents
    ACCENT_PRIMARY = "#6c5ce7"       # Purple
    ACCENT_PRIMARY_LIGHT = "#a29bfe"
    ACCENT_SECONDARY = "#00cec9"     # Teal/Cyan
    ACCENT_SECONDARY_LIGHT = "#55efc4"
    ACCENT_GRADIENT_START = "#6c5ce7"
    ACCENT_GRADIENT_END = "#00cec9"
    
    # Status
    SUCCESS = "#00b894"
    WARNING = "#fdcb6e"
    ERROR = "#e17055"
    INFO = "#74b9ff"
    
    # Text
    TEXT_PRIMARY = "#e8e8f0"
    TEXT_SECONDARY = "#8888aa"
    TEXT_MUTED = "#555570"
    TEXT_ACCENT = "#a29bfe"
    
    # Borders
    BORDER = "rgba(255, 255, 255, 0.06)"
    BORDER_HOVER = "rgba(255, 255, 255, 0.12)"
    BORDER_ACCENT = "rgba(108, 92, 231, 0.4)"
    
    # Glass effect
    GLASS_BG = "rgba(26, 26, 46, 0.7)"
    GLASS_BORDER = "rgba(255, 255, 255, 0.08)"
    
    # Skeleton overlay
    SKELETON_LINE = "#6c5ce7"
    SKELETON_POINT = "#00cec9"
    SKELETON_ACTIVE = "#55efc4"
    

# ─── UI Dimensions ─────────────────────────────────────────────────────
WINDOW_MIN_WIDTH = 980
WINDOW_MIN_HEIGHT = 660
SIDEBAR_WIDTH = 220
SIDEBAR_COLLAPSED_WIDTH = 64
TITLE_BAR_HEIGHT = 44
BORDER_RADIUS = 14
CARD_BORDER_RADIUS = 16
BUTTON_BORDER_RADIUS = 10

# ─── Hotkey Defaults ────────────────────────────────────────────────────
DEFAULT_HOTKEYS = {
    "toggle_tracking": "ctrl+alt+g",
    "toggle_ui": "ctrl+alt+h",
    "calibrate": "ctrl+alt+c",
    "quit": "ctrl+alt+q",
}

# ─── Gesture Names ──────────────────────────────────────────────────────
class GestureType:
    """Enumeration of all recognized gestures."""
    NONE = "none"
    POINT = "point"
    PINCH = "pinch"
    DOUBLE_PINCH = "double_pinch"
    MIDDLE_PINCH = "middle_pinch"
    INDEX_CLICK = "index_click"
    THUMB_CLICK = "thumb_click"
    INDEX_THUMB_CLICK = "index_thumb_click"
    SCROLL_UP = "scroll_up"
    SCROLL_DOWN = "scroll_down"
    GRAB = "grab"
    OPEN_PALM = "open_palm"
    THUMBS_UP = "thumbs_up"
    THUMBS_DOWN = "thumbs_down"
    VICTORY = "victory"
    THREE_FINGERS = "three_fingers"
    SWIPE_LEFT = "swipe_left"
    SWIPE_RIGHT = "swipe_right"
    DRAG = "drag"
    CUSTOM = "custom"

# ─── Action Types ───────────────────────────────────────────────────────
class ActionType:
    """Types of actions gestures can trigger."""
    MOUSE_MOVE = "mouse_move"
    LEFT_CLICK = "left_click"
    RIGHT_CLICK = "right_click"
    DOUBLE_CLICK = "double_click"
    SCROLL = "scroll"
    DRAG_START = "drag_start"
    DRAG_END = "drag_end"
    VOLUME_UP = "volume_up"
    VOLUME_DOWN = "volume_down"
    MEDIA_PLAY_PAUSE = "media_play_pause"
    MEDIA_NEXT = "media_next"
    MEDIA_PREV = "media_prev"
    BRIGHTNESS_UP = "brightness_up"
    BRIGHTNESS_DOWN = "brightness_down"
    SCREENSHOT = "screenshot"
    TOGGLE_TRACKING = "toggle_tracking"
    KEYBOARD_SHORTCUT = "keyboard_shortcut"
    CUSTOM_MACRO = "custom_macro"
    DRAG = "drag"
