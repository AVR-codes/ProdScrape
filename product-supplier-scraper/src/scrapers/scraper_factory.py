"""
ScraperFactory implementing the Factory design pattern for creating and managing scraper instances.

This factory provides a centralized way to create, manage, and configure web scrapers
for different B2B platforms and government portals. It supports dynamic registration
of new scrapers and configuration-based enabling/disabling of scrapers.

The Factory pattern benefits:
- Centralized scraper creation logic
- Easy addition of new scrapers
- Configuration-driven scraper management
- Type safety with proper inheritance checking
- Comprehensive logging and error handling

Usage Examples:
    # Create a specific scraper
    scraper = ScraperFactory.create_scraper('indiamart')
    
    # Get all available scraper names
    available = ScraperFactory.get_available_scrapers()
    
    # Create only enabled scrapers
    enabled_scrapers = ScraperFactory.create_all_enabled()
    
    # Register a new scraper dynamically
    ScraperFactory.register_scraper('new_site', NewSiteScraper)
"""

from typing import Dict, List, Optional
from ..utils import get_logger, Config
from .base_scraper import BaseScraper
from .selenium_indiamart_scraper import SeleniumIndiamartScraper
from .exportersindia_scraper import ExportersIndiaScraper


class ScraperFactory:
    """
    Factory class for creating and managing web scraper instances.

    This factory implements the Factory design pattern to provide centralized
    scraper creation and management. It maintains a registry of available
    scrapers and provides methods for creating instances, checking availability,
    and managing enabled scrapers based on configuration.

    The factory supports:
    - Static scraper registry with built-in scrapers
    - Dynamic scraper registration for extensibility
    - Configuration-based enabling/disabling
    - Type safety with BaseScraper inheritance checking
    - Comprehensive error handling and logging

    Attributes:
        _scraper_registry: Class-level dictionary mapping scraper names to classes
    """

    # Class-level scraper registry - Production scrapers only
    _scraper_registry: Dict[str, type] = {
        'indiamart_selenium': SeleniumIndiamartScraper,
        'exportersindia': ExportersIndiaScraper,
    }

    @staticmethod
    def create_scraper(scraper_name: str) -> BaseScraper:
        """
        Create a scraper instance by name.

        This method looks up the scraper class in the registry and creates
        a new instance. It provides proper error handling for unknown scrapers
        and logs the creation process.

        Args:
            scraper_name: Name of the scraper to create (e.g., 'indiamart', 'tradeindia')

        Returns:
            BaseScraper: Instance of the requested scraper

        Raises:
            ValueError: If scraper_name is not found in the registry

        Example:
            scraper = ScraperFactory.create_scraper('indiamart')
            results = scraper.scrape('goalkeeper gloves')
        """
        logger = get_logger(f"{__name__}.ScraperFactory")

        if scraper_name not in ScraperFactory._scraper_registry:
            available = list(ScraperFactory._scraper_registry.keys())
            error_msg = f"Unknown scraper: {scraper_name}. Available scrapers: {available}"
            logger.error(error_msg)
            raise ValueError(error_msg)

        try:
            scraper_class = ScraperFactory._scraper_registry[scraper_name]

            # Handle bypass scrapers that need configuration
            if 'bypass' in scraper_name:
                try:
                    config = Config()
                    scraper_config = config.get_scraper_config(scraper_name)
                    scraper_instance = scraper_class(scraper_config)
                except Exception:
                    # Fallback to default configuration for bypass scrapers
                    default_config = {
                        'name': scraper_name,
                        'base_url': '',
                        'search_path': '/search',
                        'bypass_mode': 'cloudscraper',
                        'delay_range': [2, 5],
                        'max_retries': 3,
                        'rate_limit': 5
                    }
                    scraper_instance = scraper_class(default_config)
            else:
                scraper_instance = scraper_class()

            logger.info(f"Created {scraper_name} scraper")
            return scraper_instance

        except Exception as e:
            logger.error(f"Error creating {scraper_name} scraper: {e}")
            raise

    @staticmethod
    def get_available_scrapers() -> List[str]:
        """
        Get list of all registered scraper names.

        This method returns all scraper names that are currently registered
        in the factory, regardless of their enabled/disabled status.

        Returns:
            List[str]: List of available scraper names

        Example:
            available = ScraperFactory.get_available_scrapers()
            print(f"Available scrapers: {available}")
            # Output: ['indiamart', 'indiantradeportal', 'tradeindia']
        """
        return list(ScraperFactory._scraper_registry.keys())

    @staticmethod
    def get_enabled_scrapers() -> List[BaseScraper]:
        """
        Create instances of all enabled scrapers based on configuration.

        This method checks the configuration for each registered scraper
        and creates instances only for those that are enabled. It provides
        detailed logging about which scrapers are enabled/disabled.

        Returns:
            List[BaseScraper]: List of enabled scraper instances

        Example:
            enabled = ScraperFactory.get_enabled_scrapers()
            for scraper in enabled:
                results = scraper.scrape('medical equipment')
        """
        logger = get_logger(f"{__name__}.ScraperFactory")
        config = Config()
        enabled_scrapers = []

        logger.info("Checking enabled scrapers from configuration...")

        for scraper_name in ScraperFactory._scraper_registry.keys():
            try:
                scraper_config = config.get_scraper_config(scraper_name)
                is_enabled = scraper_config.get('enabled', False)

                if is_enabled:
                    scraper_instance = ScraperFactory.create_scraper(
                        scraper_name)
                    enabled_scrapers.append(scraper_instance)
                    logger.info(f"✅ {scraper_name} scraper enabled")
                else:
                    logger.info(f"❌ {scraper_name} scraper disabled")

            except Exception as e:
                logger.error(
                    f"Error checking {scraper_name} configuration: {e}")

        logger.info(f"Total enabled scrapers: {len(enabled_scrapers)}")
        return enabled_scrapers

    @staticmethod
    def register_scraper(name: str, scraper_class: type) -> None:
        """
        Register a new scraper class dynamically.

        This method allows adding new scrapers to the factory at runtime.
        It performs type checking to ensure the scraper class properly
        inherits from BaseScraper.

        Args:
            name: Name to register the scraper under
            scraper_class: Scraper class that must inherit from BaseScraper

        Raises:
            ValueError: If scraper_class does not inherit from BaseScraper

        Example:
            class CustomScraper(BaseScraper):
                # Implementation here
                pass

            ScraperFactory.register_scraper('custom', CustomScraper)
            scraper = ScraperFactory.create_scraper('custom')
        """
        logger = get_logger(f"{__name__}.ScraperFactory")

        # Type checking - ensure proper inheritance
        if not issubclass(scraper_class, BaseScraper):
            error_msg = "Scraper class must inherit from BaseScraper"
            logger.error(f"Registration failed for {name}: {error_msg}")
            raise ValueError(error_msg)

        # Register the scraper
        ScraperFactory._scraper_registry[name] = scraper_class
        logger.info(f"Registered new scraper: {name}")

        # Log updated registry
        updated_scrapers = list(ScraperFactory._scraper_registry.keys())
        logger.debug(f"Updated scraper registry: {updated_scrapers}")

    @staticmethod
    def create_all_enabled() -> Dict[str, BaseScraper]:
        """
        Create dictionary mapping of all enabled scrapers.

        This method creates instances of all enabled scrapers and returns
        them as a dictionary mapping scraper names to instances. This is
        useful for bulk operations or when you need to manage multiple
        scrapers simultaneously.

        Returns:
            Dict[str, BaseScraper]: Dictionary mapping scraper names to instances

        Example:
            scrapers = ScraperFactory.create_all_enabled()
            for name, scraper in scrapers.items():
                print(f"Using {name} scraper...")
                results = scraper.scrape('industrial equipment')
        """
        logger = get_logger(f"{__name__}.ScraperFactory")
        config = Config()
        enabled_scrapers = {}

        logger.info("Creating all enabled scrapers...")

        for scraper_name in ScraperFactory._scraper_registry.keys():
            try:
                scraper_config = config.get_scraper_config(scraper_name)
                is_enabled = scraper_config.get('enabled', False)

                if is_enabled:
                    scraper_instance = ScraperFactory.create_scraper(
                        scraper_name)
                    enabled_scrapers[scraper_name] = scraper_instance
                    logger.debug(
                        f"Added {scraper_name} to enabled scrapers dict")

            except Exception as e:
                logger.error(f"Error creating {scraper_name} scraper: {e}")

        logger.info(f"Created {len(enabled_scrapers)} enabled scrapers")
        return enabled_scrapers

    @staticmethod
    def get_scraper_info() -> Dict[str, Dict]:
        """
        Get detailed information about all registered scrapers.

        This method provides comprehensive information about each registered
        scraper including its class, enabled status, and basic configuration.
        Useful for debugging and monitoring.

        Returns:
            Dict[str, Dict]: Dictionary with scraper information
        """
        logger = get_logger(f"{__name__}.ScraperFactory")
        config = Config()
        scraper_info = {}

        for scraper_name, scraper_class in ScraperFactory._scraper_registry.items():
            try:
                scraper_config = config.get_scraper_config(scraper_name)

                scraper_info[scraper_name] = {
                    'class_name': scraper_class.__name__,
                    'enabled': scraper_config.get('enabled', False),
                    'base_url': scraper_config.get('base_url', 'Not configured'),
                    'rate_limit': scraper_config.get('rate_limit', 'Not configured'),
                    'module': scraper_class.__module__
                }

            except Exception as e:
                logger.error(f"Error getting info for {scraper_name}: {e}")
                scraper_info[scraper_name] = {
                    'class_name': scraper_class.__name__,
                    'enabled': False,
                    'error': str(e)
                }

        return scraper_info


# Convenience functions for easy access
def create_scraper(scraper_name: str) -> BaseScraper:
    """
    Convenience function to create a scraper instance.

    Args:
        scraper_name: Name of the scraper to create

    Returns:
        BaseScraper: Instance of the requested scraper
    """
    return ScraperFactory.create_scraper(scraper_name)


def get_available_scrapers() -> List[str]:
    """
    Convenience function to get available scraper names.

    Returns:
        List[str]: List of available scraper names
    """
    return ScraperFactory.get_available_scrapers()


def get_enabled_scrapers() -> List[BaseScraper]:
    """
    Convenience function to get enabled scraper instances.

    Returns:
        List[BaseScraper]: List of enabled scraper instances
    """
    return ScraperFactory.get_enabled_scrapers()
