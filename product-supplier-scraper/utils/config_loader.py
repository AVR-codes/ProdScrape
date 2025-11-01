"""
Configuration loader for the web scraper project.

This module provides functions to load, validate, and access configuration settings.
It supports environment variable overrides and provides type-safe access to config values.
"""

import os
import sys
from pathlib import Path
from typing import Dict, List, Any, Optional
import logging

# Try to import decouple for environment variable support
try:
    from decouple import config as env_config, Csv
    DECOUPLE_AVAILABLE = True
except ImportError:
    DECOUPLE_AVAILABLE = False
    logging.warning(
        "python-decouple not installed. Environment variable support limited.")

# Import default configuration
try:
    from config import ALL_SETTINGS, SCRAPERS, USER_AGENTS
except ImportError:
    # If running from different directory, try to import from parent
    sys.path.insert(0, str(Path(__file__).parent.parent))
    from config import ALL_SETTINGS, SCRAPERS, USER_AGENTS


class ConfigurationError(Exception):
    """Raised when configuration is invalid or missing required fields."""
    pass


class ConfigLoader:
    """
    Configuration loader with validation and environment variable support.

    This class loads configuration from config.py and allows overrides from
    environment variables. It also validates the configuration to ensure all
    required fields are present.
    """

    def __init__(self, config_dict: Optional[Dict[str, Any]] = None):
        """
        Initialize the configuration loader.

        Args:
            config_dict: Optional pre-loaded configuration dictionary.
                        If None, loads from default config.py
        """
        self._config = config_dict if config_dict is not None else ALL_SETTINGS.copy()
        self._apply_env_overrides()
        self._validate_config()

    def _apply_env_overrides(self) -> None:
        """Apply environment variable overrides to configuration."""
        # Override scraper settings from environment
        for scraper_name in self._config.get('scrapers', {}).keys():
            env_key = f'{scraper_name.upper()}_ENABLED'
            if DECOUPLE_AVAILABLE:
                enabled = env_config(env_key, default=None, cast=bool)
            else:
                enabled = os.getenv(env_key)
                if enabled is not None:
                    enabled = enabled.lower() in ('true', '1', 'yes')

            if enabled is not None:
                self._config['scrapers'][scraper_name]['enabled'] = enabled

        # Override rate limiting settings
        if DECOUPLE_AVAILABLE:
            min_delay = env_config(
                'RATE_LIMIT_MIN_DELAY', default=None, cast=int)
            max_delay = env_config(
                'RATE_LIMIT_MAX_DELAY', default=None, cast=int)
        else:
            min_delay = os.getenv('RATE_LIMIT_MIN_DELAY')
            max_delay = os.getenv('RATE_LIMIT_MAX_DELAY')
            if min_delay:
                min_delay = int(min_delay)
            if max_delay:
                max_delay = int(max_delay)

        if min_delay is not None:
            self._config['rate_limiting']['min_delay'] = min_delay
        if max_delay is not None:
            self._config['rate_limiting']['max_delay'] = max_delay

        # Override logging level
        if DECOUPLE_AVAILABLE:
            log_level = env_config('LOG_LEVEL', default=None)
        else:
            log_level = os.getenv('LOG_LEVEL')

        if log_level is not None:
            self._config['logging']['log_level'] = log_level.upper()

        # Override output directory
        if DECOUPLE_AVAILABLE:
            output_dir = env_config('OUTPUT_DIR', default=None)
        else:
            output_dir = os.getenv('OUTPUT_DIR')

        if output_dir is not None:
            self._config['output']['output_dir'] = output_dir

        # Override debug mode
        if DECOUPLE_AVAILABLE:
            debug_mode = env_config('DEBUG_MODE', default=None, cast=bool)
        else:
            debug_mode = os.getenv('DEBUG_MODE')
            if debug_mode is not None:
                debug_mode = debug_mode.lower() in ('true', '1', 'yes')

        if debug_mode is not None:
            self._config['debug']['debug_mode'] = debug_mode

    def _validate_config(self) -> None:
        """
        Validate configuration to ensure all required fields are present.

        Raises:
            ConfigurationError: If configuration is invalid or missing required fields.
        """
        # Check required top-level keys
        required_keys = ['scrapers', 'rate_limiting',
                         'request', 'output', 'logging']
        for key in required_keys:
            if key not in self._config:
                raise ConfigurationError(
                    f"Missing required configuration section: '{key}'")

        # Validate scrapers configuration
        if not self._config['scrapers']:
            raise ConfigurationError("No scrapers configured")

        for scraper_name, scraper_config in self._config['scrapers'].items():
            if 'enabled' not in scraper_config:
                raise ConfigurationError(
                    f"Scraper '{scraper_name}' missing 'enabled' field")
            if 'priority' not in scraper_config:
                raise ConfigurationError(
                    f"Scraper '{scraper_name}' missing 'priority' field")

        # Validate rate limiting settings
        rate_limiting = self._config['rate_limiting']
        if rate_limiting['min_delay'] >= rate_limiting['max_delay']:
            raise ConfigurationError(
                f"min_delay ({rate_limiting['min_delay']}) must be less than "
                f"max_delay ({rate_limiting['max_delay']})"
            )

        # Validate request settings
        request_settings = self._config['request']
        if request_settings['timeout'] <= 0:
            raise ConfigurationError("Request timeout must be positive")
        if request_settings['max_retries'] < 0:
            raise ConfigurationError("max_retries cannot be negative")
        if len(request_settings['retry_backoff']) != request_settings['max_retries']:
            raise ConfigurationError(
                f"retry_backoff list length ({len(request_settings['retry_backoff'])}) "
                f"must match max_retries ({request_settings['max_retries']})"
            )

        # Validate output settings
        output_settings = self._config['output']
        if not output_settings['output_dir']:
            raise ConfigurationError("output_dir cannot be empty")

        # Validate logging settings
        logging_settings = self._config['logging']
        valid_log_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
        if logging_settings['log_level'] not in valid_log_levels:
            raise ConfigurationError(
                f"Invalid log_level: {logging_settings['log_level']}. "
                f"Must be one of: {valid_log_levels}"
            )

    def get_config(self) -> Dict[str, Any]:
        """
        Get the full configuration dictionary.

        Returns:
            Complete configuration dictionary with all settings.
        """
        return self._config.copy()

    def get_scrapers_config(self) -> Dict[str, Dict[str, Any]]:
        """
        Get all scraper configurations.

        Returns:
            Dictionary mapping scraper names to their configuration dictionaries.
        """
        return self._config['scrapers'].copy()

    def get_scraper_settings(self, scraper_name: str) -> Dict[str, Any]:
        """
        Get configuration settings for a specific scraper.

        Args:
            scraper_name: Name of the scraper (e.g., 'exportersindia', 'indiamart')

        Returns:
            Configuration dictionary for the specified scraper.

        Raises:
            ConfigurationError: If scraper not found in configuration.
        """
        if scraper_name not in self._config['scrapers']:
            raise ConfigurationError(
                f"Scraper '{scraper_name}' not found in configuration")

        return self._config['scrapers'][scraper_name].copy()

    def get_enabled_scrapers(self) -> List[str]:
        """
        Get list of enabled scraper names.

        Returns:
            List of scraper names that are enabled in configuration.
        """
        return [
            name for name, config in self._config['scrapers'].items()
            if config.get('enabled', False)
        ]

    def get_scrapers_by_priority(self) -> List[str]:
        """
        Get list of enabled scrapers sorted by priority (lowest number = highest priority).

        Returns:
            List of enabled scraper names sorted by priority.
        """
        enabled = self.get_enabled_scrapers()
        return sorted(
            enabled,
            key=lambda name: self._config['scrapers'][name].get(
                'priority', 999)
        )

    def is_scraper_enabled(self, scraper_name: str) -> bool:
        """
        Check if a scraper is enabled.

        Args:
            scraper_name: Name of the scraper to check

        Returns:
            True if scraper exists and is enabled, False otherwise.
        """
        return (
            scraper_name in self._config['scrapers'] and
            self._config['scrapers'][scraper_name].get('enabled', False)
        )

    def get_rate_limiting_settings(self) -> Dict[str, Any]:
        """
        Get rate limiting settings.

        Returns:
            Dictionary with rate limiting configuration.
        """
        return self._config['rate_limiting'].copy()

    def get_request_settings(self) -> Dict[str, Any]:
        """
        Get request settings.

        Returns:
            Dictionary with request configuration.
        """
        return self._config['request'].copy()

    def get_output_settings(self) -> Dict[str, Any]:
        """
        Get output settings.

        Returns:
            Dictionary with output configuration.
        """
        return self._config['output'].copy()

    def get_logging_settings(self) -> Dict[str, Any]:
        """
        Get logging settings.

        Returns:
            Dictionary with logging configuration.
        """
        return self._config['logging'].copy()

    def get_user_agents(self) -> List[str]:
        """
        Get list of user agents.

        Returns:
            List of user agent strings for rotation.
        """
        return self._config.get('user_agents', USER_AGENTS).copy()

    def get_validation_settings(self) -> Dict[str, Any]:
        """
        Get data validation settings.

        Returns:
            Dictionary with validation configuration.
        """
        return self._config.get('validation', {}).copy()

    def get_debug_settings(self) -> Dict[str, Any]:
        """
        Get debug settings.

        Returns:
            Dictionary with debug configuration.
        """
        return self._config.get('debug', {}).copy()

    def is_debug_mode(self) -> bool:
        """
        Check if debug mode is enabled.

        Returns:
            True if debug mode is enabled, False otherwise.
        """
        return self._config.get('debug', {}).get('debug_mode', False)


