"""
Configuration utility for loading and managing YAML configuration files.
"""
import yaml
from pathlib import Path
from typing import Any, Dict, Optional
from .logger import get_logger


class Config:
    """
    Singleton configuration manager for loading YAML config files.
    """
    _instance: Optional['Config'] = None
    _initialized: bool = False

    def __new__(cls) -> 'Config':
        """Ensure only one instance exists (Singleton pattern)."""
        if cls._instance is None:
            cls._instance = super(Config, cls).__new__(cls)
        return cls._instance

    def __init__(self):
        """Initialize configuration manager."""
        if not self._initialized:
            self.logger = get_logger(__name__)
            self._settings_cache: Optional[Dict[str, Any]] = None
            self._scraper_config_cache: Optional[Dict[str, Any]] = None
            self._config_dir = Path(__file__).parent.parent.parent / "config"
            self._load_configs()
            Config._initialized = True

    def _load_configs(self) -> None:
        """Load all configuration files."""
        self._load_settings()
        self._load_scraper_config()

    def _load_settings(self) -> None:
        """Load settings.yaml configuration file."""
        settings_path = self._config_dir / "settings.yaml"

        try:
            if not settings_path.exists():
                self.logger.error(f"Settings file not found: {settings_path}")
                self._settings_cache = self._get_default_settings()
                return

            with open(settings_path, 'r', encoding='utf-8') as file:
                self._settings_cache = yaml.safe_load(file)
                self.logger.info(
                    f"Settings loaded successfully from {settings_path}")

        except yaml.YAMLError as e:
            self.logger.error(f"Error parsing settings.yaml: {e}")
            self._settings_cache = self._get_default_settings()
        except Exception as e:
            self.logger.error(f"Unexpected error loading settings.yaml: {e}")
            self._settings_cache = self._get_default_settings()

    def _load_scraper_config(self) -> None:
        """Load scraper_config.yaml configuration file."""
        scraper_config_path = self._config_dir / "scraper_config.yaml"

        try:
            if not scraper_config_path.exists():
                self.logger.error(
                    f"Scraper config file not found: {scraper_config_path}")
                self._scraper_config_cache = self._get_default_scraper_config()
                return

            with open(scraper_config_path, 'r', encoding='utf-8') as file:
                self._scraper_config_cache = yaml.safe_load(file)
                self.logger.info(
                    f"Scraper config loaded successfully from {scraper_config_path}")

        except yaml.YAMLError as e:
            self.logger.error(f"Error parsing scraper_config.yaml: {e}")
            self._scraper_config_cache = self._get_default_scraper_config()
        except Exception as e:
            self.logger.error(
                f"Unexpected error loading scraper_config.yaml: {e}")
            self._scraper_config_cache = self._get_default_scraper_config()

    def _get_default_settings(self) -> Dict[str, Any]:
        """Return default settings if config file is not available."""
        return {
            'request_timeout': 30,
            'default_rate_limit': 2,
            'max_retries': 3,
            'user_agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'enable_logging': True,
            'log_level': 'INFO',
            'output_format': ['CSV', 'Excel'],
            'max_results_per_source': 100,
            'concurrent_requests': 1,
            'verify_ssl': True,
            'follow_redirects': True
        }

    def _get_default_scraper_config(self) -> Dict[str, Any]:
        """Return default scraper configuration if config file is not available."""
        return {
            'scrapers': {
                'indiamart': {'enabled': False},
                'indiantradeportal': {'enabled': False},
                'dgft': {'enabled': False}
            }
        }

    def get_setting(self, key: str, default: Any = None) -> Any:
        """
        Get a setting value by key.

        Args:
            key: Setting key (supports dot notation for nested values)
            default: Default value if key is not found

        Returns:
            Any: Setting value or default
        """
        if self._settings_cache is None:
            self.logger.warning("Settings not loaded, returning default value")
            return default

        # Support dot notation for nested keys
        keys = key.split('.')
        value = self._settings_cache

        try:
            for k in keys:
                value = value[k]
            return value
        except (KeyError, TypeError):
            self.logger.warning(
                f"Setting '{key}' not found, returning default: {default}")
            return default

    def get_scraper_config(self, scraper_name: str) -> Optional[Dict[str, Any]]:
        """
        Get configuration for a specific scraper.

        Args:
            scraper_name: Name of the scraper (e.g., 'indiamart', 'dgft')

        Returns:
            Dict[str, Any]: Scraper configuration or None if not found
        """
        if self._scraper_config_cache is None:
            self.logger.warning("Scraper config not loaded")
            return None

        scrapers = self._scraper_config_cache.get('scrapers', {})
        config = scrapers.get(scraper_name)

        if config is None:
            self.logger.warning(
                f"Configuration for scraper '{scraper_name}' not found")
            return None

        return config

    def get_all_scrapers(self) -> Dict[str, Dict[str, Any]]:
        """
        Get configuration for all scrapers.

        Returns:
            Dict[str, Dict[str, Any]]: All scraper configurations
        """
        if self._scraper_config_cache is None:
            self.logger.warning("Scraper config not loaded")
            return {}

        return self._scraper_config_cache.get('scrapers', {})

    def get_enabled_scrapers(self) -> Dict[str, Dict[str, Any]]:
        """
        Get configuration for all enabled scrapers.

        Returns:
            Dict[str, Dict[str, Any]]: Enabled scraper configurations
        """
        all_scrapers = self.get_all_scrapers()
        return {
            name: config for name, config in all_scrapers.items()
            if config.get('enabled', False)
        }

    def reload(self) -> None:
        """Reload all configuration files."""
        self.logger.info("Reloading configuration files")
        self._settings_cache = None
        self._scraper_config_cache = None
        self._load_configs()

    def is_scraper_enabled(self, scraper_name: str) -> bool:
        """
        Check if a scraper is enabled.

        Args:
            scraper_name: Name of the scraper

        Returns:
            bool: True if scraper is enabled, False otherwise
        """
        config = self.get_scraper_config(scraper_name)
        return config.get('enabled', False) if config else False


# Global instance - use this for accessing configuration
config = Config()
