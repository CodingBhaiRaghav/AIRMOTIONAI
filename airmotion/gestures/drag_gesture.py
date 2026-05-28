"""
AirMotion AI — Drag gesture detector.

Pinch-and-hold for drag: if a thumb-index pinch is sustained for
``DRAG_HOLD_TIME`` seconds the system enters drag mode.  While
dragging the cursor follows the hand with the virtual mouse button
held down; releasing the pinch sends a drop (button-up) event.
"""

from __future__ import annotations

import time
from enum import Enum, auto

from airmotion.constants import (
    THUMB_TIP, INDEX_TIP,
    PINCH_THRESHOLD, DRAG_HOLD_TIME,
    GESTURE_COOLDOWN, GestureType,
)
from airmotion.gestures.base_gesture import (
    BaseGesture, FingerState, GestureResult,
)
from airmotion.config import Config


class _DragState(Enum):
    """Internal state machine for the drag detector."""
    IDLE = auto()
    PINCH_DETECTED = auto()   # Pinch detected, timer running
    HOLDING = auto()          # Timer elapsed — drag about to start
    DRAGGING = auto()         # Actively dragging (mouse button down)
    RELEASED = auto()         # Pinch released — mouse button up


class DragGesture(BaseGesture):
    """Pinch-and-hold drag detector.

    State machine::

        IDLE ─► PINCH_DETECTED ─► HOLDING ─► DRAGGING ─► RELEASED ─► IDLE
                       │                                      │
                       ▼ (released early)                     ▼
                      IDLE                                   IDLE

    Metadata includes ``{'state': 'start' | 'move' | 'end'}`` so the
    action executor knows whether to press, hold, or release the virtual
    mouse button.
    """

    name = "Drag"
    gesture_type = GestureType.DRAG

    def __init__(self, cooldown: float = GESTURE_COOLDOWN) -> None:
        super().__init__()
        self.cooldown = cooldown
        self._state: _DragState = _DragState.IDLE
        self._pinch_start_time: float = 0.0

    def detect(self, landmarks, finger_states: FingerState) -> GestureResult:
        """Evaluate pinch-hold drag for the current frame."""
        pinch_thresh = Config.instance().get("pinch_threshold", PINCH_THRESHOLD)
        distance = FingerState.get_distance(landmarks[THUMB_TIP], landmarks[INDEX_TIP])
        is_pinching = distance < pinch_thresh
        self.confidence = max(0.0, min(1.0, 1.0 - (distance / pinch_thresh)))

        triggered = False
        drag_meta_state = "idle"
        now = time.monotonic()

        # ── State machine ────────────────────────────────────────────

        if self._state == _DragState.IDLE:
            if is_pinching:
                self._state = _DragState.PINCH_DETECTED
                self._pinch_start_time = now

        elif self._state == _DragState.PINCH_DETECTED:
            if not is_pinching:
                # Released too early — was a click, not a drag
                self._state = _DragState.IDLE
            elif (now - self._pinch_start_time) >= DRAG_HOLD_TIME:
                # Held long enough — transition to drag
                self._state = _DragState.HOLDING

        elif self._state == _DragState.HOLDING:
            # Fire the drag-start event exactly once
            self._state = _DragState.DRAGGING
            triggered = True
            drag_meta_state = "start"
            self.is_active = True
            self.last_trigger_time = now

        elif self._state == _DragState.DRAGGING:
            if is_pinching:
                # Still dragging — cursor follows hand
                drag_meta_state = "move"
                triggered = True  # continuous event while dragging
            else:
                # Released — drop
                self._state = _DragState.RELEASED
                drag_meta_state = "end"
                triggered = True

        elif self._state == _DragState.RELEASED:
            self.is_active = False
            self._state = _DragState.IDLE
            drag_meta_state = "idle"

        return GestureResult(
            gesture_type=self.gesture_type,
            confidence=self.confidence,
            is_triggered=triggered,
            metadata={
                "state": drag_meta_state,
                "distance": distance,
                "hold_duration": (now - self._pinch_start_time)
                if self._pinch_start_time > 0 else 0.0,
            },
        )

    def reset(self) -> None:
        super().reset()
        self._state = _DragState.IDLE
        self._pinch_start_time = 0.0
