"""
AirMotion AI — Performance Monitor.

Tracks FPS, component timings, and system capability.
"""

import time
import collections
from typing import Dict, Any

class PerformanceMonitor:
    """Tracks and calculates FPS and timing metrics."""
    
    def __init__(self, history_size: int = 30):
        self.history_size = history_size
        self.frame_times = collections.deque(maxlen=history_size)
        
        self._frame_start_time = 0.0
        self._stage_starts = {}
        
        # Timing breakdowns
        self.timings = {
            "capture": 0.0,
            "inference": 0.0,
            "smoothing": 0.0,
            "gesture": 0.0,
            "dispatch": 0.0
        }
        
        self.fps = 0.0
        
    def frame_start(self):
        """Mark start of a new frame."""
        self._frame_start_time = time.perf_counter()
        
    def stage_start(self, name: str):
        """Mark start of a processing stage."""
        self._stage_starts[name] = time.perf_counter()
        
    def stage_end(self, name: str):
        """Mark end of a processing stage."""
        if name in self._stage_starts:
            duration = time.perf_counter() - self._stage_starts[name]
            # Simple moving average for stage times
            self.timings[name] = self.timings[name] * 0.9 + duration * 0.1
            
    def frame_end(self):
        """Mark end of frame and calculate FPS."""
        now = time.perf_counter()
        if self._frame_start_time > 0:
            frame_time = now - self._frame_start_time
            self.frame_times.append(frame_time)
            
            if len(self.frame_times) > 0:
                avg_frame_time = sum(self.frame_times) / len(self.frame_times)
                if avg_frame_time > 0:
                    self.fps = 1.0 / avg_frame_time
                    
    def get_fps(self) -> float:
        """Get current calculated FPS."""
        return self.fps
        
    def get_stats(self) -> Dict[str, Any]:
        """Get all performance stats."""
        return {
            "fps": round(self.fps, 1),
            "latency_ms": round(sum(self.timings.values()) * 1000, 1),
            "capture_ms": round(self.timings["capture"] * 1000, 1),
            "inference_ms": round(self.timings["inference"] * 1000, 1),
            "total_ms": round(sum(self.timings.values()) * 1000, 1)
        }