# =============================================================================
# CONVENIENCE FUNCTIONS
# =============================================================================

# Global config loader instance
_config_loader: Optional[ConfigLoader] = None


def get_config_loader() -> ConfigLoader:
    """
    Get or create the global configuration loader instance.

    Returns:
        Singleton ConfigLoader instance.
    """
    global _config_loader
    if _config_loader is None:
        _config_loader = ConfigLoader()
    return _config_loader


def load_config() -> Dict[str, Any]:
    """
    Load and return the complete configuration dictionary.

    This is the main entry point for loading configuration.
    Configuration is loaded from config.py with optional overrides
    from environment variables.

    Returns:
        Complete configuration dictionary with all settings.

    Example:
        >>> config = load_config()
        >>> print(config['scrapers']['exportersindia']['enabled'])
        True
    """
    loader = get_config_loader()
    return loader.get_config()


def get_enabled_scrapers() -> List[str]:
    """
    Get list of enabled scraper names.

    Returns:
        List of scraper names that are enabled in configuration.

    Example:
        >>> scrapers = get_enabled_scrapers()
        >>> print(scrapers)
        ['exportersindia', 'indiamart']
    """
    loader = get_config_loader()
    return loader.get_enabled_scrapers()


def get_scraper_settings(scraper_name: str) -> Dict[str, Any]:
    """
    Get configuration settings for a specific scraper.

    Args:
        scraper_name: Name of the scraper (e.g., 'exportersindia', 'indiamart')

    Returns:
        Configuration dictionary for the specified scraper.

    Raises:
        ConfigurationError: If scraper not found in configuration.

    Example:
        >>> settings = get_scraper_settings('exportersindia')
        >>> print(settings['max_results'])
        100
    """
    loader = get_config_loader()
    return loader.get_scraper_settings(scraper_name)


