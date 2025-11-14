"""
Custom widgets for the Typing Simulator UI.
Provides enhanced components with better UX.
"""

from PyQt6.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QLabel,
    QSlider, QPushButton, QLineEdit
)
from PyQt6.QtCore import Qt, pyqtSignal
from typing import Optional


class LabeledSlider(QWidget):
    """A slider with a descriptive label and live value display."""

    valueChanged = pyqtSignal(int)  # Emitted when value changes

    def __init__(
        self,
        label_text: str,
        min_value: int,
        max_value: int,
        default_value: int,
        suffix: str = "",
        parent: Optional[QWidget] = None
    ):
        """
        Initialize the labeled slider.

        Args:
            label_text: Text to display as label
            min_value: Minimum slider value
            max_value: Maximum slider value
            default_value: Initial value
            suffix: Suffix to append to value (e.g., " WPM", "s")
            parent: Parent widget
        """
        super().__init__(parent)
        self.suffix = suffix

        # Create layout
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Label
        self.label = QLabel(label_text)
        self.label.setMinimumWidth(120)
        layout.addWidget(self.label)

        # Slider
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setMinimum(min_value)
        self.slider.setMaximum(max_value)
        self.slider.setValue(default_value)
        self.slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.slider.setTickInterval((max_value - min_value) // 10)
        layout.addWidget(self.slider, stretch=1)

        # Value label
        self.value_label = QLabel(f"{default_value}{suffix}")
        self.value_label.setObjectName("valueLabel")
        self.value_label.setMinimumWidth(80)
        self.value_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        layout.addWidget(self.value_label)

        # Connect signal
        self.slider.valueChanged.connect(self._on_value_changed)

    def _on_value_changed(self, value: int):
        """Handle slider value change."""
        self.value_label.setText(f"{value}{self.suffix}")
        self.valueChanged.emit(value)

    def value(self) -> int:
        """Get current slider value."""
        return self.slider.value()

    def setValue(self, value: int):
        """Set slider value programmatically."""
        self.slider.setValue(value)


class FloatSlider(QWidget):
    """A slider for float values with custom step size."""

    valueChanged = pyqtSignal(float)  # Emitted when value changes

    def __init__(
        self,
        label_text: str,
        min_value: float,
        max_value: float,
        default_value: float,
        step: float = 0.1,
        suffix: str = "",
        parent: Optional[QWidget] = None
    ):
        """
        Initialize the float slider.

        Args:
            label_text: Text to display as label
            min_value: Minimum value
            max_value: Maximum value
            default_value: Initial value
            step: Step size
            suffix: Suffix to append to value
            parent: Parent widget
        """
        super().__init__(parent)
        self.min_value = min_value
        self.max_value = max_value
        self.step = step
        self.suffix = suffix

        # Calculate integer range
        self.int_min = 0
        self.int_max = int((max_value - min_value) / step)
        self.int_default = int((default_value - min_value) / step)

        # Create layout
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Label
        self.label = QLabel(label_text)
        self.label.setMinimumWidth(120)
        layout.addWidget(self.label)

        # Slider
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setMinimum(self.int_min)
        self.slider.setMaximum(self.int_max)
        self.slider.setValue(self.int_default)
        self.slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.slider.setTickInterval(self.int_max // 10)
        layout.addWidget(self.slider, stretch=1)

        # Value label
        self.value_label = QLabel(f"{default_value:.1f}{suffix}")
        self.value_label.setObjectName("valueLabel")
        self.value_label.setMinimumWidth(80)
        self.value_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        layout.addWidget(self.value_label)

        # Connect signal
        self.slider.valueChanged.connect(self._on_value_changed)

    def _on_value_changed(self, int_value: int):
        """Handle slider value change."""
        float_value = self._int_to_float(int_value)
        self.value_label.setText(f"{float_value:.1f}{self.suffix}")
        self.valueChanged.emit(float_value)

    def _int_to_float(self, int_value: int) -> float:
        """Convert integer slider value to float."""
        return self.min_value + (int_value * self.step)

    def _float_to_int(self, float_value: float) -> int:
        """Convert float value to integer slider position."""
        return int((float_value - self.min_value) / self.step)

    def value(self) -> float:
        """Get current value as float."""
        return self._int_to_float(self.slider.value())

    def setValue(self, value: float):
        """Set value programmatically."""
        int_value = self._float_to_int(value)
        self.slider.setValue(int_value)


class StatusDisplay(QWidget):
    """Enhanced status display with icon support."""

    def __init__(self, parent: Optional[QWidget] = None):
        """Initialize the status display."""
        super().__init__(parent)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Status label
        self.status_label = QLabel("Ready")
        self.status_label.setObjectName("statusLabel")
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

    def set_status(self, message: str, status_type: str = "info"):
        """
        Update status message with optional type indicator.

        Args:
            message: Status message to display
            status_type: Type of status - "info", "success", "error", "warning"
        """
        # Add emoji indicators based on type
        icons = {
            "info": "ℹ️",
            "success": "✓",
            "error": "✗",
            "warning": "⚠️"
        }

        icon = icons.get(status_type, "")
        if icon:
            self.status_label.setText(f"{icon} {message}")
        else:
            self.status_label.setText(message)

    def clear(self):
        """Clear the status display."""
        self.status_label.setText("Ready")


class ApiKeyInput(QWidget):
    """Custom API key input with save button."""

    keyChanged = pyqtSignal(str)  # Emitted when API key changes
    saveClicked = pyqtSignal()  # Emitted when save button clicked

    def __init__(self, parent: Optional[QWidget] = None):
        """Initialize the API key input widget."""
        super().__init__(parent)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Label
        label = QLabel("API Key:")
        label.setMinimumWidth(80)
        layout.addWidget(label)

        # Input field (password mode)
        self.input_field = QLineEdit()
        self.input_field.setEchoMode(QLineEdit.EchoMode.Password)
        self.input_field.setPlaceholderText("Enter your Gemini API key...")
        self.input_field.textChanged.connect(self.keyChanged.emit)
        layout.addWidget(self.input_field, stretch=1)

        # Toggle visibility button
        self.toggle_button = QPushButton("Show")
        self.toggle_button.setMaximumWidth(60)
        self.toggle_button.clicked.connect(self._toggle_visibility)
        layout.addWidget(self.toggle_button)

        # Save button
        self.save_button = QPushButton("Save")
        self.save_button.setObjectName("saveButton")
        self.save_button.setMaximumWidth(80)
        self.save_button.clicked.connect(self.saveClicked.emit)
        layout.addWidget(self.save_button)

    def _toggle_visibility(self):
        """Toggle password visibility."""
        if self.input_field.echoMode() == QLineEdit.EchoMode.Password:
            self.input_field.setEchoMode(QLineEdit.EchoMode.Normal)
            self.toggle_button.setText("Hide")
        else:
            self.input_field.setEchoMode(QLineEdit.EchoMode.Password)
            self.toggle_button.setText("Show")

    def get_key(self) -> str:
        """Get the current API key value."""
        return self.input_field.text().strip()

    def set_key(self, key: str):
        """Set the API key value."""
        self.input_field.setText(key)

    def clear(self):
        """Clear the API key field."""
        self.input_field.clear()

    def set_placeholder(self, text: str):
        """Set placeholder text."""
        self.input_field.setPlaceholderText(text)


class CountdownLabel(QLabel):
    """Label that displays countdown animation."""

    def __init__(self, parent: Optional[QWidget] = None):
        """Initialize countdown label."""
        super().__init__(parent)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet("""
            font-size: 24px;
            font-weight: bold;
            color: #14a085;
            padding: 20px;
        """)

    def set_countdown(self, seconds: int):
        """
        Display countdown number.

        Args:
            seconds: Number to display
        """
        self.setText(f"Starting in {seconds}...")

    def set_message(self, message: str):
        """
        Display a custom message.

        Args:
            message: Message to display
        """
        self.setText(message)

    def clear_countdown(self):
        """Clear the countdown display."""
        self.setText("")
