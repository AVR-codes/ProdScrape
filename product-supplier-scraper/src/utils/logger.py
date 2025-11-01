"""
Logging configuration utility for the product supplier scraper.
"""
import logging
import os
from logging.handlers import RotatingFileHandler
from pathlib import Path
import yaml
from typing import Optional


def _load_settings() -> dict:
    """Load settings from config/settings.yaml."""
    try:
        config_path = Path(__file__).parent.parent.parent / \
            "config" / "settings.yaml"
        with open(config_path, 'r', encoding='utf-8') as file:
            return yaml.safe_load(file)
    except (FileNotFoundError, yaml.YAMLError) as e:
        # Fallback to default settings if config file is not found or invalid
        print(
            f"Warning: Could not load settings.yaml: {e}. Using default logging settings.")
        return {
            'enable_logging': True,
            'log_level': 'INFO'
        }


def _create_logs_directory() -> Path:
    """Create logs directory if it doesn't exist."""
    logs_dir = Path(__file__).parent.parent.parent / "logs"
    logs_dir.mkdir(exist_ok=True)
    return logs_dir


def _get_log_level(level_string: str) -> int:
    """Convert string log level to logging constant."""
    level_mapping = {
        'DEBUG': logging.DEBUG,
        'INFO': logging.INFO,
        'WARNING': logging.WARNING,
        'ERROR': logging.ERROR,
        'CRITICAL': logging.CRITICAL
    }
    return level_mapping.get(level_string.upper(), logging.INFO)


def get_logger(name: Optional[str] = None) -> logging.Logger:
    """
    Get a configured logger instance.

    Args:
        name: Logger name. If None, uses the calling module's name.

    Returns:
        logging.Logger: Configured logger instance
    """
    # Load settings
    settings = _load_settings()

    # If logging is disabled, return a null logger
    if not settings.get('enable_logging', True):
        logger = logging.getLogger(name or __name__)
        logger.addHandler(logging.NullHandler())
        return logger

    # Create logger
    logger_name = name or __name__
    logger = logging.getLogger(logger_name)

    # Prevent adding handlers multiple times
    if logger.handlers:
        return logger

    # Set log level
    log_level = _get_log_level(settings.get('log_level', 'INFO'))
    logger.setLevel(log_level)

    # Create formatter
    formatter = logging.Formatter(
        fmt='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )

    # Create logs directory
    logs_dir = _create_logs_directory()
    log_file_path = logs_dir / "scraper.log"

    # Create file handler with rotation
    file_handler = RotatingFileHandler(
        filename=log_file_path,
        maxBytes=10 * 1024 * 1024,  # 10MB
        backupCount=5,
        encoding='utf-8'
    )
    file_handler.setLevel(log_level)
    file_handler.setFormatter(formatter)

    # Create console handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(log_level)
    console_handler.setFormatter(formatter)

    # Add handlers to logger
    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    # Prevent propagation to root logger to avoid duplicate messages
    logger.propagate = False

    return logger


def setup_logging(log_level: Optional[str] = None) -> None:
    """
    Setup global logging configuration.

    Args:
        log_level: Override log level from settings
    """
    settings = _load_settings()

    if not settings.get('enable_logging', True):
        logging.disable(logging.CRITICAL)
        return

    # Use provided log level or fall back to settings
    level = log_level or settings.get('log_level', 'INFO')

    # Create logs directory
    logs_dir = _create_logs_directory()
    log_file_path = logs_dir / "scraper.log"

    # Configure root logger
    logging.basicConfig(
        level=_get_log_level(level),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S',
        handlers=[
            RotatingFileHandler(
                filename=log_file_path,
                maxBytes=10 * 1024 * 1024,  # 10MB
                backupCount=5,
                encoding='utf-8'
            ),
            logging.StreamHandler()
        ]
    )


# Create a default logger for this module
logger = get_logger(__name__)
