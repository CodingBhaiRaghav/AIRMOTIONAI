"""
AirMotion AI — Custom gesture recording and matching.

* ``CustomGesture``        — a user-defined gesture described by a finger
  pattern and optional distance constraints.
* ``CustomGestureManager`` — CRUD operations for custom gestures, backed
  by the application ``Config`` singleton.
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple

from airmotion.config import Config
from airmotion.constants import (
    GESTURE_COOLDOWN, GestureType, ActionType,
)
from airmotion.gestures.base_gesture import (
    BaseGesture, FingerState, GestureResult, get_distance,
)


# ───────────────────────────────────────────────────────────────────────
# CustomGesture — a single user-defined gesture
# ───────────────────────────────────────────────────────────────────────

class CustomGesture(BaseGesture):
    """A dynamically-defined gesture stored as a finger-state pattern
    with optional landmark distance constraints.

    Attributes:
        gesture_id:           Unique identifier (UUID4 hex string).
        finger_pattern:       ``{finger_name: bool}`` — which fingers up/down.
        distance_constraints: List of ``(lm_a, lm_b, max_distance)`` tuples.
        action:               ``ActionType`` value to execute when matched.
        display_name:         User-facing label.
    """

    def __init__(
        self,
        gesture_id: str,
        display_name: str,
        finger_pattern: Dict[str, bool],
        distance_constraints: Optional[List[Tuple[int, int, float]]] = None,
        action: str = ActionType.CUSTOM_MACRO,
        cooldown: float = GESTURE_COOLDOWN,
    ) -> None:
        super().__init__(
            name=display_name,
            gesture_type=GestureType.CUSTOM,
            cooldown=cooldown,
        )
        self.gesture_id: str = gesture_id
        self.finger_pattern: Dict[str, bool] = finger_pattern
        self.distance_constraints: List[Tuple[int, int, float]] = distance_constraints or []
        self.action: str = action
        self.display_name: str = display_name

        self._was_active: bool = False

    # ── detection ────────────────────────────────────────────────────

    def detect(self, landmarks, finger_states: FingerState) -> GestureResult:
        """Match the current hand state against the stored pattern.

        1. Check finger pattern.
        2. Check every distance constraint.
        3. Edge-trigger with cooldown.

        Args:
            landmarks:     21 MediaPipe hand landmarks.
            finger_states: Pre-computed ``FingerState``.

        Returns:
            ``GestureResult`` indicating match / no-match.
        """
        # Step 1: finger pattern match
        pattern_match = finger_states.matches_pattern(self.finger_pattern)

        # Step 2: distance constraints
        constraints_ok = True
        if pattern_match and self.distance_constraints:
            for lm_a, lm_b, max_dist in self.distance_constraints:
                try:
                    dist = get_distance(landmarks[lm_a], landmarks[lm_b])
                    if dist > max_dist:
                        constraints_ok = False
                        break
                except (IndexError, AttributeError):
                    constraints_ok = False
                    break

        is_match = pattern_match and constraints_ok

        if is_match:
            self.confidence = 1.0
        else:
            self.confidence = 0.0

        triggered = is_match and not self._was_active and self._check_cooldown()
        if triggered:
            self._mark_triggered()

        self.is_active = is_match
        self._was_active = is_match

        return GestureResult(
            gesture_type=GestureType.CUSTOM,
            confidence=self.confidence,
            is_triggered=triggered,
            metadata={
                "gesture_id": self.gesture_id,
                "display_name": self.display_name,
                "action": self.action,
            },
        )

    def reset(self) -> None:
        super().reset()
        self._was_active = False

    # ── serialisation ────────────────────────────────────────────────

    def to_dict(self) -> Dict[str, Any]:
        """Serialise to a JSON-safe dictionary for config persistence."""
        return {
            "gesture_id": self.gesture_id,
            "display_name": self.display_name,
            "finger_pattern": self.finger_pattern,
            "distance_constraints": [
                {"lm_a": a, "lm_b": b, "max_distance": d}
                for a, b, d in self.distance_constraints
            ],
            "action": self.action,
            "cooldown": self.cooldown,
            "enabled": self.enabled,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "CustomGesture":
        """Reconstruct from a serialised dictionary.

        Args:
            data: Dictionary produced by :meth:`to_dict`.

        Returns:
            A new ``CustomGesture`` instance.
        """
        constraints = [
            (c["lm_a"], c["lm_b"], c["max_distance"])
            for c in data.get("distance_constraints", [])
        ]
        gesture = cls(
            gesture_id=data.get("gesture_id", uuid.uuid4().hex),
            display_name=data.get("display_name", "Custom"),
            finger_pattern=data.get("finger_pattern", {}),
            distance_constraints=constraints,
            action=data.get("action", ActionType.CUSTOM_MACRO),
            cooldown=data.get("cooldown", GESTURE_COOLDOWN),
        )
        gesture.enabled = data.get("enabled", True)
        return gesture


# ───────────────────────────────────────────────────────────────────────
# CustomGestureManager — CRUD + persistence
# ───────────────────────────────────────────────────────────────────────

class CustomGestureManager:
    """Manage the lifecycle of custom gestures.

    Gestures are stored under the ``custom_gestures`` config key as a
    list of serialised dicts.  The manager is the single source of truth
    for the gesture recogniser's set of custom detectors.
    """

    def __init__(self) -> None:
        self._gestures: Dict[str, CustomGesture] = {}
        self._load_from_config()

    # ── persistence ──────────────────────────────────────────────────

    def _load_from_config(self) -> None:
        """Load custom gestures from the ``Config`` singleton."""
        config = Config.instance()
        raw_list: List[Dict] = config.get("custom_gestures", [])
        self._gestures.clear()
        for data in raw_list:
            try:
                gesture = CustomGesture.from_dict(data)
                self._gestures[gesture.gesture_id] = gesture
            except (KeyError, TypeError, ValueError):
                # Skip corrupt entries silently
                continue

    def _save_to_config(self) -> None:
        """Persist all custom gestures back to config."""
        config = Config.instance()
        config.set("custom_gestures", [g.to_dict() for g in self._gestures.values()])

    # ── CRUD ─────────────────────────────────────────────────────────

    def record(
        self,
        landmarks,
        display_name: str,
        action: str = ActionType.CUSTOM_MACRO,
        distance_constraints: Optional[List[Tuple[int, int, float]]] = None,
    ) -> CustomGesture:
        """Capture the current hand state as a new custom gesture.

        Args:
            landmarks:            Current 21 MediaPipe hand landmarks.
            display_name:         User-facing label for the gesture.
            action:               ``ActionType`` to bind.
            distance_constraints: Optional list of ``(lm_a, lm_b, max_dist)``.

        Returns:
            The newly created ``CustomGesture``.
        """
        fs = FingerState.get_states(landmarks)
        gesture_id = uuid.uuid4().hex

        gesture = CustomGesture(
            gesture_id=gesture_id,
            display_name=display_name,
            finger_pattern=fs.as_dict(),
            distance_constraints=distance_constraints or [],
            action=action,
        )
        self._gestures[gesture_id] = gesture
        self._save_to_config()
        return gesture

    def add(self, gesture: CustomGesture) -> None:
        """Add a pre-built ``CustomGesture`` instance."""
        self._gestures[gesture.gesture_id] = gesture
        self._save_to_config()

    def delete(self, gesture_id: str) -> bool:
        """Delete a custom gesture by ID.

        Returns:
            ``True`` if the gesture existed and was removed.
        """
        if gesture_id in self._gestures:
            del self._gestures[gesture_id]
            self._save_to_config()
            return True
        return False

    def get(self, gesture_id: str) -> Optional[CustomGesture]:
        """Retrieve a custom gesture by ID (or ``None``)."""
        return self._gestures.get(gesture_id)

    def list_all(self) -> List[CustomGesture]:
        """Return all registered custom gestures."""
        return list(self._gestures.values())

    def clear(self) -> None:
        """Remove every custom gesture."""
        self._gestures.clear()
        self._save_to_config()

    def reload(self) -> None:
        """Re-read custom gestures from config (e.g. after external edit)."""
        self._load_from_config()

    def __len__(self) -> int:
        return len(self._gestures)

    def __repr__(self) -> str:  # pragma: no cover
        return f"<CustomGestureManager gestures={len(self._gestures)}>"
