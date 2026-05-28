"""
AirMotion AI — Base Gesture Components.

Defines the base classes and helper utilities for gesture detection.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Dict, Any, List
import math
import time

from airmotion.constants import GestureType


# ─── Module-level geometry helpers ─────────────────────────────────────

def get_distance(lm1, lm2) -> float:
    """Euclidean distance between two landmarks in normalized coords."""
    return math.sqrt((lm1.x - lm2.x) ** 2 + (lm1.y - lm2.y) ** 2)


def get_angle(lm1, lm2, lm3) -> float:
    """Angle (in degrees) at *lm2* formed by the vectors lm2→lm1 and lm2→lm3."""
    ax, ay = lm1.x - lm2.x, lm1.y - lm2.y
    bx, by = lm3.x - lm2.x, lm3.y - lm2.y
    dot = ax * bx + ay * by
    mag_a = math.sqrt(ax * ax + ay * ay) + 1e-6
    mag_b = math.sqrt(bx * bx + by * by) + 1e-6
    cos_angle = max(-1.0, min(1.0, dot / (mag_a * mag_b)))
    return math.degrees(math.acos(cos_angle))

@dataclass
class GestureResult:
    """Result of a gesture detection check."""
    gesture_type: str
    confidence: float
    is_triggered: bool
    metadata: Dict[str, Any] = field(default_factory=dict)
    
@dataclass
class GestureEvent:
    """An emitted gesture event."""
    gesture_type: str
    confidence: float
    timestamp: float
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def is_triggered(self) -> bool:
        return self.gesture_type != GestureType.NONE

class FingerState:
    """Helper to determine finger states (extended or curled).

    Instances act like a dict (``fs['thumb']``) **and** like an object
    (``fs.thumb``) so that all gesture detectors can use whichever style
    they prefer.  ``get_states()`` returns a ``FingerState`` instance
    instead of a plain dict.
    """

    _KEYS = ('thumb', 'index', 'middle', 'ring', 'pinky')

    def __init__(self, data: Dict[str, bool]):
        self._data = data

    # ── dict-like access ─────────────────────────────────────────────
    def __getitem__(self, key):
        return self._data[key]

    def __contains__(self, key):
        return key in self._data

    def __iter__(self):
        return iter(self._data)

    def __len__(self):
        return len(self._data)

    def get(self, key, default=None):
        return self._data.get(key, default)

    # ── attribute access (fs.thumb, fs.index, …) ─────────────────────
    def __getattr__(self, name):
        # Avoid recursion on internal attributes
        if name.startswith('_') or name in ('get_states', 'count_up', 'get_distance',
                                              'count_fingers_up', 'matches_pattern', 'as_dict'):
            raise AttributeError(name)
        try:
            return self._data[name]
        except KeyError:
            raise AttributeError(f"FingerState has no attribute '{name}'")

    # ── convenience methods ──────────────────────────────────────────
    def count_fingers_up(self) -> int:
        """Return the number of extended fingers."""
        return sum(1 for v in self._data.values() if v)

    def matches_pattern(self, pattern: Dict[str, bool]) -> bool:
        """Return True if every key in *pattern* matches this state."""
        return all(self._data.get(k) == v for k, v in pattern.items())

    def as_dict(self) -> Dict[str, bool]:
        """Return a plain copy of the finger-state dictionary."""
        return self._data.copy()

    # ── static factory ───────────────────────────────────────────────
    @staticmethod
    def get_states(landmarks) -> "FingerState":
        """Return a ``FingerState`` for the given 21 landmarks."""
        if not landmarks or len(landmarks) < 21:
            return FingerState({'thumb': False, 'index': False, 'middle': False,
                                'ring': False, 'pinky': False})

        thumb_extended = (
            get_distance(landmarks[2], landmarks[4])
            > get_distance(landmarks[1], landmarks[2]) * 1.5
        )
        index_extended = landmarks[8].y < landmarks[6].y
        middle_extended = landmarks[12].y < landmarks[10].y
        ring_extended = landmarks[16].y < landmarks[14].y
        pinky_extended = landmarks[20].y < landmarks[18].y

        return FingerState({
            'thumb': thumb_extended,
            'index': index_extended,
            'middle': middle_extended,
            'ring': ring_extended,
            'pinky': pinky_extended,
        })

    @staticmethod
    def count_up(states) -> int:
        """Count extended fingers from either a FingerState or a dict."""
        if isinstance(states, FingerState):
            return states.count_fingers_up()
        return sum(1 for v in states.values() if v)

    @staticmethod
    def get_distance(lm1, lm2) -> float:
        """Euclidean distance between two landmarks in normalized coords."""
        return get_distance(lm1, lm2)

class BaseGesture(ABC):
    """Abstract base class for all gestures."""

    name: str = "Unknown"
    gesture_type: str = GestureType.NONE

    def __init__(self, name: str = None, gesture_type: str = None, cooldown: float = None):
        if name is not None:
            self.name = name
        if gesture_type is not None:
            self.gesture_type = gesture_type
        self.confidence = 0.0
        self.is_active = False
        self.last_trigger_time = 0.0
        self._default_cooldown = cooldown if cooldown is not None else 0.35
        self.cooldown = self._default_cooldown
        self.enabled: bool = True

    def _check_cooldown(self) -> bool:
        """Return True if enough time has passed since the last trigger.
        Reads cooldown from config on every call for runtime tunability."""
        from airmotion.config import Config
        try:
            cd = Config.instance().get("gesture_cooldown", self._default_cooldown)
        except Exception:
            cd = self._default_cooldown
        return (time.time() - self.last_trigger_time) > cd

    # ── cooldown helpers (used by media/system/custom gestures) ──────
    def _mark_triggered(self) -> None:
        """Record the current time as the last trigger moment."""
        self.last_trigger_time = time.time()

    def can_trigger(self) -> bool:
        """Check if gesture cooldown has elapsed."""
        from airmotion.config import Config
        try:
            cd = Config.instance().get("gesture_cooldown", self._default_cooldown)
        except Exception:
            cd = self._default_cooldown
        return (time.time() - self.last_trigger_time) > cd

    def trigger(self, confidence: float, metadata: Dict[str, Any] = None) -> GestureResult:
        """Helper to create a triggered result and update state."""
        self._mark_triggered()
        self.is_active = True
        return GestureResult(
            gesture_type=self.gesture_type,
            confidence=confidence,
            is_triggered=True,
            metadata=metadata or {}
        )

    def no_trigger(self) -> GestureResult:
        """Helper for when gesture is not detected."""
        self.is_active = False
        return GestureResult(
            gesture_type=GestureType.NONE,
            confidence=0.0,
            is_triggered=False
        )

    @abstractmethod
    def detect(self, landmarks: List[Any], finger_states) -> GestureResult:
        """Process landmarks and return detection result."""
        pass

    def reset(self):
        """Reset internal state."""
        self.is_active = False
        self.confidence = 0.0
