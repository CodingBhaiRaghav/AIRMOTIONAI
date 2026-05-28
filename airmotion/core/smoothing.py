"""
AirMotion AI — Cursor Smoothing Filters.

Implementations of One-Euro Filter, EMA, pre-averaging,
dead-zone, and coordinate interpolation for ultra-smooth,
low-latency cursor movement.
"""

import math
import time
import collections
from typing import Tuple, Optional, Any, List


class OneEuroFilter:
    """
    One Euro Filter: adaptive low-pass filter for noisy signals.
    Reduces jitter when still, minimizes lag during fast movements.
    """
    def __init__(self, t0: float, x0: float, dx0: float = 0.0, 
                 min_cutoff: float = 1.0, beta: float = 0.007, d_cutoff: float = 1.0):
        self.min_cutoff = float(min_cutoff)
        self.beta = float(beta)
        self.d_cutoff = float(d_cutoff)
        
        self.x_prev = float(x0)
        self.dx_prev = float(dx0)
        self.t_prev = float(t0)

    def _smoothing_factor(self, t_e: float, cutoff: float) -> float:
        r = 2 * math.pi * cutoff * t_e
        return r / (r + 1)

    def _exponential_smoothing(self, a: float, x: float, x_prev: float) -> float:
        return a * x + (1 - a) * x_prev

    def __call__(self, t: float, x: float) -> float:
        t_e = t - self.t_prev
        if t_e <= 0:
            return self.x_prev

        # Filter the derivative
        a_d = self._smoothing_factor(t_e, self.d_cutoff)
        dx = (x - self.x_prev) / t_e
        dx_hat = self._exponential_smoothing(a_d, dx, self.dx_prev)

        # Adaptive cutoff
        cutoff = self.min_cutoff + self.beta * abs(dx_hat)
        a = self._smoothing_factor(t_e, cutoff)
        x_hat = self._exponential_smoothing(a, x, self.x_prev)

        self.x_prev = x_hat
        self.dx_prev = dx_hat
        self.t_prev = t
        return x_hat


class EMAFilter:
    """Exponential Moving Average filter."""
    def __init__(self, alpha: float = 0.5):
        self.alpha = max(0.0, min(1.0, alpha))
        self.value = None
        
    def __call__(self, x: float) -> float:
        if self.value is None:
            self.value = x
        else:
            self.value = self.alpha * x + (1 - self.alpha) * self.value
        return self.value


class PreAverageBuffer:
    """
    Rolling average buffer that smooths raw landmark positions
    before they reach the main filter. This removes high-frequency
    noise that a single-sample filter can't handle cleanly.
    """
    def __init__(self, window_size: int = 3):
        self.window_size = max(1, window_size)
        self.buffer_x: collections.deque = collections.deque(maxlen=self.window_size)
        self.buffer_y: collections.deque = collections.deque(maxlen=self.window_size)
    
    def add(self, x: float, y: float) -> Tuple[float, float]:
        """Add a sample and return the weighted average."""
        self.buffer_x.append(x)
        self.buffer_y.append(y)
        
        if len(self.buffer_x) == 1:
            return x, y
        
        # Weighted average: recent samples get more weight
        # Weights: [1, 2, 3, ...] for a window of N
        n = len(self.buffer_x)
        weights = list(range(1, n + 1))
        total_weight = sum(weights)
        
        avg_x = sum(w * v for w, v in zip(weights, self.buffer_x)) / total_weight
        avg_y = sum(w * v for w, v in zip(weights, self.buffer_y)) / total_weight
        
        return avg_x, avg_y
    
    def reset(self):
        self.buffer_x.clear()
        self.buffer_y.clear()


class DeadZoneFilter:
    """
    Suppresses cursor movement below a pixel threshold.
    This eliminates the 'trembling' effect when trying to hold still.
    """
    def __init__(self, dead_zone_px: int = 5):
        self.dead_zone_px = dead_zone_px
        self.last_output_x: Optional[float] = None
        self.last_output_y: Optional[float] = None
    
    def apply(self, screen_x: float, screen_y: float) -> Tuple[float, float]:
        """Return the position, snapping to last output if within dead zone."""
        if self.last_output_x is None:
            self.last_output_x = screen_x
            self.last_output_y = screen_y
            return screen_x, screen_y
        
        dx = screen_x - self.last_output_x
        dy = screen_y - self.last_output_y
        dist = math.sqrt(dx * dx + dy * dy)
        
        if dist < self.dead_zone_px:
            # Stay at last position — suppress jitter
            return self.last_output_x, self.last_output_y
        
        self.last_output_x = screen_x
        self.last_output_y = screen_y
        return screen_x, screen_y
    
    def reset(self):
        self.last_output_x = None
        self.last_output_y = None


