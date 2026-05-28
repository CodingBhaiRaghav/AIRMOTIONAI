"""
AirMotion AI — Media-control gesture detectors.

* ``ThumbsUpGesture``   — only thumb extended upward → volume up.
* ``ThumbsDownGesture`` — only thumb extended downward → volume down.
* ``SwipeGesture``      — open palm rapid horizontal sweep → prev/next track.
"""

from __future__ import annotations

import time
from collections import deque
from typing import Optional

from airmotion.constants import (
    WRIST, THUMB_TIP, THUMB_MCP, THUMB_CMC,
    SWIPE_THRESHOLD, SWIPE_SPEED_THRESHOLD,
    GESTURE_COOLDOWN, GestureType,
)
from airmotion.gestures.base_gesture import (
    BaseGesture, FingerState, GestureResult, get_distance,
)


# ───────────────────────────────────────────────────────────────────────
# ThumbsUpGesture
# ───────────────────────────────────────────────────────────────────────

class ThumbsUpGesture(BaseGesture):
    """Detect "thumbs up" — thumb extended upward, other fingers curled.

    Confidence is based on how far above the wrist the thumb tip sits
    (in normalised Y, lower value = higher on screen).
    """

    def __init__(self, cooldown: float = GESTURE_COOLDOWN) -> None:
        super().__init__(
            name="Thumbs Up",
            gesture_type=GestureType.THUMBS_UP,
            cooldown=cooldown,
        )
        self._was_active: bool = False

    def detect(self, landmarks, finger_states: FingerState) -> GestureResult:
        thumb_up = finger_states.thumb
        others_down = (
            not finger_states.index
            and not finger_states.middle
            and not finger_states.ring
            and not finger_states.pinky
        )

        # Thumb tip must be above the wrist (lower Y in MediaPipe coords)
        thumb_above_wrist = landmarks[THUMB_TIP].y < landmarks[WRIST].y

        is_thumbs_up = thumb_up and others_down and thumb_above_wrist

        if is_thumbs_up:
            # Confidence: how far above wrist the thumb is
            vert_distance = landmarks[WRIST].y - landmarks[THUMB_TIP].y
            self.confidence = min(1.0, vert_distance / 0.15)
        else:
            self.confidence = 0.0

        # Edge-trigger on activation
        triggered = is_thumbs_up and not self._was_active and self._check_cooldown()
        if triggered:
            self._mark_triggered()

        self.is_active = is_thumbs_up
        self._was_active = is_thumbs_up

        return GestureResult(
            gesture_type=self.gesture_type,
            confidence=self.confidence,
            is_triggered=triggered,
        )

    def reset(self) -> None:
        super().reset()
        self._was_active = False


# ───────────────────────────────────────────────────────────────────────
# ThumbsDownGesture
# ───────────────────────────────────────────────────────────────────────

class ThumbsDownGesture(BaseGesture):
    """Detect "thumbs down" — thumb tip significantly below thumb MCP.

    The thumb should be the only finger deviating from a neutral fist;
    other fingers are curled.
    """

    def __init__(self, cooldown: float = GESTURE_COOLDOWN) -> None:
        super().__init__(
            name="Thumbs Down",
            gesture_type=GestureType.THUMBS_DOWN,
            cooldown=cooldown,
        )
        self._was_active: bool = False

    def detect(self, landmarks, finger_states: FingerState) -> GestureResult:
        others_down = (
            not finger_states.index
            and not finger_states.middle
            and not finger_states.ring
            and not finger_states.pinky
        )

        # Thumb tip below thumb MCP (higher Y = lower on screen)
        thumb_below_mcp = landmarks[THUMB_TIP].y > landmarks[THUMB_MCP].y
        # And significantly below wrist for strong signal
        thumb_below_wrist = landmarks[THUMB_TIP].y > landmarks[WRIST].y

        is_thumbs_down = others_down and thumb_below_mcp and thumb_below_wrist

        if is_thumbs_down:
            vert_distance = landmarks[THUMB_TIP].y - landmarks[THUMB_MCP].y
            self.confidence = min(1.0, vert_distance / 0.10)
        else:
            self.confidence = 0.0

        triggered = is_thumbs_down and not self._was_active and self._check_cooldown()
        if triggered:
            self._mark_triggered()

        self.is_active = is_thumbs_down
        self._was_active = is_thumbs_down

        return GestureResult(
            gesture_type=self.gesture_type,
            confidence=self.confidence,
            is_triggered=triggered,
        )

    def reset(self) -> None:
        super().reset()
        self._was_active = False


