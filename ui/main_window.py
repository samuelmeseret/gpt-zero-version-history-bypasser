"""
Main window for the Typing Simulator application.
Provides the complete PyQt6 user interface.
"""

import os
from pathlib import Path
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTextEdit, QPushButton, QProgressBar, QGroupBox,
    QLabel, QMessageBox, QApplication
)
from PyQt6.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt6.QtGui import QIcon, QFont

from ui.widgets import (
    LabeledSlider, FloatSlider, StatusDisplay,
    ApiKeyInput, CountdownLabel
)
from config_manager import ConfigManager
from ai_generator import AITextGenerator
from typing_engine import TypingEngine, TypingSequenceController


class TypingWorker(QThread):
    """Worker thread for executing typing sequence without blocking UI."""

    progress = pyqtSignal(int, int, str)  # current_phase, total_phases, phase_name
    status = pyqtSignal(str, str)  # message, type (info/success/error/warning)
    finished = pyqtSignal(bool)  # success

    def __init__(
        self,
        original_text: str,
        variations: list,
        wpm: int,
        pause_range: tuple[float, float]
    ):
        """
        Initialize the typing worker.

        Args:
            original_text: Original user text
            variations: List of AI-generated variations
            wpm: Typing speed in words per minute
            pause_range: Min and max pause duration
        """
        super().__init__()
        self.original_text = original_text
        self.variations = variations
        self.wpm = wpm
        self.pause_range = pause_range
        self._stop_requested = False
        self.engine = None
        self.controller = None

    def run(self):
        """Execute the typing sequence."""
        try:
            # Create typing engine
            self.engine = TypingEngine(
                wpm=self.wpm,
                pause_range=self.pause_range,
                typo_probability=0.20,
                deletion_probability=0.10
            )

            # Create sequence controller
            self.controller = TypingSequenceController(
                engine=self.engine,
                original_text=self.original_text,
                variations=self.variations
            )

            # Define callbacks
            def progress_callback(phase, total, name):
                self.progress.emit(phase, total, name)

            def status_callback(message):
                self.status.emit(message, "info")

            # Execute sequence
            self.status.emit("Starting typing sequence...", "info")
            success = self.controller.execute_sequence(
                progress_callback=progress_callback,
                status_callback=status_callback
            )

            if success:
                self.status.emit("Typing sequence completed successfully!", "success")
                self.finished.emit(True)
            else:
                self.status.emit("Typing sequence stopped", "warning")
                self.finished.emit(False)

        except Exception as e:
            self.status.emit(f"Error during typing: {str(e)}", "error")
            self.finished.emit(False)
        finally:
            self.controller = None
            self.engine = None

    def stop(self):
        """Request the worker to stop."""
        self._stop_requested = True
        if self.controller:
            self.controller.stop()
        elif self.engine:
            self.engine.stop()


