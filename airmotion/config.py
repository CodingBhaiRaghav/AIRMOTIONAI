"""
AirMotion AI — Configuration Management.

Singleton configuration manager with JSON persistence,
auto-save, and default value fallbacks.
"""

import json
import os
import threading
import time
from typing import Any

from airmotion.constants import (
    APP_DATA_DIR, CONFIG_FILE,
    DEFAULT_SENSITIVITY, DEFAULT_SMOOTHING,
    ONE_EURO_MIN_CUTOFF, ONE_EURO_BETA, ONE_EURO_D_CUTOFF,
    PINCH_THRESHOLD, MIDDLE_PINCH_THRESHOLD,
    SCROLL_SPEED_MULTIPLIER, GESTURE_COOLDOWN,
    DEFAULT_HOTKEYS, EDGE_ZONE,
    GestureType, ActionType,
)


# Default configuration — every setting with its initial value
_DEFAULTS = {
    # ─── General ────────────────────────────────────────
    "first_run": True,
    "performance_profile": "medium",  # "low", "medium", "high", "auto"
    "auto_start": False,
    "minimize_to_tray": True,
    "start_minimized": False,
    "language": "en",
    
    # ─── Camera ─────────────────────────────────────────
    "camera_id": 0,
    "camera_width": 640,
    "camera_height": 360,
    "camera_flip": True,  # Mirror the camera (natural movement)
    
    # ─── Tracking ───────────────────────────────────────
    "tracking_enabled": True,
    "model_complexity": 0,  # 0=Lite (fastest), 1=Full
    "max_hands": 1,
    "min_detection_confidence": 0.7,
    "min_tracking_confidence": 0.6,
    
    # ─── Cursor ─────────────────────────────────────────
    "sensitivity": DEFAULT_SENSITIVITY,
    "sensitivity_high_mode": False,
    "smoothing": DEFAULT_SMOOTHING,
    "edge_zone": EDGE_ZONE,
    "cursor_dead_zone": 3,
    
    # ─── Smoothing Filter ───────────────────────────────
    "filter_type": "one_euro",  # "one_euro", "ema", "kalman"
    "one_euro_min_cutoff": ONE_EURO_MIN_CUTOFF,
    "one_euro_beta": ONE_EURO_BETA,
    "one_euro_d_cutoff": ONE_EURO_D_CUTOFF,
    
    # ─── Gestures ───────────────────────────────────────
    "pinch_threshold": PINCH_THRESHOLD,
    "middle_pinch_threshold": MIDDLE_PINCH_THRESHOLD,
    "scroll_speed": SCROLL_SPEED_MULTIPLIER,
    "gesture_cooldown": GESTURE_COOLDOWN,
    "enabled_gestures": {
        GestureType.POINT: True,
        GestureType.PINCH: True,
        GestureType.DOUBLE_PINCH: True,
        GestureType.MIDDLE_PINCH: True,
        GestureType.INDEX_CLICK: True,
        GestureType.THUMB_CLICK: True,
        GestureType.INDEX_THUMB_CLICK: True,
        GestureType.SCROLL_UP: True,
        GestureType.SCROLL_DOWN: True,
        GestureType.GRAB: True,
        GestureType.OPEN_PALM: True,
        GestureType.THUMBS_UP: True,
        GestureType.THUMBS_DOWN: True,
        GestureType.VICTORY: True,
        GestureType.THREE_FINGERS: False,
        GestureType.SWIPE_LEFT: True,
        GestureType.SWIPE_RIGHT: True,
        GestureType.DRAG: True,
    },
    
    # ─── Gesture → Action Mappings ──────────────────────
    "gesture_actions": {
        GestureType.PINCH: ActionType.LEFT_CLICK,
        GestureType.DOUBLE_PINCH: ActionType.RIGHT_CLICK,
        GestureType.MIDDLE_PINCH: ActionType.RIGHT_CLICK,
        GestureType.INDEX_CLICK: ActionType.LEFT_CLICK,
        GestureType.THUMB_CLICK: ActionType.RIGHT_CLICK,
        GestureType.INDEX_THUMB_CLICK: ActionType.DOUBLE_CLICK,
        GestureType.GRAB: ActionType.TOGGLE_TRACKING,
        GestureType.THUMBS_UP: ActionType.VOLUME_UP,
        GestureType.THUMBS_DOWN: ActionType.VOLUME_DOWN,
        GestureType.VICTORY: ActionType.SCREENSHOT,
        GestureType.SWIPE_LEFT: ActionType.MEDIA_PREV,
        GestureType.SWIPE_RIGHT: ActionType.MEDIA_NEXT,
        GestureType.DRAG: ActionType.DRAG,
    },
    
    # ─── UI ─────────────────────────────────────────────
    "show_camera_preview": True,
    "show_skeleton_overlay": True,
    "show_fps": True,
    "show_gesture_label": True,
    "window_width": 960,
    "window_height": 660,
    "window_x": -1,  # -1 = center
    "window_y": -1,
    "sidebar_collapsed": False,
    
    # ─── Audio ──────────────────────────────────────────
    "sound_effects": False,
    "voice_feedback": False,
    "sound_volume": 0.5,
    
    # ─── Hotkeys ────────────────────────────────────────
    "hotkeys": DEFAULT_HOTKEYS.copy(),
    
    # ─── Calibration ────────────────────────────────────
    "calibrated": False,
    "calibration_points": {},  # Stored calibration data
    
    # ─── Custom Gestures ────────────────────────────────
    "custom_gestures": [],

    # ─── Analytics ──────────────────────────────────────
    "total_gestures": 0,
    "total_session_time": 0,
    "gesture_history_enabled": True,
    "max_history_entries": 1000,

    # ─── Internal ───────────────────────────────────────
    "config_version": 2,  # bumped by migrations — never re-runs completed ones
}