class CoordinateInterpolator:
    """
    When the cursor needs to jump a large distance, break it into
    smooth micro-steps to avoid visual teleporting. This stores
    a queue of intermediate positions to step through.
    """
    def __init__(self, max_step_px: float = 80.0):
        self.max_step_px = max_step_px
        self.last_x: Optional[float] = None
        self.last_y: Optional[float] = None
        self._pending: List[Tuple[float, float]] = []
    
    def interpolate(self, target_x: float, target_y: float) -> Tuple[float, float]:
        """
        Given a target position, return the next position to move to.
        If the jump is small, return target directly.
        If the jump is large, return an intermediate step.
        """
        if self.last_x is None:
            self.last_x = target_x
            self.last_y = target_y
            return target_x, target_y
        
        dx = target_x - self.last_x
        dy = target_y - self.last_y
        dist = math.sqrt(dx * dx + dy * dy)
        
        if dist <= self.max_step_px:
            # Small enough — go directly
            self.last_x = target_x
            self.last_y = target_y
            return target_x, target_y
        
        # Break into steps (usually 2-3 for normal usage)
        n_steps = min(4, max(2, int(math.ceil(dist / self.max_step_px))))
        # Move 60% of the way as a compromise between speed and smoothness
        ratio = min(1.0, self.max_step_px / dist) * 1.5
        ratio = min(ratio, 1.0)
        
        new_x = self.last_x + dx * ratio
        new_y = self.last_y + dy * ratio
        
        self.last_x = new_x
        self.last_y = new_y
        return new_x, new_y
    
    def reset(self):
        self.last_x = None
        self.last_y = None


class SmoothingPipeline:
    """
    Full smoothing pipeline: Pre-Average → One-Euro/EMA → Dead-Zone → Interpolation.
    """
    def __init__(self, filter_type: str = "one_euro", 
                 pre_average_window: int = 3, 
                 dead_zone_px: int = 5,
                 interpolation_step_px: float = 80.0,
                 **kwargs):
        self.filter_type = filter_type
        self.kwargs = kwargs
        self.filter_x = None
        self.filter_y = None
        
        # Pre-processing: rolling average to reduce raw noise
        self.pre_average = PreAverageBuffer(window_size=pre_average_window)
        
        # Post-processing: dead-zone and interpolation
        self.dead_zone = DeadZoneFilter(dead_zone_px=dead_zone_px)
        self.interpolator = CoordinateInterpolator(max_step_px=interpolation_step_px)
        
    @classmethod
    def from_config(cls, config: Any) -> "SmoothingPipeline":
        """Create pipeline based on app configuration."""
        filter_type = config.get("filter_type", "one_euro")
        
        # Import constants for defaults
        from airmotion.constants import PRE_AVERAGE_WINDOW, CURSOR_DEAD_ZONE
        
        pre_avg = config.get("pre_average_window", PRE_AVERAGE_WINDOW)
        dead_zone = config.get("cursor_dead_zone", CURSOR_DEAD_ZONE)
        
        if filter_type == "one_euro":
            kwargs = {
                "min_cutoff": config.get("one_euro_min_cutoff"),
                "beta": config.get("one_euro_beta"),
                "d_cutoff": config.get("one_euro_d_cutoff")
            }
        else:
            # Fallback for EMA
            smoothing = config.get("smoothing", 0.5)
            # Map 0-1 smoothing to 1.0-0.1 alpha (higher smoothing = lower alpha)
            kwargs = {"alpha": max(0.1, 1.0 - smoothing)}
            
        return cls(
            filter_type=filter_type,
            pre_average_window=pre_avg,
            dead_zone_px=dead_zone,
            **kwargs,
        )
        
    def _init_filters(self, x: float, y: float, t: float):
        if self.filter_type == "one_euro":
            self.filter_x = OneEuroFilter(t, x, **self.kwargs)
            self.filter_y = OneEuroFilter(t, y, **self.kwargs)
        else:
            self.filter_x = EMAFilter(**self.kwargs)
            self.filter_y = EMAFilter(**self.kwargs)
            
    def filter(self, x: float, y: float) -> Tuple[float, float]:
        """Apply full smoothing pipeline to raw normalized coordinates."""
        t = time.perf_counter()
        
        # Stage 1: Pre-averaging (reduces high-frequency noise)
        avg_x, avg_y = self.pre_average.add(x, y)
        
        # Stage 2: Main filter (One-Euro or EMA)
        if self.filter_x is None or self.filter_y is None:
            self._init_filters(avg_x, avg_y, t)
            return avg_x, avg_y
            
        if self.filter_type == "one_euro":
            smooth_x = self.filter_x(t, avg_x)
            smooth_y = self.filter_y(t, avg_y)
        else:
            smooth_x = self.filter_x(avg_x)
            smooth_y = self.filter_y(avg_y)
            
        return smooth_x, smooth_y
    
    def apply_screen_post_filters(self, screen_x: float, screen_y: float) -> Tuple[float, float]:
        """
        Apply dead-zone and interpolation AFTER screen mapping.
        Call this separately because dead-zone works in pixel space.
        """
        # Stage 3: Dead-zone (suppress sub-pixel jitter)
        dz_x, dz_y = self.dead_zone.apply(screen_x, screen_y)
        
        # Stage 4: Interpolation (smooth large jumps)
        final_x, final_y = self.interpolator.interpolate(dz_x, dz_y)
        
        return final_x, final_y
        
    def reset(self):
        """Reset all filters (e.g., when tracking is lost)."""
        self.filter_x = None
        self.filter_y = None
        self.pre_average.reset()
        self.dead_zone.reset()
        self.interpolator.reset()
