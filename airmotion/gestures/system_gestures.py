"""
AirMotion AI — System gesture detectors.

* ``GrabGesture``         — fist (all fingers curled) → pause tracking.
* ``OpenPalmGesture``     — open palm held for ``PALM_HOLD_TIME`` → resume.
* ``VictoryGesture``      — V-sign (index + middle up) → screenshot.
* ``ThreeFingerGesture``  — index + middle + ring up → configurable action.
"""

from __future__ import annotations

import time

from airmotion.constants import (
    WRIST,
    INDEX_TIP, INDEX_PIP, MIDDLE_TIP, MIDDLE_PIP,
    RING_TIP, RING_PIP, PINKY_TIP, PINKY_PIP,
    THUMB_TIP, THUMB_IP,
    PALM_HOLD_TIME, GESTURE_COOLDOWN,
    GestureType,
)
from airmotion.gestures.base_gesture import (
    BaseGesture, FingerState, GestureResult, get_distance, get_angle,  # noqa: F401
)


# ───────────────────────────────────────────────────────────────────────
# GrabGesture — fist / all fingers curled
# ───────────────────────────────────────────────────────────────────────

class GrabGesture(BaseGesture):
    """Detect a closed fist (all five fingers curled).

    Confidence is based on how *tightly* curled the four non-thumb
    fingers are (measured as the average ratio of tip-PIP Y-distance
    vs wrist-PIP Y-distance — smaller ratio = more curled).
    """

    def __init__(self, cooldown: float = GESTURE_COOLDOWN) -> None:
        super().__init__(
            name="Grab",
            gesture_type=GestureType.GRAB,
            cooldown=cooldown,
        )
        self._was_active: bool = False

    def detect(self, landmarks, finger_states: FingerState) -> GestureResult:
        all_down = finger_states.count_fingers_up() == 0

        if all_down:
            # Confidence: average curl depth of the four non-thumb fingers
            tips = [INDEX_TIP, MIDDLE_TIP, RING_TIP, PINKY_TIP]
            pips = [INDEX_PIP, MIDDLE_PIP, RING_PIP, PINKY_PIP]
            curl_sum = 0.0
            for tip_i, pip_i in zip(tips, pips):
                # How far the tip is *below* the PIP (positive = curled)
                curl = landmarks[tip_i].y - landmarks[pip_i].y
                wrist_span = abs(landmarks[WRIST].y - landmarks[pip_i].y) + 1e-6
                curl_sum += max(0.0, curl) / wrist_span
            self.confidence = min(1.0, curl_sum / 2.0)  # normalise
        else:
            self.confidence = 0.0

        triggered = all_down and not self._was_active and self._check_cooldown()
        if triggered:
            self._mark_triggered()

        self.is_active = all_down
        self._was_active = all_down

        return GestureResult(
            gesture_type=self.gesture_type,
            confidence=self.confidence,
            is_triggered=triggered,
        )

    def reset(self) -> None:
        super().reset()
        self._was_active = False


# ───────────────────────────────────────────────────────────────────────
# OpenPalmGesture — all fingers extended, held for PALM_HOLD_TIME
# ───────────────────────────────────────────────────────────────────────

class OpenPalmGesture(BaseGesture):
    """Detect an open palm held for ``PALM_HOLD_TIME`` seconds.

    The gesture only triggers after the palm has been *sustained* for the
    full hold duration — momentary flashes are ignored.  This avoids
    accidental resume events during normal hand transitions.
    """

    def __init__(self, cooldown: float = GESTURE_COOLDOWN * 3) -> None:
        super().__init__(
            name="Open Palm",
            gesture_type=GestureType.OPEN_PALM,
            cooldown=cooldown,
        )
        self._hold_start: float = 0.0
        self._holding: bool = False
        self._triggered_this_hold: bool = False

    def detect(self, landmarks, finger_states: FingerState) -> GestureResult:
        all_up = finger_states.count_fingers_up() == 5
        now = time.monotonic()
        triggered = False

        if all_up:
            if not self._holding:
                # Start the hold timer
                self._hold_start = now
                self._holding = True
                self._triggered_this_hold = False

            elapsed = now - self._hold_start
            self.confidence = min(1.0, elapsed / PALM_HOLD_TIME)

            if elapsed >= PALM_HOLD_TIME and not self._triggered_this_hold:
                if self._check_cooldown():
                    triggered = True
                    self._mark_triggered()
                    self._triggered_this_hold = True
                    self.is_active = True
        else:
            self._holding = False
            self._hold_start = 0.0
            self._triggered_this_hold = False
            self.is_active = False
            self.confidence = 0.0

        return GestureResult(
            gesture_type=self.gesture_type,
            confidence=self.confidence,
            is_triggered=triggered,
            metadata={
                "hold_progress": min(1.0, (now - self._hold_start) / PALM_HOLD_TIME)
                if self._holding else 0.0,
            },
        )

    def reset(self) -> None:
        super().reset()
        self._hold_start = 0.0
        self._holding = False
        self._triggered_this_hold = False


