"""
AirMotion AI — Screen Utils.

Maps normalized camera coordinates to screen coordinates with
proper sensitivity zoom, asymmetric edge zones for 16:9 FOV,
and cached screen metrics.  Uses the virtual desktop dimensions
(SM_CXVIRTUALSCREEN / SM_CYVIRTUALSCREEN) so multi-monitor setups
work correctly — matching what MouseController uses for SendInput.
"""

import ctypes
import logging

logger = logging.getLogger("airmotion.screen_utils")

# Cached screen dimensions — avoid expensive ctypes calls every frame
_screen_width: int = 0
_screen_height: int = 0
_screen_left: int = 0
_screen_top: int = 0


def _ensure_screen_metrics():
    """Lazily cache virtual-desktop dimensions. Called once, then reused."""
    global _screen_width, _screen_height, _screen_left, _screen_top
    if _screen_width == 0 or _screen_height == 0:
        try:
            SM_XVIRTUALSCREEN = 76
            SM_YVIRTUALSCREEN = 77
            SM_CXVIRTUALSCREEN = 78
            SM_CYVIRTUALSCREEN = 79
            _screen_left = ctypes.windll.user32.GetSystemMetrics(SM_XVIRTUALSCREEN)
            _screen_top = ctypes.windll.user32.GetSystemMetrics(SM_YVIRTUALSCREEN)
            _screen_width = ctypes.windll.user32.GetSystemMetrics(SM_CXVIRTUALSCREEN)
            _screen_height = ctypes.windll.user32.GetSystemMetrics(SM_CYVIRTUALSCREEN)
        except Exception:
            _screen_left = 0
            _screen_top = 0
            _screen_width = 1920
            _screen_height = 1080
        logger.info(f"Screen metrics cached: {_screen_width}x{_screen_height} "
                     f"(offset {_screen_left},{_screen_top})")


def refresh_screen_metrics():
    """Force refresh of cached screen metrics (e.g., after resolution change)."""
    global _screen_width, _screen_height
    _screen_width = 0
    _screen_height = 0
    _ensure_screen_metrics()


def get_screen_size():
    """Return cached (width, height) of the virtual desktop."""
    _ensure_screen_metrics()
    return _screen_width, _screen_height


def map_to_screen(norm_x, norm_y, sensitivity, edge_zone):
    """
    Map normalized camera coordinates (0..1) to screen pixel coordinates.

    Uses virtual-desktop dimensions so multi-monitor setups work correctly.

    Args:
        norm_x: Normalized X from MediaPipe (0.0 to 1.0)
        norm_y: Normalized Y from MediaPipe (0.0 to 1.0)
        sensitivity: Multiplier (1.0 = default, 2.0 = double speed)
        edge_zone: Base edge zone fraction (e.g., 0.08)
    """
    _ensure_screen_metrics()
    sw = _screen_width
    sh = _screen_height

    # Asymmetric edge zones for wider 16:9 camera FOV
    edge_x = edge_zone * 1.25   # ~10% horizontal dead edge
    edge_y = edge_zone * 0.75   # ~6% vertical dead edge

    # Map from edge-cropped camera space to 0..1
    x = (norm_x - edge_x) / max(0.01, 1.0 - 2 * edge_x)
    y = (norm_y - edge_y) / max(0.01, 1.0 - 2 * edge_y)

    # Apply sensitivity as zoom around center (0.5, 0.5)
    if sensitivity != 1.0 and sensitivity > 0.0:
        center = 0.5
        x = center + (x - center) * sensitivity
        y = center + (y - center) * sensitivity

    # Clamp to valid range
    x = max(0.0, min(1.0, x))
    y = max(0.0, min(1.0, y))

    # Convert to virtual-desktop pixel coords (may be negative on multi-monitor)
    px = int(x * sw) + _screen_left
    py = int(y * sh) + _screen_top
    return px, py
