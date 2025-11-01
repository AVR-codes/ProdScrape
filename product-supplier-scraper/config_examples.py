"""
Example usage of the configuration management system.

This module demonstrates how to use the configuration system in your scrapers
and other parts of the application.
"""

from utils.config_loader import (
    load_config,
    get_enabled_scrapers,
    get_scraper_settings,
    get_scrapers_by_priority,
    is_scraper_enabled,
    ConfigLoader,
    ConfigurationError
)


def example_basic_usage():
    """Basic configuration usage examples."""
    print("=" * 70)
    print("BASIC CONFIGURATION USAGE")
    print("=" * 70)

    # Load full configuration
    config = load_config()
    print(f"\n1. Loaded configuration with {len(config)} sections")

    # Get enabled scrapers
    enabled = get_enabled_scrapers()
    print(f"\n2. Enabled scrapers: {', '.join(enabled)}")

    # Check if specific scraper is enabled
    if is_scraper_enabled('exportersindia'):
        print("\n3. ExportersIndia scraper is enabled ✓")

    # Get settings for specific scraper
    settings = get_scraper_settings('exportersindia')
    print(f"\n4. ExportersIndia settings:")
    print(f"   - Max results: {settings['max_results']}")
    print(f"   - Priority: {settings['priority']}")
    print(f"   - Fetch profiles: {settings['fetch_profiles']}")


def example_scraper_integration():
    """Example of integrating config with a scraper class."""
    print("\n" + "=" * 70)
    print("SCRAPER INTEGRATION EXAMPLE")
    print("=" * 70)

    class MyScraper:
        def __init__(self, scraper_name):
            # Get scraper-specific settings
            self.settings = get_scraper_settings(scraper_name)
            self.max_results = self.settings['max_results']
            self.enabled = self.settings['enabled']

            # Get rate limiting settings
            loader = ConfigLoader()
            rate_limit = loader.get_rate_limiting_settings()
            self.min_delay = rate_limit['min_delay']
            self.max_delay = rate_limit['max_delay']

            # Get request settings
            request = loader.get_request_settings()
            self.timeout = request['timeout']
            self.max_retries = request['max_retries']

            print(f"\n✓ {scraper_name} initialized with:")
            print(f"   - Max results: {self.max_results}")
            print(f"   - Rate limit: {self.min_delay}-{self.max_delay}s")
            print(f"   - Timeout: {self.timeout}s")
            print(f"   - Max retries: {self.max_retries}")

    # Create scraper instances
    for scraper_name in get_enabled_scrapers():
        scraper = MyScraper(scraper_name)


def example_priority_based_execution():
    """Example of running scrapers in priority order."""
    print("\n" + "=" * 70)
    print("PRIORITY-BASED EXECUTION")
    print("=" * 70)

    # Get scrapers sorted by priority
    scrapers = get_scrapers_by_priority()

    print("\nScrapers will run in this order:")
    for i, scraper_name in enumerate(scrapers, 1):
        settings = get_scraper_settings(scraper_name)
        print(f"   {i}. {scraper_name} (priority: {settings['priority']})")


def example_advanced_config_access():
    """Advanced configuration access examples."""
    print("\n" + "=" * 70)
    print("ADVANCED CONFIGURATION ACCESS")
    print("=" * 70)

    loader = ConfigLoader()

    # Get various settings
    print("\n1. Rate Limiting:")
    rate_limit = loader.get_rate_limiting_settings()
    for key, value in rate_limit.items():
        print(f"   - {key}: {value}")

    print("\n2. Output Settings:")
    output = loader.get_output_settings()
    print(f"   - Directory: {output['output_dir']}")
    print(f"   - Add timestamp: {output['add_timestamp']}")
    print(f"   - CSV encoding: {output['csv_encoding']}")

    print("\n3. Logging Settings:")
    logging_cfg = loader.get_logging_settings()
    print(f"   - Level: {logging_cfg['log_level']}")
    print(f"   - Log dir: {logging_cfg['log_dir']}")
    print(f"   - Format: {logging_cfg['log_format']}")

    print("\n4. User Agents:")
    user_agents = loader.get_user_agents()
    print(f"   - Available: {len(user_agents)} agents")
    print(f"   - First: {user_agents[0][:50]}...")

    print("\n5. Validation Settings:")
    validation = loader.get_validation_settings()
    print(f"   - Required fields: {validation['required_fields']}")
    print(f"   - Validate emails: {validation['validate_emails']}")
    print(f"   - Validate phones: {validation['validate_phones']}")

    print("\n6. Debug Mode:")
    print(f"   - Debug enabled: {loader.is_debug_mode()}")


def example_error_handling():
    """Example of error handling with configuration."""
    print("\n" + "=" * 70)
    print("ERROR HANDLING EXAMPLE")
    print("=" * 70)

    # Try to get settings for non-existent scraper
    try:
        settings = get_scraper_settings('nonexistent_scraper')
    except ConfigurationError as e:
        print(f"\n✓ Caught expected error: {e}")

    # Check if scraper exists before accessing
    scraper_name = 'tradeindia'
    if is_scraper_enabled(scraper_name):
        settings = get_scraper_settings(scraper_name)
        print(f"\n{scraper_name} settings: {settings}")
    else:
        print(f"\n✓ {scraper_name} is not enabled or doesn't exist")


def example_multi_scraper_runner():
    """Example of a multi-scraper runner using configuration."""
    print("\n" + "=" * 70)
    print("MULTI-SCRAPER RUNNER EXAMPLE")
    print("=" * 70)

    class ScraperRunner:
        def __init__(self):
            self.loader = ConfigLoader()
            self.scrapers = []

            # Load all enabled scrapers in priority order
            for scraper_name in get_scrapers_by_priority():
                scraper_config = get_scraper_settings(scraper_name)
                self.scrapers.append({
                    'name': scraper_name,
                    'config': scraper_config,
                    'max_results': scraper_config['max_results']
                })

        def run_all(self, product_query):
            print(f"\nSearching for: {product_query}")

            results = {}
            for scraper in self.scrapers:
                print(f"\n  Running {scraper['name']}...")
                print(f"    - Max results: {scraper['max_results']}")
                print(f"    - Priority: {scraper['config']['priority']}")
                # In real code, instantiate and run scraper here
                results[scraper['name']] = []  # Placeholder

            return results

    runner = ScraperRunner()
    print(f"\n✓ Runner initialized with {len(runner.scrapers)} scrapers")

    # Simulate running
    results = runner.run_all("goalkeeper gloves")
    print(f"\n✓ Completed search across {len(results)} scrapers")


if __name__ == "__main__":
    # Run all examples
    try:
        example_basic_usage()
        example_scraper_integration()
        example_priority_based_execution()
        example_advanced_config_access()
        example_error_handling()
        example_multi_scraper_runner()

        print("\n" + "=" * 70)
        print("✓ All examples completed successfully!")
        print("=" * 70 + "\n")

    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
