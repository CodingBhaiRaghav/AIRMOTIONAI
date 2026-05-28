"""
AirMotion AI — Gesture Recognizer.

Coordinates all gesture detectors and manages priority/debouncing.
"""

import time
import logging
from typing import List, Optional, Any

from airmotion.config import Config
from airmotion.constants import GestureType
from airmotion.gestures.base_gesture import FingerState, GestureEvent
from airmotion.gestures.click_gestures import (
    PinchGesture, MiddlePinchGesture,
    IndexClickGesture, ThumbClickGesture, IndexThumbClickGesture
)
from airmotion.gestures.scroll_gestures import ScrollGesture
from airmotion.gestures.drag_gesture import DragGesture
from airmotion.gestures.media_gestures import (
    ThumbsUpGesture, ThumbsDownGesture, SwipeGesture,
)
from airmotion.gestures.system_gestures import (
    GrabGesture, OpenPalmGesture, VictoryGesture, ThreeFingerGesture,
)

logger = logging.getLogger("airmotion.gesture_recognizer")

class GestureRecognizer:
    """Manages all gesture detectors and emits events."""

    def __init__(self):
        self.config = Config.instance()

        # Instantiate all detectors — order = priority (first match wins)
        self.detectors = [
            # Drag must be first (stateful, consumes pinch)
            DragGesture(),
            # Click gestures
            PinchGesture(),
            MiddlePinchGesture(),
            IndexClickGesture(),
            ThumbClickGesture(),
            IndexThumbClickGesture(),
            # Scroll
            ScrollGesture(),
            # Media gestures
            ThumbsUpGesture(),
            ThumbsDownGesture(),
            SwipeGesture(),
            # System gestures
            GrabGesture(),
            OpenPalmGesture(),
            VictoryGesture(),
            ThreeFingerGesture(),
        ]

    def recognize(self, landmarks: List[Any]) -> Optional[GestureEvent]:
        """Process landmarks and return the highest-priority recognized gesture."""
        if not landmarks:
            return None

        finger_states = FingerState.get_states(landmarks)

        best_result = None

        # Check all enabled detectors
        enabled_gestures = self.config.get("enabled_gestures", {})

        for detector in self.detectors:
            # Check if this type of gesture is enabled (or dynamic types like scroll)
            if detector.gesture_type in enabled_gestures and not enabled_gestures[detector.gesture_type]:
                continue

            res = detector.detect(landmarks, finger_states)

            if res.is_triggered:
                best_result = res
                break

        if best_result:
            return GestureEvent(
                gesture_type=best_result.gesture_type,
                confidence=best_result.confidence,
                timestamp=time.time(),
                metadata=best_result.metadata
            )

        # If no specific gesture, determine if pointing or none
        if finger_states['index'] and not finger_states['middle'] and not finger_states['ring']:
            return GestureEvent(GestureType.POINT, 1.0, time.time())

        return GestureEvent(GestureType.NONE, 1.0, time.time())

    def reset(self):
        """Reset all detectors."""
        for d in self.detectors:
            d.reset()
