"""
AirMotion AI — Action Dispatcher.

Executes system actions based on detected gestures.
"""

import logging
import subprocess
import threading
from typing import Any

from airmotion.constants import ActionType, GestureType
from airmotion.config import Config
from airmotion.core.mouse_controller import MouseController

logger = logging.getLogger("airmotion.action_dispatcher")


def _run_async(cmd_func):
    """Fire-and-forget a callable on a daemon thread."""
    t = threading.Thread(target=cmd_func, daemon=True)
    t.start()


class ActionDispatcher:
    """Dispatches recognized gestures to system actions."""

    def __init__(self, mouse_controller: MouseController):
        self.mouse = mouse_controller
        self.config = Config.instance()

    def dispatch(self, gesture_event: Any, screen_x: int, screen_y: int):
        """Execute the action mapped to the gesture."""
        if not gesture_event or not gesture_event.is_triggered:
            return

        gtype = gesture_event.gesture_type

        # Get configured action mapping
        mappings = self.config.get("gesture_actions", {})
        action = mappings.get(gtype)

        if not action:
            return

        logger.debug(f"Dispatching action {action} for gesture {gtype}")

        # Snap mouse to target before performing click/drag actions to prevent stale clicks
        if action in (ActionType.LEFT_CLICK, ActionType.RIGHT_CLICK, ActionType.DOUBLE_CLICK,
                      ActionType.DRAG_START, ActionType.DRAG):
            self.mouse.move_to(screen_x, screen_y, snap=True)

        if action == ActionType.LEFT_CLICK:
            self.mouse.left_click()
        elif action == ActionType.RIGHT_CLICK:
            self.mouse.right_click()
        elif action == ActionType.DOUBLE_CLICK:
            self.mouse.double_click()
        elif action == ActionType.SCROLL:
            amount = gesture_event.metadata.get("scroll_amount", 0)
            if amount != 0:
                self.mouse.scroll(amount)
        elif action == ActionType.DRAG_START:
            self.mouse.left_down()
        elif action == ActionType.DRAG_END:
            self.mouse.left_up()
        elif action == ActionType.DRAG:
            state = gesture_event.metadata.get("state")
            if state == "start":
                self.mouse.left_down()
            elif state == "end":
                self.mouse.left_up()
        elif action == ActionType.TOGGLE_TRACKING:
            current = self.config.get("tracking_enabled")
            self.config.set("tracking_enabled", not current)
            logger.info(f"Tracking {'enabled' if not current else 'disabled'}")

        # ── Volume ───────────────────────────────────────────────────
        elif action == ActionType.VOLUME_UP:
            _run_async(self._volume_up)
        elif action == ActionType.VOLUME_DOWN:
            _run_async(self._volume_down)

        # ── Media ────────────────────────────────────────────────────
        elif action == ActionType.MEDIA_PLAY_PAUSE:
            _run_async(self._media_play_pause)
        elif action == ActionType.MEDIA_NEXT:
            _run_async(self._media_next)
        elif action == ActionType.MEDIA_PREV:
            _run_async(self._media_prev)

        # ── Brightness ───────────────────────────────────────────────
        elif action == ActionType.BRIGHTNESS_UP:
            _run_async(self._brightness_up)
        elif action == ActionType.BRIGHTNESS_DOWN:
            _run_async(self._brightness_down)

        # ── Screenshot ───────────────────────────────────────────────
        elif action == ActionType.SCREENSHOT:
            _run_async(self._screenshot)

        else:
            logger.debug(f"No handler for action {action}")

    # ── Volume helpers ───────────────────────────────────────────────
    @staticmethod
    def _volume_up():
        try:
            from airmotion.utils.audio import step_volume
            step_volume(1)
        except Exception as e:
            logger.warning(f"Volume up failed: {e}")

    @staticmethod
    def _volume_down():
        try:
            from airmotion.utils.audio import step_volume
            step_volume(-1)
        except Exception as e:
            logger.warning(f"Volume down failed: {e}")

    # ── Media helpers (via Win32 virtual keys) ───────────────────────
    @staticmethod
    def _media_play_pause():
        try:
            from airmotion.utils.audio import _send_vk
            _send_vk(0xB3)  # VK_MEDIA_PLAY_PAUSE
        except Exception as e:
            logger.warning(f"Media play/pause failed: {e}")

    @staticmethod
    def _media_next():
        try:
            from airmotion.utils.audio import _send_vk
            _send_vk(0xB0)  # VK_MEDIA_NEXT_TRACK
        except Exception as e:
            logger.warning(f"Media next failed: {e}")

    @staticmethod
    def _media_prev():
        try:
            from airmotion.utils.audio import _send_vk
            _send_vk(0xB1)  # VK_MEDIA_PREV_TRACK
        except Exception as e:
            logger.warning(f"Media prev failed: {e}")

    # ── Brightness helpers ───────────────────────────────────────────
    @staticmethod
    def _brightness_up():
        try:
            import screen_brightness_control as sbc
            current = sbc.get_brightness()[0]
            sbc.set_brightness(min(100, current + 5))
        except Exception as e:
            logger.debug(f"Brightness up failed (library may not be installed): {e}")

    @staticmethod
    def _brightness_down():
        try:
            import screen_brightness_control as sbc
            current = sbc.get_brightness()[0]
            sbc.set_brightness(max(0, current - 5))
        except Exception as e:
            logger.debug(f"Brightness down failed (library may not be installed): {e}")

    # ── Screenshot ───────────────────────────────────────────────────
    @staticmethod
    def _screenshot():
        try:
            import os
            from datetime import datetime
            screenshots_dir = os.path.join(os.environ.get("USERPROFILE", ""), "Pictures", "AirMotion")
            os.makedirs(screenshots_dir, exist_ok=True)
            filename = datetime.now().strftime("screenshot_%Y%m%d_%H%M%S.png")
            filepath = os.path.join(screenshots_dir, filename)
            # Use Win32 screenshot via PowerShell (no extra dependency)
            ps_cmd = (
                f"Add-Type -AssemblyName System.Windows.Forms; "
                f"$bmp = New-Object System.Drawing.Bitmap("
                f"[System.Windows.Forms.Screen]::PrimaryScreen.Bounds.Width, "
                f"[System.Windows.Forms.Screen]::PrimaryScreen.Bounds.Height); "
                f"$g = [System.Drawing.Graphics]::FromImage($bmp); "
                f"$g.CopyFromScreen(0, 0, 0, 0, $bmp.Size); "
                f"$bmp.Save('{filepath.replace(chr(39), chr(39)+chr(39))}'); "
                f"$g.Dispose(); $bmp.Dispose()"
            )
            subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd],
                           capture_output=True, timeout=10)
            logger.info(f"Screenshot saved: {filepath}")
        except Exception as e:
            logger.warning(f"Screenshot failed: {e}")