def get_scrapers_by_priority() -> List[str]:
    """
    Get list of enabled scrapers sorted by priority.

    Returns:
        List of enabled scraper names sorted by priority (lower number = higher priority).

    Example:
        >>> scrapers = get_scrapers_by_priority()
        >>> print(scrapers)
        ['exportersindia', 'indiamart']  # exportersindia has priority 1, indiamart has priority 2
    """
    loader = get_config_loader()
    return loader.get_scrapers_by_priority()


def is_scraper_enabled(scraper_name: str) -> bool:
    """
    Check if a specific scraper is enabled.

    Args:
        scraper_name: Name of the scraper to check

    Returns:
        True if scraper exists and is enabled, False otherwise.

    Example:
        >>> if is_scraper_enabled('exportersindia'):
        ...     print("ExportersIndia scraper is enabled")
    """
    loader = get_config_loader()
    return loader.is_scraper_enabled(scraper_name)


def validate_config() -> bool:
    """
    Validate the configuration.

    Returns:
        True if configuration is valid.

    Raises:
        ConfigurationError: If configuration is invalid.

    Example:
        >>> try:
        ...     validate_config()
        ...     print("Configuration is valid")
        ... except ConfigurationError as e:
        ...     print(f"Configuration error: {e}")
    """
    try:
        ConfigLoader()  # This will validate during initialization
        return True
    except ConfigurationError:
        raise


# =============================================================================
# MODULE INITIALIZATION
# =============================================================================

if __name__ == "__main__":
    # Self-test when run as script
    try:
        print("Loading configuration...")
        config = load_config()
        print("✓ Configuration loaded successfully\n")

        print("Enabled scrapers:")
        for scraper in get_enabled_scrapers():
            settings = get_scraper_settings(scraper)
            print(
                f"  - {scraper} (priority: {settings['priority']}, max_results: {settings['max_results']})")

        print("\nRate limiting:")
        rate_limit = get_config_loader().get_rate_limiting_settings()
        print(f"  - Min delay: {rate_limit['min_delay']}s")
        print(f"  - Max delay: {rate_limit['max_delay']}s")

        print("\nRequest settings:")
        request = get_config_loader().get_request_settings()
        print(f"  - Timeout: {request['timeout']}s")
        print(f"  - Max retries: {request['max_retries']}")
        print(f"  - Retry backoff: {request['retry_backoff']}")

        print("\nOutput settings:")
        output = get_config_loader().get_output_settings()
        print(f"  - Output directory: {output['output_dir']}")
        print(f"  - Add timestamp: {output['add_timestamp']}")

        print("\nLogging settings:")
        logging_cfg = get_config_loader().get_logging_settings()
        print(f"  - Log level: {logging_cfg['log_level']}")
        print(f"  - Log directory: {logging_cfg['log_dir']}")

        print("\n✓ All configuration checks passed!")

    except ConfigurationError as e:
        print(f"✗ Configuration error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"✗ Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
