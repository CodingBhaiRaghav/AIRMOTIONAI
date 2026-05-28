"""
AirMotion AI — Custom Sensitivity Slider Widget.

A styled QSlider with an adjacent value label, configurable range,
and accent glow handle. Emits valueChanged(float).
"""

from PySide6.QtCore import Qt, Signal, QSize
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QSlider, QLabel, QSizePolicy,
)

from airmotion.constants import Colors


class SensitivitySlider(QWidget):
    """Horizontal slider with a floating value label and configurable range."""

    valueChanged = Signal(float)

    def __init__(
        self,
        label: str = "Value",
        min_val: float = 0.0,
        max_val: float = 1.0,
        step: float = 0.01,
        initial: float = 0.5,
        suffix: str = "",
        decimals: int = 2,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self.setObjectName("sensitivitySlider")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        self._min_val = min_val
        self._max_val = max_val
        self._step = step
        self._suffix = suffix
        self._decimals = decimals

        # Calculate internal slider range (int-based)
        self._int_steps = max(1, int(round((max_val - min_val) / step)))

        # ── Layout ────────────────────────────────────────
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(4)

        # Top row: label + value
        top_row = QHBoxLayout()
        top_row.setContentsMargins(0, 0, 0, 0)

        self._label = QLabel(label)
        self._label.setObjectName("sliderLabel")
        self._label.setStyleSheet(f"color: {Colors.TEXT_SECONDARY}; font-size: 11px;")

        self._value_label = QLabel()
        self._value_label.setObjectName("sliderValue")
        self._value_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        val_font = self._value_label.font()
        val_font.setWeight(QFont.Weight.DemiBold)
        self._value_label.setFont(val_font)
        self._value_label.setStyleSheet(
            f"color: {Colors.ACCENT_PRIMARY_LIGHT}; font-size: 11px;"
        )

        top_row.addWidget(self._label)
        top_row.addStretch()
        top_row.addWidget(self._value_label)

        # Slider
        self._slider = QSlider(Qt.Orientation.Horizontal)
        self._slider.setObjectName("sensitivitySliderControl")
        self._slider.setMinimum(0)
        self._slider.setMaximum(self._int_steps)
        self._slider.setSingleStep(1)
        self._slider.setPageStep(max(1, self._int_steps // 10))
        self._slider.valueChanged.connect(self._on_slider_changed)

        main_layout.addLayout(top_row)
        main_layout.addWidget(self._slider)

        # Set initial value
        self.setValue(initial)

    # ── Public API ─────────────────────────────────────
    def value(self) -> float:
        """Return the current float value."""
        return self._min_val + (self._slider.value() / self._int_steps) * (self._max_val - self._min_val)

    def setValue(self, val: float):
        """Set the slider to a float value."""
        val = max(self._min_val, min(self._max_val, val))
        int_val = int(round((val - self._min_val) / (self._max_val - self._min_val) * self._int_steps))
        self._slider.blockSignals(True)
        self._slider.setValue(int_val)
        self._slider.blockSignals(False)
        self._refresh_label()

    def setLabel(self, text: str):
        self._label.setText(text)

    # ── Internal ───────────────────────────────────────
    def _on_slider_changed(self, int_val: int):
        fval = self._min_val + (int_val / self._int_steps) * (self._max_val - self._min_val)
        self._refresh_label()
        self.valueChanged.emit(fval)

    def _refresh_label(self):
        v = self.value()
        text = f"{v:.{self._decimals}f}"
        if self._suffix:
            text += f" {self._suffix}"
        self._value_label.setText(text)

    def sizeHint(self):
        return QSize(250, 48)
