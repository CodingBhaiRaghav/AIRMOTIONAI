"""
AirMotion AI — Click Gestures.

Detects pinch and double-pinch for left/right clicking.
Reads thresholds from Config for runtime tuning.
"""

from typing import List, Dict, Any
from airmotion.gestures.base_gesture import BaseGesture, GestureResult, FingerState
from airmotion.constants import GestureType, PINCH_THRESHOLD, MIDDLE_PINCH_THRESHOLD
from airmotion.config import Config


class PinchGesture(BaseGesture):
    """Thumb to Index pinch (Left Click)."""

    name = "Pinch"
    gesture_type = GestureType.PINCH

    def __init__(self):
        super().__init__()

    def detect(self, landmarks: List[Any], finger_states: FingerState) -> GestureResult:
        if not landmarks:
            return self.no_trigger()

        threshold = Config.instance().get("pinch_threshold", PINCH_THRESHOLD)
        thumb_tip = landmarks[4]
        index_tip = landmarks[8]

        dist = FingerState.get_distance(thumb_tip, index_tip)

        if dist < threshold:
            conf = max(0.0, min(1.0, 1.0 - (dist / threshold)))
            if self.can_trigger():
                return self.trigger(confidence=conf)

        return self.no_trigger()


class MiddlePinchGesture(BaseGesture):
    """Thumb to Middle pinch (Right Click)."""

    name = "Middle Pinch"
    gesture_type = GestureType.MIDDLE_PINCH

    def __init__(self):
        super().__init__()

    def detect(self, landmarks: List[Any], finger_states: FingerState) -> GestureResult:
        if not landmarks:
            return self.no_trigger()

        threshold = Config.instance().get("middle_pinch_threshold", MIDDLE_PINCH_THRESHOLD)
        thumb_tip = landmarks[4]
        middle_tip = landmarks[12]

        dist = FingerState.get_distance(thumb_tip, middle_tip)

        if dist < threshold:
            conf = max(0.0, min(1.0, 1.0 - (dist / threshold)))
            if self.can_trigger():
                return self.trigger(confidence=conf)

        return self.no_trigger()


class IndexClickGesture(BaseGesture):
    """Only index finger extended (Left Click)."""

    name = "Index Click"
    gesture_type = GestureType.INDEX_CLICK

    def __init__(self):
        super().__init__()

    def detect(self, landmarks: List[Any], finger_states: FingerState) -> GestureResult:
        if not landmarks:
            return self.no_trigger()

        if (finger_states['index'] and not finger_states['thumb'] and
                not finger_states['middle'] and not finger_states['ring'] and
                not finger_states['pinky']):
            if self.can_trigger():
                return self.trigger(confidence=1.0)

        return self.no_trigger()


class ThumbClickGesture(BaseGesture):
    """Only thumb finger extended (Right Click)."""

    name = "Thumb Click"
    gesture_type = GestureType.THUMB_CLICK

    def __init__(self):
        super().__init__()

    def detect(self, landmarks: List[Any], finger_states: FingerState) -> GestureResult:
        if not landmarks:
            return self.no_trigger()

        if (finger_states['thumb'] and not finger_states['index'] and
                not finger_states['middle'] and not finger_states['ring'] and
                not finger_states['pinky']):
            if self.can_trigger():
                return self.trigger(confidence=1.0)

        return self.no_trigger()


class IndexThumbClickGesture(BaseGesture):
    """Index and thumb fingers extended (Double Click)."""

    name = "Index Thumb Click"
    gesture_type = GestureType.INDEX_THUMB_CLICK

    def __init__(self):
        super().__init__()

    def detect(self, landmarks: List[Any], finger_states: FingerState) -> GestureResult:
        if not landmarks:
            return self.no_trigger()

        if (finger_states['thumb'] and finger_states['index'] and
                not finger_states['middle'] and not finger_states['ring'] and
                not finger_states['pinky']):
            if self.can_trigger():
                return self.trigger(confidence=1.0)

        return self.no_trigger()
