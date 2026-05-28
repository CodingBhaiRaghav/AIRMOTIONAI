"""
AirMotion AI — Mouse Controller.

Ultra-low latency mouse control using Win32 API via ctypes.
Bypasses Python wrapper overhead (like pyautogui/pynput) for max performance.
Includes decoupled 60Hz cursor interpolation for buttery-smooth movement.
"""

import sys
import ctypes
import threading
import time
import math
from typing import Tuple, Optional

# Constants for ctypes SendInput
INPUT_MOUSE = 0
MOUSEEVENTF_MOVE = 0x0001
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010
MOUSEEVENTF_WHEEL = 0x0800
MOUSEEVENTF_ABSOLUTE = 0x8000
WHEEL_DELTA = 120

# Ctypes structures
class MOUSEINPUT(ctypes.Structure):
    _fields_ = [("dx", ctypes.c_long),
                ("dy", ctypes.c_long),
                ("mouseData", ctypes.c_ulong),
                ("dwFlags", ctypes.c_ulong),
                ("time", ctypes.c_ulong),
                ("dwExtraInfo", ctypes.POINTER(ctypes.c_ulong))]

class INPUT_I(ctypes.Union):
    _fields_ = [("mi", MOUSEINPUT)]

class INPUT(ctypes.Structure):
    _fields_ = [("type", ctypes.c_ulong),
                ("ii", INPUT_I)]

class POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long),
                ("y", ctypes.c_long)]

