"""
Typing Simulator - Main Entry Point
A professional PyQt6 application for realistic human-like typing simulation.

Features:
- AI-powered text variations using Google Gemini
- Realistic typing with typos, pauses, and corrections
- Beautiful dark theme UI
- Secure API key storage
- Configurable typing speed and behavior

Author: Claude Code
License: MIT
"""

import sys
from PyQt6.QtWidgets import QApplication, QMessageBox
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont

from config_manager import ConfigManager
from ui.main_window import MainWindow


def setup_application():
    """
    Set up the QApplication with appropriate settings.

    Returns:
        QApplication instance
    """
    # Enable high DPI scaling
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication(sys.argv)

    # Set application metadata
    app.setApplicationName("Typing Simulator")
    app.setOrganizationName("TypingSimulator")
    app.setApplicationVersion("1.0.0")

    # Set default font
    font = QFont("Segoe UI", 10)
    app.setFont(font)

    return app


def show_welcome_message():
    """Show a welcome message on first run."""
    msg_box = QMessageBox()
    msg_box.setWindowTitle("Welcome to Typing Simulator")
    msg_box.setText("Welcome to Human-like Typing Simulator!")
    msg_box.setInformativeText(
        "This application simulates realistic human typing with AI-generated text variations.\n\n"
        "To get started:\n"
        "1. Get a free Google Gemini API key from https://makersuite.google.com/app/apikey\n"
        "2. Enter your API key and click Save\n"
        "3. Type or paste your text\n"
        "4. Click 'Start Typing' and switch to your target window\n\n"
        "The app will type with realistic variations, typos, and pauses!"
    )
    msg_box.setIcon(QMessageBox.Icon.Information)
    msg_box.exec()


def main():
    """
    Main application entry point.
    """
    try:
        # Create application
        app = setup_application()

        # Initialize config manager
        config = ConfigManager()

        # Check if this is first run (no API key set)
        if not config.get_api_key():
            show_welcome_message()

        # Create and show main window
        window = MainWindow(config)
        window.show()

        # Start event loop
        sys.exit(app.exec())

    except Exception as e:
        # Show critical error dialog
        error_app = QApplication(sys.argv) if not QApplication.instance() else QApplication.instance()
        QMessageBox.critical(
            None,
            "Critical Error",
            f"An error occurred while starting the application:\n\n{str(e)}\n\n"
            "Please check your installation and try again."
        )
        sys.exit(1)


if __name__ == "__main__":
    main()