# ───────────────────────────────────────────────────────────────────────
# VictoryGesture — V-sign (index + middle up, others down)
# ───────────────────────────────────────────────────────────────────────

class VictoryGesture(BaseGesture):
    """Detect the victory / peace sign — index and middle fingers extended
    in a V shape while thumb, ring, and pinky are curled.

    An optional angle check ensures the two extended fingers are spread
    apart (not just both pointing up side-by-side).
    """

    # Minimum angle between index and middle for a convincing V
    _MIN_V_ANGLE: float = 15.0  # degrees

    def __init__(self, cooldown: float = GESTURE_COOLDOWN) -> None:
        super().__init__(
            name="Victory",
            gesture_type=GestureType.VICTORY,
            cooldown=cooldown,
        )
        self._was_active: bool = False

    def detect(self, landmarks, finger_states: FingerState) -> GestureResult:
        v_pose = (
            finger_states.index
            and finger_states.middle
            and not finger_states.thumb
            and not finger_states.ring
            and not finger_states.pinky
        )

        if v_pose:
            # Optional: check V spread angle at the MCP midpoint
            # Angle between index_tip — wrist — middle_tip
            angle = get_angle(
                landmarks[INDEX_TIP],
                landmarks[WRIST],
                landmarks[MIDDLE_TIP],
            )
            v_spread = angle >= self._MIN_V_ANGLE
            v_pose = v_pose and v_spread
            self.confidence = min(1.0, angle / 45.0) if v_pose else 0.0
        else:
            self.confidence = 0.0

        triggered = v_pose and not self._was_active and self._check_cooldown()
        if triggered:
            self._mark_triggered()

        self.is_active = v_pose
        self._was_active = v_pose

        return GestureResult(
            gesture_type=self.gesture_type,
            confidence=self.confidence,
            is_triggered=triggered,
        )

    def reset(self) -> None:
        super().reset()
        self._was_active = False


# ───────────────────────────────────────────────────────────────────────
# ThreeFingerGesture — index + middle + ring extended
# ───────────────────────────────────────────────────────────────────────

class ThreeFingerGesture(BaseGesture):
    """Detect three-finger salute: index, middle, and ring extended while
    thumb and pinky are curled.  Maps to a configurable action.
    """

    def __init__(self, cooldown: float = GESTURE_COOLDOWN) -> None:
        super().__init__(
            name="Three Fingers",
            gesture_type=GestureType.THREE_FINGERS,
            cooldown=cooldown,
        )
        self._was_active: bool = False

    def detect(self, landmarks, finger_states: FingerState) -> GestureResult:
        three_up = (
            finger_states.index
            and finger_states.middle
            and finger_states.ring
            and not finger_states.thumb
            and not finger_states.pinky
        )

        if three_up:
            # Confidence: all three extended strongly (tips well above PIPs)
            deltas = [
                landmarks[INDEX_PIP].y - landmarks[INDEX_TIP].y,
                landmarks[MIDDLE_PIP].y - landmarks[MIDDLE_TIP].y,
                landmarks[RING_PIP].y - landmarks[RING_TIP].y,
            ]
            avg_extension = sum(max(0.0, d) for d in deltas) / 3.0
            self.confidence = min(1.0, avg_extension / 0.08)
        else:
            self.confidence = 0.0

        triggered = three_up and not self._was_active and self._check_cooldown()
        if triggered:
            self._mark_triggered()

        self.is_active = three_up
        self._was_active = three_up

        return GestureResult(
            gesture_type=self.gesture_type,
            confidence=self.confidence,
            is_triggered=triggered,
        )

    def reset(self) -> None:
        super().reset()
        self._was_active = False
