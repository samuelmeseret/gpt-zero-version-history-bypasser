"""
Configuration Manager for Typing Simulator.
Handles secure storage and retrieval of settings including encrypted API keys.
"""

import json
import os
from pathlib import Path
from typing import Optional, Dict, Any
from cryptography.fernet import Fernet
import base64
import hashlib


class ConfigManager:
    """Manages application configuration with encrypted API key storage."""

    def __init__(self, config_dir: Optional[str] = None):
        """
        Initialize the configuration manager.

        Args:
            config_dir: Directory to store config files. Defaults to user's home directory.
        """
        if config_dir is None:
            self.config_dir = Path.home() / ".typing_simulator"
        else:
            self.config_dir = Path(config_dir)

        self.config_dir.mkdir(parents=True, exist_ok=True)
        self.config_file = self.config_dir / "config.json"
        self.key_file = self.config_dir / ".key"

        self._cipher = self._get_or_create_cipher()
        self._config: Dict[str, Any] = self._load_config()

    def _get_or_create_cipher(self) -> Fernet:
        """
        Get or create encryption cipher for API key storage.
        Uses a machine-specific key stored in a hidden file.

        Returns:
            Fernet cipher instance
        """
        if self.key_file.exists():
            with open(self.key_file, 'rb') as f:
                key = f.read()
        else:
            # Generate a new encryption key
            key = Fernet.generate_key()
            with open(self.key_file, 'wb') as f:
                f.write(key)
            # Make the key file hidden on Windows
            if os.name == 'nt':
                import ctypes
                ctypes.windll.kernel32.SetFileAttributesW(str(self.key_file), 2)

        return Fernet(key)

    def _load_config(self) -> Dict[str, Any]:
        """
        Load configuration from file.

        Returns:
            Configuration dictionary with default values if file doesn't exist
        """
        default_config = {
            "typing_speed_wpm": 120,
            "pause_min_seconds": 0.5,
            "pause_max_seconds": 2.0,
            "num_variations": 3,
            "api_key_encrypted": None,
            "theme": "dark",
            "window_geometry": None
        }

        if not self.config_file.exists():
            return default_config

        try:
            with open(self.config_file, 'r', encoding='utf-8') as f:
                loaded_config = json.load(f)
                # Merge with defaults to handle new settings
                return {**default_config, **loaded_config}
        except (json.JSONDecodeError, IOError) as e:
            print(f"Warning: Could not load config file: {e}")
            return default_config

    def save_config(self) -> bool:
        """
        Save current configuration to file.

        Returns:
            True if successful, False otherwise
        """
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(self._config, f, indent=2)
            return True
        except IOError as e:
            print(f"Error saving config: {e}")
            return False

    def get_api_key(self) -> Optional[str]:
        """
        Retrieve and decrypt the stored API key.

        Returns:
            Decrypted API key or None if not set
        """
        encrypted_key = self._config.get("api_key_encrypted")
        if not encrypted_key:
            return None

        try:
            decrypted = self._cipher.decrypt(encrypted_key.encode())
            return decrypted.decode()
        except Exception as e:
            print(f"Error decrypting API key: {e}")
            return None

    def set_api_key(self, api_key: str) -> bool:
        """
        Encrypt and store the API key.

        Args:
            api_key: The API key to store

        Returns:
            True if successful, False otherwise
        """
        try:
            encrypted = self._cipher.encrypt(api_key.encode())
            self._config["api_key_encrypted"] = encrypted.decode()
            return self.save_config()
        except Exception as e:
            print(f"Error encrypting API key: {e}")
            return False

    def get(self, key: str, default: Any = None) -> Any:
        """
        Get a configuration value.

        Args:
            key: Configuration key
            default: Default value if key doesn't exist

        Returns:
            Configuration value or default
        """
        return self._config.get(key, default)

    def set(self, key: str, value: Any) -> bool:
        """
        Set a configuration value and save.

        Args:
            key: Configuration key
            value: Value to set

        Returns:
            True if successful, False otherwise
        """
        self._config[key] = value
        return self.save_config()

    def get_typing_speed(self) -> int:
        """Get typing speed in WPM."""
        return self._config.get("typing_speed_wpm", 120)

    def set_typing_speed(self, wpm: int) -> bool:
        """Set typing speed in WPM."""
        return self.set("typing_speed_wpm", wpm)

    def get_pause_range(self) -> tuple[float, float]:
        """Get pause range as (min, max) in seconds."""
        return (
            self._config.get("pause_min_seconds", 0.5),
            self._config.get("pause_max_seconds", 2.0)
        )

    def set_pause_range(self, min_seconds: float, max_seconds: float) -> bool:
        """Set pause range in seconds."""
        self._config["pause_min_seconds"] = min_seconds
        self._config["pause_max_seconds"] = max_seconds
        return self.save_config()

    def get_num_variations(self) -> int:
        """Get number of AI variations to generate."""
        return self._config.get("num_variations", 3)

    def set_num_variations(self, num: int) -> bool:
        """Set number of AI variations to generate."""
        return self.set("num_variations", num)

    def validate_api_key(self, api_key: str) -> bool:
        """
        Validate API key format (basic check).

        Args:
            api_key: API key to validate

        Returns:
            True if format appears valid
        """
        # Gemini API keys typically start with "AIza" and are 39 characters
        if not api_key:
            return False

        # Basic validation - should be a reasonable length alphanumeric string
        if len(api_key) < 20:
            return False

        # Check for common patterns in Google API keys
        if api_key.startswith("AIza"):
            return True

        # Allow other formats but ensure it's not empty or too short
        return len(api_key) >= 30

    def clear_api_key(self) -> bool:
        """Clear the stored API key."""
        self._config["api_key_encrypted"] = None
        return self.save_config()


# Singleton instance for easy access
_config_manager: Optional[ConfigManager] = None


def get_config_manager() -> ConfigManager:
    """
    Get the global ConfigManager instance (singleton pattern).

    Returns:
        ConfigManager instance
    """
    global _config_manager
    if _config_manager is None:
        _config_manager = ConfigManager()
    return _config_manager