# ───────────────────────────────────────────────────────────────────────
# SwipeGesture
# ───────────────────────────────────────────────────────────────────────

class SwipeGesture(BaseGesture):
    """Detect rapid horizontal swipe with an open palm.

    Tracks the wrist X position over a sliding time window.  If the
    displacement exceeds ``SWIPE_THRESHOLD`` and speed exceeds
    ``SWIPE_SPEED_THRESHOLD``, a swipe event fires.

    * Moving rightward (increasing X) → ``SWIPE_RIGHT``.
    * Moving leftward  (decreasing X) → ``SWIPE_LEFT``.

    Cooldown prevents repeated triggers from a single sweep.
    """

    # Number of frames / samples to keep in the sliding window
    _WINDOW_SIZE: int = 10
    _WINDOW_TIME: float = 0.25  # seconds — max window duration

    def __init__(self, cooldown: float = GESTURE_COOLDOWN * 2) -> None:
        # Swipes need longer cooldown to avoid repeat fire
        super().__init__(
            name="Swipe",
            gesture_type=GestureType.SWIPE_LEFT,  # overridden per-frame
            cooldown=cooldown,
        )
        # Ring buffer of (timestamp, wrist_x)
        self._samples: deque = deque(maxlen=self._WINDOW_SIZE)

    def detect(self, landmarks, finger_states: FingerState) -> GestureResult:
        """Evaluate horizontal swipe.

        Args:
            landmarks:     21 MediaPipe hand landmarks.
            finger_states: Pre-computed ``FingerState``.

        Returns:
            ``GestureResult`` with ``SWIPE_LEFT`` or ``SWIPE_RIGHT``.
        """
        now = time.monotonic()
        wrist_x = landmarks[WRIST].x

        # Require at least 3 fingers extended (open palm or near it)
        min_open = finger_states.count_fingers_up() >= 3

        if min_open:
            self._samples.append((now, wrist_x))
        else:
            self._samples.clear()
            self.is_active = False
            self.confidence = 0.0
            return GestureResult(gesture_type=GestureType.NONE, confidence=0.0, is_triggered=False)

        # Prune stale samples
        while self._samples and (now - self._samples[0][0]) > self._WINDOW_TIME:
            self._samples.popleft()

        if len(self._samples) < 3:
            self.confidence = 0.0
            return GestureResult(gesture_type=GestureType.NONE, confidence=0.0, is_triggered=False)

        # Displacement & speed
        t_start, x_start = self._samples[0]
        t_end, x_end = self._samples[-1]
        dt = t_end - t_start

        if dt <= 0:
            self.confidence = 0.0
            return GestureResult(gesture_type=GestureType.NONE, confidence=0.0, is_triggered=False)

        delta_x = x_end - x_start
        speed = abs(delta_x) / dt

        triggered = False
        gesture_type = GestureType.NONE

        if abs(delta_x) >= SWIPE_THRESHOLD and speed >= SWIPE_SPEED_THRESHOLD:
            if self._check_cooldown():
                # Direction (MediaPipe X: 0=left, 1=right in mirrored view)
                # In a mirrored camera, rightward movement in the image is
                # the user swiping their hand to the left in real life.
                # Convention: we report raw image direction; the action
                # executor or config can remap if camera is mirrored.
                gesture_type = GestureType.SWIPE_RIGHT if delta_x > 0 else GestureType.SWIPE_LEFT
                triggered = True
                self._mark_triggered()
                self._samples.clear()  # consume the swipe
                self.confidence = min(1.0, speed / (SWIPE_SPEED_THRESHOLD * 2))
                self.is_active = True
        else:
            self.confidence = min(1.0, abs(delta_x) / SWIPE_THRESHOLD) * 0.5

        self.gesture_type = gesture_type

        return GestureResult(
            gesture_type=gesture_type,
            confidence=self.confidence,
            is_triggered=triggered,
            metadata={
                "delta_x": delta_x,
                "speed": speed,
            },
        )

    def reset(self) -> None:
        super().reset()
        self._samples.clear()