class Config:
    """
    Singleton configuration manager.
    
    Thread-safe JSON-backed config with auto-save debouncing.
    
    Usage:
        config = Config.instance()
        val = config.get("sensitivity")
        config.set("sensitivity", 1.5)
    """
    
    _instance = None
    _lock = threading.Lock()
    
    @classmethod
    def instance(cls) -> "Config":
        """Get or create the singleton Config instance."""
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance
    
    def __init__(self):
        if Config._instance is not None:
            raise RuntimeError("Use Config.instance() instead of direct construction")
        
        self._data: dict = {}
        self._dirty = False
        self._save_timer = None
        self._save_lock = threading.Lock()
        self._callbacks: dict[str, list] = {}
        
        # Ensure app data directory exists
        os.makedirs(APP_DATA_DIR, exist_ok=True)
        
        # Load existing config or create defaults
        self._load()
    
    def _load(self):
        """Load config from disk, merging with defaults."""
        needs_save = False
        if os.path.exists(CONFIG_FILE):
            try:
                with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                # Deep merge: defaults as base, saved values override
                self._data = self._deep_merge(_DEFAULTS.copy(), saved)

                # Run version-guarded migrations (each runs exactly once)
                saved_version = self._data.get("config_version", 0)
                needs_save = self._run_migrations(saved_version)
                    
            except (json.JSONDecodeError, IOError) as e:
                print(f"[Config] Warning: Could not load config ({e}), using defaults")
                self._data = _DEFAULTS.copy()
        else:
            self._data = _DEFAULTS.copy()
            needs_save = True
            
        if needs_save:
            self._save_now()  # Create or update initial config file
    
    def _run_migrations(self, saved_version: int) -> bool:
        """Run one-time migrations. Returns True if anything changed."""
        changed = False

        if saved_version < 1:
            # v0 → v1: 4:3→16:9, better One-Euro defaults, larger dead-zone/edge
            if self._data.get("camera_width") == 640 and self._data.get("camera_height") == 480:
                self._data["camera_height"] = 360
                changed = True
            if self._data.get("one_euro_min_cutoff") == 0.1:
                self._data["one_euro_min_cutoff"] = 0.8
                changed = True
            if self._data.get("one_euro_beta") == 0.003:
                self._data["one_euro_beta"] = 0.01
                changed = True
            if self._data.get("cursor_dead_zone") == 3:
                self._data["cursor_dead_zone"] = 5
                changed = True
            if self._data.get("edge_zone") == 0.05:
                self._data["edge_zone"] = 0.08
                changed = True

        # Always keep version in sync with the defaults
        current_version = _DEFAULTS.get("config_version", 0)
        if saved_version < current_version:
            self._data["config_version"] = current_version
            changed = True

        return changed

    def _deep_merge(self, base: dict, override: dict) -> dict:
        """Recursively merge override into base."""
        result = base.copy()
        for key, value in override.items():
            if key in result and isinstance(result[key], dict) and isinstance(value, dict):
                result[key] = self._deep_merge(result[key], value)
            else:
                result[key] = value
        return result
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get a config value. Supports dotted paths like 'hotkeys.toggle_tracking'."""
        keys = key.split(".")
        value = self._data
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default if default is not None else _DEFAULTS.get(key)
        return value
    
    def set(self, key: str, value: Any, save: bool = True):
        """Set a config value and schedule auto-save."""
        keys = key.split(".")
        target = self._data
        for k in keys[:-1]:
            if k not in target:
                target[k] = {}
            target = target[k]
        
        old_value = target.get(keys[-1])
        target[keys[-1]] = value
        
        if save:
            self._schedule_save()
        
        # Notify listeners
        if old_value != value and key in self._callbacks:
            for cb in self._callbacks[key]:
                try:
                    cb(key, value, old_value)
                except Exception:
                    pass
    
    def on_change(self, key: str, callback):
        """Register a callback for when a config value changes.
        
        Callback signature: callback(key: str, new_value, old_value)
        """
        if key not in self._callbacks:
            self._callbacks[key] = []
        self._callbacks[key].append(callback)
    
    def get_all(self) -> dict:
        """Get a copy of the entire config dict."""
        return self._data.copy()
    
    def reset(self, key: str = None):
        """Reset a specific key (or all) to defaults."""
        if key is None:
            self._data = _DEFAULTS.copy()
        elif key in _DEFAULTS:
            self.set(key, _DEFAULTS[key])
        self._schedule_save()
    
    def _schedule_save(self):
        """Debounced save — waits 500ms before writing to avoid rapid disk I/O."""
        self._dirty = True
        with self._save_lock:
            if self._save_timer is not None:
                self._save_timer.cancel()
            self._save_timer = threading.Timer(0.5, self._save_now)
            self._save_timer.daemon = True
            self._save_timer.start()
    
    def _save_now(self):
        """Write config to disk immediately."""
        with self._save_lock:
            self._save_timer = None
        try:
            os.makedirs(APP_DATA_DIR, exist_ok=True)
            temp_file = CONFIG_FILE + ".tmp"
            with open(temp_file, "w", encoding="utf-8") as f:
                json.dump(self._data, f, indent=2, ensure_ascii=False)
            # Atomic rename (Windows: need to remove existing first)
            if os.path.exists(CONFIG_FILE):
                os.remove(CONFIG_FILE)
            os.rename(temp_file, CONFIG_FILE)
            self._dirty = False
        except IOError as e:
            print(f"[Config] Error saving config: {e}")
    
    def save(self):
        """Force immediate save."""
        self._save_now()
    
    def apply_performance_profile(self, profile_name: str):
        """Apply a performance profile (low/medium/high) to current config."""
        from airmotion.constants import PerformanceProfile
        profiles = PerformanceProfile.ALL_PROFILES
        if profile_name not in profiles:
            return
        
        profile = profiles[profile_name]
        self.set("performance_profile", profile_name, save=False)
        self.set("camera_width", profile["camera_width"], save=False)
        self.set("camera_height", profile["camera_height"], save=False)
        self.set("model_complexity", profile["model_complexity"], save=False)
        self.set("min_detection_confidence", profile["min_detection_confidence"], save=False)
        self.set("min_tracking_confidence", profile["min_tracking_confidence"], save=False)
        self.set("show_camera_preview", profile["enable_camera_preview"], save=False)
        self.set("show_skeleton_overlay", profile["enable_skeleton_overlay"], save=False)
        self._schedule_save()
