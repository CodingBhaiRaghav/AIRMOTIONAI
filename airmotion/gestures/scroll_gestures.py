"""
AirMotion AI — Scroll Gestures.

Detects two-finger scrolling. Reads thresholds from Config.
"""

from typing import List, Dict, Any
from airmotion.gestures.base_gesture import BaseGesture, GestureResult, FingerState
from airmotion.constants import (
    GestureType, SCROLL_ACTIVATION_THRESHOLD, SCROLL_SPEED_MULTIPLIER,
)
from airmotion.config import Config


class ScrollGesture(BaseGesture):
    """Two-finger vertical scroll."""

    name = "Two-Finger Scroll"
    gesture_type = GestureType.SCROLL_DOWN  # Dynamic based on direction

    def __init__(self):
        super().__init__()
        self.prev_y = None
        self.cooldown = 0.05  # Fast cooldown for smooth scrolling

    def detect(self, landmarks: List[Any], finger_states: FingerState) -> GestureResult:
        if not landmarks:
            self.prev_y = None
            return self.no_trigger()

        config = Config.instance()
        scroll_speed = config.get("scroll_speed", SCROLL_SPEED_MULTIPLIER)

        # Check if exactly index and middle are extended
        if (finger_states['index'] and finger_states['middle'] and
                not finger_states['ring'] and not finger_states['pinky']):

            index_tip = landmarks[8]
            middle_tip = landmarks[12]

            # Use midpoint y
            current_y = (index_tip.y + middle_tip.y) / 2.0

            if self.prev_y is not None:
                delta_y = current_y - self.prev_y

                if abs(delta_y) > SCROLL_ACTIVATION_THRESHOLD:
                    if self.can_trigger():
                        amount = delta_y * scroll_speed * -1  # Invert: move up -> scroll up

                        gtype = GestureType.SCROLL_UP if amount > 0 else GestureType.SCROLL_DOWN

                        self.prev_y = current_y

                        res = self.trigger(confidence=1.0, metadata={"scroll_amount": amount})
                        res.gesture_type = gtype
                        return res

            # Update prev_y
            self.prev_y = current_y
            self.is_active = True

        else:
            self.prev_y = None
            self.is_active = False

        return self.no_trigger()

    def reset(self):
        super().reset()
        self.prev_y = None
