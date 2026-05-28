"""
AirMotion AI — UI Animation Utilities.

Fade, slide, and stacked-widget transition helpers
built on QPropertyAnimation and QGraphicsOpacityEffect.
"""

from PySide6.QtCore import (
    Qt, QPropertyAnimation, QEasingCurve, QPoint, QParallelAnimationGroup,
    QAbstractAnimation, Property, QRect,
)
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import (
    QWidget, QStackedWidget, QGraphicsOpacityEffect,
)


# ═══════════════════════════════════════════════════════════════════════
#  Fade helpers
# ═══════════════════════════════════════════════════════════════════════

def _ensure_opacity_effect(widget: QWidget) -> QGraphicsOpacityEffect:
    """Ensure the widget has a QGraphicsOpacityEffect attached."""
    effect = widget.graphicsEffect()
    if not isinstance(effect, QGraphicsOpacityEffect):
        effect = QGraphicsOpacityEffect(widget)
        effect.setOpacity(1.0)
        widget.setGraphicsEffect(effect)
    return effect


def fade_in(widget: QWidget, duration: int = 300, start: float = 0.0,
            callback=None) -> QPropertyAnimation:
    """Fade a widget from transparent to opaque."""
    effect = _ensure_opacity_effect(widget)
    anim = QPropertyAnimation(effect, b"opacity", widget)
    anim.setDuration(duration)
    anim.setStartValue(start)
    anim.setEndValue(1.0)
    anim.setEasingCurve(QEasingCurve.Type.OutCubic)
    if callback:
        anim.finished.connect(callback)
    widget.show()
    anim.start(QAbstractAnimation.DeletionPolicy.DeleteWhenStopped)
    return anim


def fade_out(widget: QWidget, duration: int = 300, end: float = 0.0,
             callback=None) -> QPropertyAnimation:
    """Fade a widget from opaque to transparent."""
    effect = _ensure_opacity_effect(widget)
    anim = QPropertyAnimation(effect, b"opacity", widget)
    anim.setDuration(duration)
    anim.setStartValue(effect.opacity())
    anim.setEndValue(end)
    anim.setEasingCurve(QEasingCurve.Type.InCubic)
    if callback:
        anim.finished.connect(callback)
    anim.start(QAbstractAnimation.DeletionPolicy.DeleteWhenStopped)
    return anim


# ═══════════════════════════════════════════════════════════════════════
#  Slide helpers
# ═══════════════════════════════════════════════════════════════════════

def slide_in(widget: QWidget, direction: str = "left", duration: int = 300,
             callback=None) -> QPropertyAnimation:
    """Slide a widget into view from the given direction."""
    geo = widget.geometry()
    offsets = {
        "left":  QPoint(-geo.width(), 0),
        "right": QPoint(geo.width(), 0),
        "up":    QPoint(0, -geo.height()),
        "down":  QPoint(0, geo.height()),
    }
    offset = offsets.get(direction, offsets["left"])
    start_pos = geo.topLeft() + offset

    anim = QPropertyAnimation(widget, b"pos", widget)
    anim.setDuration(duration)
    anim.setStartValue(start_pos)
    anim.setEndValue(geo.topLeft())
    anim.setEasingCurve(QEasingCurve.Type.OutCubic)
    if callback:
        anim.finished.connect(callback)
    widget.show()
    anim.start(QAbstractAnimation.DeletionPolicy.DeleteWhenStopped)
    return anim


def slide_out(widget: QWidget, direction: str = "left", duration: int = 300,
              callback=None) -> QPropertyAnimation:
    """Slide a widget out of view towards the given direction."""
    geo = widget.geometry()
    offsets = {
        "left":  QPoint(-geo.width(), 0),
        "right": QPoint(geo.width(), 0),
        "up":    QPoint(0, -geo.height()),
        "down":  QPoint(0, geo.height()),
    }
    offset = offsets.get(direction, offsets["left"])
    end_pos = geo.topLeft() + offset

    anim = QPropertyAnimation(widget, b"pos", widget)
    anim.setDuration(duration)
    anim.setStartValue(geo.topLeft())
    anim.setEndValue(end_pos)
    anim.setEasingCurve(QEasingCurve.Type.InCubic)
    if callback:
        anim.finished.connect(callback)
    anim.start(QAbstractAnimation.DeletionPolicy.DeleteWhenStopped)
    return anim


# ═══════════════════════════════════════════════════════════════════════
#  FadeStackedWidget — QStackedWidget with fade transitions
# ═══════════════════════════════════════════════════════════════════════

class FadeStackedWidget(QStackedWidget):
    """A QStackedWidget that fades between pages when switching."""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("fadeStackedWidget")
        self._duration = 250
        self._animating = False
        self._fade_group: QParallelAnimationGroup | None = None

    def setFadeDuration(self, ms: int):
        self._duration = ms

    def fadeTo(self, index: int):
        """Switch to page at index with a cross-fade animation."""
        if index == self.currentIndex() or self._animating:
            return
        if index < 0 or index >= self.count():
            return

        self._animating = True

        old_widget = self.currentWidget()
        new_widget = self.widget(index)

        # Prepare effects
        old_effect = _ensure_opacity_effect(old_widget)
        new_effect = _ensure_opacity_effect(new_widget)
        old_effect.setOpacity(1.0)
        new_effect.setOpacity(0.0)

        # Show the new widget on top (temporarily use raise)
        new_widget.show()
        new_widget.raise_()

        # Parallel fade
        self._fade_group = QParallelAnimationGroup(self)

        fade_out_anim = QPropertyAnimation(old_effect, b"opacity", self)
        fade_out_anim.setDuration(self._duration)
        fade_out_anim.setStartValue(1.0)
        fade_out_anim.setEndValue(0.0)
        fade_out_anim.setEasingCurve(QEasingCurve.Type.InOutQuad)

        fade_in_anim = QPropertyAnimation(new_effect, b"opacity", self)
        fade_in_anim.setDuration(self._duration)
        fade_in_anim.setStartValue(0.0)
        fade_in_anim.setEndValue(1.0)
        fade_in_anim.setEasingCurve(QEasingCurve.Type.InOutQuad)

        self._fade_group.addAnimation(fade_out_anim)
        self._fade_group.addAnimation(fade_in_anim)

        target_index = index

        def _on_finished():
            self.setCurrentIndex(target_index)
            old_effect.setOpacity(1.0)
            new_effect.setOpacity(1.0)
            self._animating = False

        self._fade_group.finished.connect(_on_finished)
        self._fade_group.start(QAbstractAnimation.DeletionPolicy.DeleteWhenStopped)
