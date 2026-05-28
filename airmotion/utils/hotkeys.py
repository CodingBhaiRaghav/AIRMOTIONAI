"""
AirMotion AI — Global Hotkeys.

Uses *pynput* to register system-wide keyboard shortcuts so the user can
toggle tracking, quit the app, etc. without focusing the window.
"""

import logging
import threading
from typing import Callable, Dict

logger = logging.getLogger("airmotion.hotkeys")


def _parse_hotkey(hotkey_str: str):
    """Parse a hotkey string like ``"ctrl+alt+g"`` into a set of keys
    that pynput understands.

    Returns a frozenset of key objects suitable for comparison with
    pressed-keys sets.
    """
    from pynput.keyboard import Key, KeyCode

    parts = hotkey_str.lower().split("+")
    keys = set()
    for part in parts:
        part = part.strip()
        if part in ("ctrl", "control"):
            keys.add(Key.ctrl_l)
        elif part == "alt":
            keys.add(Key.alt_l)
        elif part == "shift":
            keys.add(Key.shift_l)
        elif part == "cmd" or part == "super" or part == "win":
            keys.add(Key.cmd)
        elif len(part) == 1:
            keys.add(KeyCode.from_char(part))
        else:
            # Try function keys, escape, etc.
            try:
                keys.add(getattr(Key, part))
            except AttributeError:
                keys.add(KeyCode.from_char(part[0]))
    return frozenset(keys)


class HotkeyManager:
    """Manages global hotkeys via pynput."""

    def __init__(self):
        self._hotkeys: Dict[frozenset, Callable] = {}
        self._pressed: set = set()
        self._listener = None
        self._running = False

    def register(self, hotkey: str, callback: Callable):
        """Register a hotkey string (e.g. ``"ctrl+alt+g"``) with a callback."""
        try:
            key_set = _parse_hotkey(hotkey)
            self._hotkeys[key_set] = callback
            logger.info(f"Registered hotkey: {hotkey}")
        except Exception as e:
            logger.warning(f"Failed to register hotkey '{hotkey}': {e}")

    def start(self):
        """Start listening for global key events."""
        if self._running:
            return
        try:
            from pynput.keyboard import Listener, Key, KeyCode

            def _normalize(key):
                """Normalize left/right modifier variants."""
                if key in (Key.ctrl_l, Key.ctrl_r):
                    return Key.ctrl_l
                if key in (Key.alt_l, Key.alt_r, Key.alt_gr):
                    return Key.alt_l
                if key in (Key.shift_l, Key.shift_r):
                    return Key.shift_l
                return key

            def _on_press(key):
                self._pressed.add(_normalize(key))
                # Check all registered hotkeys
                for combo, callback in self._hotkeys.items():
                    if combo.issubset(self._pressed):
                        try:
                            callback()
                        except Exception as e:
                            logger.warning(f"Hotkey callback error: {e}")

            def _on_release(key):
                self._pressed.discard(_normalize(key))

            self._listener = Listener(on_press=_on_press, on_release=_on_release)
            self._listener.daemon = True
            self._listener.start()
            self._running = True
            logger.info("Global hotkey listener started")
        except ImportError:
            logger.warning("pynput not available — global hotkeys disabled")
        except Exception as e:
            logger.warning(f"Could not start hotkey listener: {e}")

    def stop(self):
        """Stop the listener."""
        if self._listener and self._running:
            try:
                self._listener.stop()
            except Exception:
                pass
            self._running = False
            logger.info("Global hotkey listener stopped")