class MouseController:
    """Provides low-latency access to the mouse via Win32 API."""
    
    def __init__(self):
        self.is_windows = sys.platform == 'win32'
        self.current_x = 0
        self.current_y = 0
        
        # 60Hz Interpolator thread state
        self._target_x: Optional[int] = None
        self._target_y: Optional[int] = None
        self._interp_thread: Optional[threading.Thread] = None
        self._interp_lock = threading.Lock()
        self._stop_event = threading.Event()
        
        if self.is_windows:
            self.user32 = ctypes.windll.user32
            # Update screen dimensions
            self._update_metrics()
            # Start interpolation thread
            self._start_interpolator()
            
    def _update_metrics(self):
        """Update virtual screen dimensions for multi-monitor support."""
        if not self.is_windows:
            return
        # SM_CXVIRTUALSCREEN (78), SM_CYVIRTUALSCREEN (79)
        self.screen_width = self.user32.GetSystemMetrics(78)
        self.screen_height = self.user32.GetSystemMetrics(79)
        if self.screen_width == 0:
            # Fallback to primary monitor
            self.screen_width = self.user32.GetSystemMetrics(0)
            self.screen_height = self.user32.GetSystemMetrics(1)

    def _send_input(self, inputs):
        """Wrapper around SendInput."""
        if not self.is_windows:
            return
        n = len(inputs)
        arr = (INPUT * n)(*inputs)
        self.user32.SendInput(n, arr, ctypes.sizeof(INPUT))

    def move_to(self, x: int, y: int, snap: bool = False):
        """
        Move cursor to absolute screen coordinates.
        Uses 60Hz interpolator by default for smoothness, unless snap is True.
        """
        if not self.is_windows:
            self.current_x = x
            self.current_y = y
            return
            
        if snap:
            with self._interp_lock:
                self._target_x = x
                self._target_y = y
            self._move_physical(x, y)
        else:
            with self._interp_lock:
                self._target_x = x
                self._target_y = y

    def _move_physical(self, x: int, y: int):
        """Send absolute move event to physical mouse."""
        self.current_x = x
        self.current_y = y
        
        # Absolute coordinates are mapped 0..65535
        abs_x = int(x * 65535 / max(1, self.screen_width))
        abs_y = int(y * 65535 / max(1, self.screen_height))
        
        # Clamp
        abs_x = max(0, min(65535, abs_x))
        abs_y = max(0, min(65535, abs_y))
        
        mi = MOUSEINPUT(abs_x, abs_y, 0, MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE, 0, None)
        self._send_input([INPUT(INPUT_MOUSE, INPUT_I(mi=mi))])

    def left_click(self):
        """Perform a full left click (down + up)."""
        if not self.is_windows: return
        down = MOUSEINPUT(0, 0, 0, MOUSEEVENTF_LEFTDOWN, 0, None)
        up = MOUSEINPUT(0, 0, 0, MOUSEEVENTF_LEFTUP, 0, None)
        self._send_input([
            INPUT(INPUT_MOUSE, INPUT_I(mi=down)),
            INPUT(INPUT_MOUSE, INPUT_I(mi=up))
        ])

    def right_click(self):
        """Perform a full right click."""
        if not self.is_windows: return
        down = MOUSEINPUT(0, 0, 0, MOUSEEVENTF_RIGHTDOWN, 0, None)
        up = MOUSEINPUT(0, 0, 0, MOUSEEVENTF_RIGHTUP, 0, None)
        self._send_input([
            INPUT(INPUT_MOUSE, INPUT_I(mi=down)),
            INPUT(INPUT_MOUSE, INPUT_I(mi=up))
        ])

    def double_click(self):
        """Perform a double left click."""
        self.left_click()
        self.left_click()

    def left_down(self):
        """Press left button (for drag)."""
        if not self.is_windows: return
        down = MOUSEINPUT(0, 0, 0, MOUSEEVENTF_LEFTDOWN, 0, None)
        self._send_input([INPUT(INPUT_MOUSE, INPUT_I(mi=down))])

    def left_up(self):
        """Release left button (end drag)."""
        if not self.is_windows: return
        up = MOUSEINPUT(0, 0, 0, MOUSEEVENTF_LEFTUP, 0, None)
        self._send_input([INPUT(INPUT_MOUSE, INPUT_I(mi=up))])

    def scroll(self, amount: float):
        """Scroll wheel. Positive = up, negative = down."""
        if not self.is_windows: return
        scroll_val = int(amount * WHEEL_DELTA)
        mi = MOUSEINPUT(0, 0, scroll_val, MOUSEEVENTF_WHEEL, 0, None)
        self._send_input([INPUT(INPUT_MOUSE, INPUT_I(mi=mi))])

    def get_position(self) -> Tuple[int, int]:
        """Return cached position."""
        return self.current_x, self.current_y

    def get_actual_position(self) -> Tuple[int, int]:
        """Query physical OS cursor position."""
        if not self.is_windows:
            return self.current_x, self.current_y
        pt = POINT()
        self.user32.GetCursorPos(ctypes.byref(pt))
        return pt.x, pt.y

    def reset(self):
        """Clear target coordinates when tracking is lost."""
        with self._interp_lock:
            self._target_x = None
            self._target_y = None

    def _start_interpolator(self):
        """Start the 60Hz cursor interpolation thread."""
        self._stop_event.clear()
        self._interp_thread = threading.Thread(
            target=self._interpolator_loop, 
            daemon=True, 
            name="CursorInterpolator"
        )
        self._interp_thread.start()

    def _interpolator_loop(self):
        """60Hz loop to interpolate cursor towards target position."""
        while not self._stop_event.is_set():
            start_time = time.perf_counter()
            
            with self._interp_lock:
                tx = self._target_x
                ty = self._target_y
                
            if tx is not None and ty is not None:
                cx, cy = self.get_actual_position()
                
                dx = tx - cx
                dy = ty - cy
                dist = math.sqrt(dx*dx + dy*dy)
                
                if dist > 0.5:
                    # Adaptive factor:
                    # Slow movements get more smoothing (factor = 0.25)
                    # Fast movements respond instantly (factor up to 0.6)
                    factor = 0.25 + min(0.35, dist / 150.0)
                    
                    if dist < 1.5:
                        # Snap when very close to avoid sub-pixel jitter/drifting
                        next_x = tx
                        next_y = ty
                    else:
                        next_x = cx + dx * factor
                        next_y = cy + dy * factor
                        
                    self._move_physical(int(next_x), int(next_y))
                    
            # Target 60Hz (16.6ms intervals)
            elapsed = time.perf_counter() - start_time
            sleep_time = max(0.001, 0.0166 - elapsed)
            time.sleep(sleep_time)

    def stop_interpolator(self):
        """Stop the 60Hz cursor interpolation thread."""
        self._stop_event.set()
        if self._interp_thread and self._interp_thread.is_alive():
            self._interp_thread.join(timeout=1.0)