class MainWindow(QMainWindow):
    """Main application window for the Typing Simulator."""

    def __init__(self, config_manager: ConfigManager):
        """
        Initialize the main window.

        Args:
            config_manager: Configuration manager instance
        """
        super().__init__()
        self.config = config_manager
        self.typing_worker: TypingWorker = None
        self.ai_generator: AITextGenerator = None

        self._init_ui()
        self._load_settings()
        self._apply_stylesheet()

    def _init_ui(self):
        """Initialize the user interface."""
        self.setWindowTitle("Human-like Typing Simulator")
        self.setMinimumSize(900, 700)

        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # Main layout
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(20, 20, 20, 20)
        main_layout.setSpacing(15)

        # Title
        title_label = QLabel("Human-like Typing Simulator")
        title_label.setObjectName("titleLabel")
        title_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        main_layout.addWidget(title_label)

        # Text Input Section
        text_group = self._create_text_input_section()
        main_layout.addWidget(text_group)

        # Settings Section
        settings_group = self._create_settings_section()
        main_layout.addWidget(settings_group)

        # Control Buttons
        control_layout = self._create_control_section()
        main_layout.addLayout(control_layout)

        # Countdown Label (hidden by default)
        self.countdown_label = CountdownLabel()
        self.countdown_label.hide()
        main_layout.addWidget(self.countdown_label)

        # Status Section
        status_group = self._create_status_section()
        main_layout.addWidget(status_group)

    def _create_text_input_section(self) -> QGroupBox:
        """Create the text input section."""
        group = QGroupBox("Original Text")
        layout = QVBoxLayout(group)

        # Text edit
        self.text_input = QTextEdit()
        self.text_input.setPlaceholderText(
            "Enter your text here...\n\n"
            "Example: Climate change represents the defining challenge of our generation. "
            "Rising global temperatures threaten ecosystems, economies, and communities worldwide."
        )
        self.text_input.setMinimumHeight(150)
        layout.addWidget(self.text_input)

        return group

    def _create_settings_section(self) -> QGroupBox:
        """Create the settings section."""
        group = QGroupBox("Settings")
        layout = QVBoxLayout(group)

        # API Key input
        self.api_key_input = ApiKeyInput()
        self.api_key_input.saveClicked.connect(self._save_api_key)
        layout.addWidget(self.api_key_input)

        # Add spacing
        layout.addSpacing(10)

        # Typing speed slider
        self.wpm_slider = LabeledSlider(
            "Typing Speed:",
            min_value=50,
            max_value=200,
            default_value=120,
            suffix=" WPM"
        )
        layout.addWidget(self.wpm_slider)

        # Pause range sliders
        self.pause_min_slider = FloatSlider(
            "Pause Min:",
            min_value=0.0,
            max_value=5.0,
            default_value=0.5,
            step=0.1,
            suffix="s"
        )
        layout.addWidget(self.pause_min_slider)

        self.pause_max_slider = FloatSlider(
            "Pause Max:",
            min_value=0.0,
            max_value=5.0,
            default_value=2.0,
            step=0.1,
            suffix="s"
        )
        layout.addWidget(self.pause_max_slider)

        # Number of variations slider
        self.variations_slider = LabeledSlider(
            "AI Variations:",
            min_value=1,
            max_value=5,
            default_value=3,
            suffix=" variations"
        )
        layout.addWidget(self.variations_slider)

        return group

    def _create_control_section(self) -> QHBoxLayout:
        """Create the control buttons section."""
        layout = QHBoxLayout()
        layout.addStretch()

        # Start button
        self.start_button = QPushButton("▶ Start Typing")
        self.start_button.setMinimumWidth(150)
        self.start_button.clicked.connect(self._start_typing)
        layout.addWidget(self.start_button)

        # Stop button
        self.stop_button = QPushButton("■ Stop")
        self.stop_button.setObjectName("stopButton")
        self.stop_button.setMinimumWidth(100)
        self.stop_button.setEnabled(False)
        self.stop_button.clicked.connect(self._stop_typing)
        layout.addWidget(self.stop_button)

        layout.addStretch()
        return layout

    def _create_status_section(self) -> QGroupBox:
        """Create the status and progress section."""
        group = QGroupBox("Status")
        layout = QVBoxLayout(group)

        # Status display
        self.status_display = StatusDisplay()
        layout.addWidget(self.status_display)

        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        layout.addWidget(self.progress_bar)

        return group

    def _apply_stylesheet(self):
        """Load and apply the QSS stylesheet."""
        try:
            # Get the path to styles.qss
            ui_dir = Path(__file__).parent
            qss_file = ui_dir / "styles.qss"

            if qss_file.exists():
                with open(qss_file, 'r', encoding='utf-8') as f:
                    self.setStyleSheet(f.read())
            else:
                print(f"Warning: Stylesheet not found at {qss_file}")
        except Exception as e:
            print(f"Error loading stylesheet: {e}")

    def _load_settings(self):
        """Load saved settings from config."""
        # Load API key
        api_key = self.config.get_api_key()
        if api_key:
            self.api_key_input.set_key(api_key)
            self.api_key_input.set_placeholder("API key loaded from config")

        # Load typing settings
        self.wpm_slider.setValue(self.config.get_typing_speed())

        pause_min, pause_max = self.config.get_pause_range()
        self.pause_min_slider.setValue(pause_min)
        self.pause_max_slider.setValue(pause_max)

        self.variations_slider.setValue(self.config.get_num_variations())

    def _save_api_key(self):
        """Save the API key to config."""
        api_key = self.api_key_input.get_key()

        if not api_key:
            QMessageBox.warning(
                self,
                "Empty API Key",
                "Please enter a valid API key before saving."
            )
            return

        # Validate format
        if not self.config.validate_api_key(api_key):
            reply = QMessageBox.question(
                self,
                "Unusual API Key Format",
                "The API key format doesn't match expected patterns. Save anyway?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )
            if reply != QMessageBox.StandardButton.Yes:
                return

        # Save to config
        if self.config.set_api_key(api_key):
            self.status_display.set_status("API key saved successfully", "success")
            QMessageBox.information(
                self,
                "Success",
                "API key has been saved securely."
            )
        else:
            self.status_display.set_status("Failed to save API key", "error")
            QMessageBox.critical(
                self,
                "Error",
                "Failed to save API key. Please try again."
            )

    def _start_typing(self):
        """Start the typing sequence."""
        # Get and validate inputs
        original_text = self.text_input.toPlainText().strip()
        if not original_text:
            QMessageBox.warning(
                self,
                "No Text",
                "Please enter some text to type."
            )
            return

        api_key = self.api_key_input.get_key()
        if not api_key:
            api_key = self.config.get_api_key()

        if not api_key:
            QMessageBox.warning(
                self,
                "No API Key",
                "Please enter and save your Gemini API key first."
            )
            return

        # Save current settings
        self.config.set_typing_speed(self.wpm_slider.value())
        self.config.set_pause_range(
            self.pause_min_slider.value(),
            self.pause_max_slider.value()
        )
        self.config.set_num_variations(self.variations_slider.value())

        # Disable controls
        self._set_controls_enabled(False)

        # Show countdown and start timer
        self.countdown_label.show()
        self._countdown_seconds = 5
        self._countdown_timer = QTimer()
        self._countdown_timer.timeout.connect(self._update_countdown)
        self._countdown_timer.start(1000)  # 1 second interval
        self._update_countdown()

    def _update_countdown(self):
        """Update countdown display."""
        if self._countdown_seconds > 0:
            self.countdown_label.set_countdown(self._countdown_seconds)
            self._countdown_seconds -= 1
        else:
            self._countdown_timer.stop()
            self.countdown_label.hide()
            self._begin_typing_sequence()

    def _begin_typing_sequence(self):
        """Begin the actual typing sequence after countdown."""
        # Show status
        self.status_display.set_status("Generating AI variations...", "info")
        QApplication.processEvents()  # Update UI

        try:
            # Initialize AI generator
            api_key = self.api_key_input.get_key() or self.config.get_api_key()
            self.ai_generator = AITextGenerator(api_key)

            # Test connection
            success, message = self.ai_generator.test_connection()
            if not success:
                self.status_display.set_status(f"API Error: {message}", "error")
                QMessageBox.critical(self, "API Error", message)
                self._set_controls_enabled(True)
                return

            # Generate variations
            original_text = self.text_input.toPlainText().strip()
            num_variations = self.variations_slider.value()

            variations = self.ai_generator.generate_variations(
                original_text,
                num_variations
            )

            if not variations:
                raise Exception("Failed to generate variations")

            self.status_display.set_status(
                f"Generated {len(variations)} variations. Starting typing...",
                "success"
            )

            # Create and start worker thread
            self.typing_worker = TypingWorker(
                original_text=original_text,
                variations=variations,
                wpm=self.wpm_slider.value(),
                pause_range=(
                    self.pause_min_slider.value(),
                    self.pause_max_slider.value()
                )
            )

            # Connect signals
            self.typing_worker.progress.connect(self._update_progress)
            self.typing_worker.status.connect(self._update_status)
            self.typing_worker.finished.connect(self._typing_finished)

            # Start typing
            self.typing_worker.start()

        except Exception as e:
            self.status_display.set_status(f"Error: {str(e)}", "error")
            QMessageBox.critical(
                self,
                "Error",
                f"Failed to start typing sequence:\n{str(e)}"
            )
            self._set_controls_enabled(True)

    def _stop_typing(self):
        """Stop the typing sequence."""
        if self.typing_worker and self.typing_worker.isRunning():
            self.status_display.set_status("Stopping...", "warning")
            self.typing_worker.stop()

    def _update_progress(self, current_phase: int, total_phases: int, phase_name: str):
        """Update progress bar and status."""
        progress = int((current_phase / total_phases) * 100)
        self.progress_bar.setValue(progress)
        self.status_display.set_status(f"Phase {current_phase}/{total_phases}: {phase_name}", "info")

    def _update_status(self, message: str, status_type: str):
        """Update status display."""
        self.status_display.set_status(message, status_type)

    def _typing_finished(self, success: bool):
        """Handle typing sequence completion."""
        self.typing_worker = None
        self._set_controls_enabled(True)
        self.progress_bar.setValue(100 if success else 0)

        if success:
            self.status_display.set_status("Typing completed successfully!", "success")
        else:
            self.status_display.set_status("Typing stopped or failed", "warning")

    def _set_controls_enabled(self, enabled: bool):
        """Enable or disable controls during typing."""
        self.start_button.setEnabled(enabled)
        self.stop_button.setEnabled(not enabled)
        self.text_input.setEnabled(enabled)
        self.api_key_input.setEnabled(enabled)
        self.wpm_slider.setEnabled(enabled)
        self.pause_min_slider.setEnabled(enabled)
        self.pause_max_slider.setEnabled(enabled)
        self.variations_slider.setEnabled(enabled)

    def closeEvent(self, event):
        """Handle window close event."""
        # Stop typing if in progress
        if self.typing_worker and self.typing_worker.isRunning():
            reply = QMessageBox.question(
                self,
                "Typing in Progress",
                "Typing is currently in progress. Stop and exit?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No
            )

            if reply == QMessageBox.StandardButton.Yes:
                self._stop_typing()
                event.accept()
            else:
                event.ignore()
        else:
            event.accept()
