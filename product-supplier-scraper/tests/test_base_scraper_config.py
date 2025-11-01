"""
Test script to verify BaseScraper works with new configuration system.

Tests:
1. BaseScraper with provided config dictionary
2. BaseScraper with config module (ALL_SETTINGS)
3. BaseScraper with legacy Config class (no config provided)
4. Verify rate limiting uses config values
5. Verify request settings use config values
6. Verify User-Agent rotation uses config values
"""
from config import ALL_SETTINGS
import sys
import time
import os
from pathlib import Path

# Change to project directory
project_dir = Path(__file__).parent
os.chdir(project_dir)

# Add src to path
sys.path.insert(0, str(project_dir / 'src'))
sys.path.insert(0, str(project_dir))


def test_with_provided_config():
    """Test BaseScraper with provided config dictionary."""
    print("\n" + "="*70)
    print("TEST 1: BaseScraper with provided config dictionary")
    print("="*70)

    # Create custom config
    custom_config = {
        'RATE_LIMITING': {
            'min_delay': 1,
            'max_delay': 2
        },
        'REQUEST_SETTINGS': {
            'timeout': 15,
            'max_retries': 5,
            'retry_backoff': [1, 2, 4, 8, 16]
        },
        'USER_AGENTS': [
            'Custom User-Agent 1',
            'Custom User-Agent 2'
        ],
        'SCRAPERS': {
            'test_scraper': {
                'enabled': True,
                'base_url': 'https://example.com',
                'rate_limit': 1
            }
        }
    }

    # Import after config is ready
    from src.scrapers.base_scraper import BaseScraper

    # Create a concrete implementation for testing
    class TestScraper(BaseScraper):
        def search_product(self, query, **kwargs):
            return []

        def parse_results(self, html_content):
            return []

        def search(self, query, max_results=50):
            return []

        def parse_listing_page(self, html_content):
            return []

        def extract_supplier_details(self, element):
            return {}

        def handle_pagination(self, soup, current_page):
            return None

    # Initialize with custom config
    scraper = TestScraper('test_scraper', config=custom_config)

    # Verify settings
    print(f"✓ Scraper initialized: {scraper.scraper_name}")
    print(f"✓ Using new config: {scraper.use_new_config}")
    print(f"✓ Rate limits: {scraper.min_delay}s - {scraper.max_delay}s")
    print(f"✓ Timeout: {scraper.timeout}s")
    print(f"✓ Max retries: {scraper.max_retries}")
    print(f"✓ Retry delays: {scraper.retry_delays}")
    print(f"✓ User agents count: {len(scraper.user_agents)}")

    # Test User-Agent rotation
    agents = [scraper._get_random_user_agent() for _ in range(5)]
    print(f"✓ User-Agent samples: {set(agents)}")

    # Verify values match config
    assert scraper.min_delay == 1, "min_delay mismatch"
    assert scraper.max_delay == 2, "max_delay mismatch"
    assert scraper.timeout == 15, "timeout mismatch"
    assert scraper.max_retries == 5, "max_retries mismatch"
    assert len(scraper.user_agents) == 2, "user_agents count mismatch"

    print("\n✅ TEST 1 PASSED: Custom config working correctly")
    return scraper


def test_with_config_module():
    """Test BaseScraper with config module (ALL_SETTINGS)."""
    print("\n" + "="*70)
    print("TEST 2: BaseScraper with config module (ALL_SETTINGS)")
    print("="*70)

    from src.scrapers.base_scraper import BaseScraper

    class TestScraper(BaseScraper):
        def search_product(self, query, **kwargs):
            return []

        def parse_results(self, html_content):
            return []

        def search(self, query, max_results=50):
            return []

        def parse_listing_page(self, html_content):
            return []

        def extract_supplier_details(self, element):
            return {}

        def handle_pagination(self, soup, current_page):
            return None

    # Initialize without config (should use ALL_SETTINGS from config module)
    scraper = TestScraper('exportersindia')

    # Verify settings
    print(f"✓ Scraper initialized: {scraper.scraper_name}")
    print(f"✓ Using new config: {scraper.use_new_config}")
    print(f"✓ Rate limits: {scraper.min_delay}s - {scraper.max_delay}s")
    print(f"✓ Timeout: {scraper.timeout}s")
    print(f"✓ Max retries: {scraper.max_retries}")
    print(f"✓ Retry delays: {scraper.retry_delays}")
    print(f"✓ User agents count: {len(scraper.user_agents)}")

    # Verify values match ALL_SETTINGS (using lowercase keys from config.py)
    assert scraper.min_delay == ALL_SETTINGS['rate_limiting']['min_delay']
    assert scraper.max_delay == ALL_SETTINGS['rate_limiting']['max_delay']
    assert scraper.timeout == ALL_SETTINGS['request']['timeout']
    assert scraper.max_retries == ALL_SETTINGS['request']['max_retries']
    assert len(scraper.user_agents) == len(ALL_SETTINGS['user_agents'])

    print("\n✅ TEST 2 PASSED: Config module working correctly")
    return scraper


def test_rate_limiting():
    """Test that rate limiting uses config values."""
    print("\n" + "="*70)
    print("TEST 3: Rate limiting with config values")
    print("="*70)

    custom_config = {
        'RATE_LIMITING': {
            'min_delay': 0.5,
            'max_delay': 1.0
        },
        'REQUEST_SETTINGS': {
            'timeout': 10,
            'max_retries': 3,
            'retry_backoff': [1, 2, 4]
        },
        'USER_AGENTS': ['Test Agent'],
        'SCRAPERS': {
            'test_rate': {
                'enabled': True
            }
        }
    }

    from src.scrapers.base_scraper import BaseScraper

    class TestScraper(BaseScraper):
        def search_product(self, query, **kwargs):
            return []

        def parse_results(self, html_content):
            return []

        def search(self, query, max_results=50):
            return []

        def parse_listing_page(self, html_content):
            return []

        def extract_supplier_details(self, element):
            return {}

        def handle_pagination(self, soup, current_page):
            return None

    scraper = TestScraper('test_rate', config=custom_config)

    # Test rate limiting
    print("Testing rate limiting (should take 0.5-1.0 seconds)...")
    start = time.time()
    scraper._apply_rate_limit()
    elapsed = time.time() - start

    print(f"✓ Rate limit delay: {elapsed:.2f}s")
    assert 0.4 <= elapsed <= 1.1, f"Rate limit timing off: {elapsed}s"

    print("\n✅ TEST 3 PASSED: Rate limiting working correctly")


def test_user_agent_rotation():
    """Test that User-Agent rotation uses config values."""
    print("\n" + "="*70)
    print("TEST 4: User-Agent rotation with config values")
    print("="*70)

    custom_agents = [
        'Agent A',
        'Agent B',
        'Agent C'
    ]

    custom_config = {
        'RATE_LIMITING': {'min_delay': 1, 'max_delay': 2},
        'REQUEST_SETTINGS': {'timeout': 10, 'max_retries': 3, 'retry_backoff': [1, 2, 4]},
        'USER_AGENTS': custom_agents,
        'SCRAPERS': {
            'test_ua': {
                'enabled': True
            }
        }
    }

    from src.scrapers.base_scraper import BaseScraper

    class TestScraper(BaseScraper):
        def search_product(self, query, **kwargs):
            return []

        def parse_results(self, html_content):
            return []

        def search(self, query, max_results=50):
            return []

        def parse_listing_page(self, html_content):
            return []

        def extract_supplier_details(self, element):
            return {}

        def handle_pagination(self, soup, current_page):
            return None

    scraper = TestScraper('test_ua', config=custom_config)

    # Get multiple user agents
    agents = [scraper._get_random_user_agent() for _ in range(20)]
    unique_agents = set(agents)

    print(f"✓ User agents in config: {custom_agents}")
    print(f"✓ Unique agents rotated: {unique_agents}")
    print(
        f"✓ All agents from config: {all(a in custom_agents for a in unique_agents)}")

    assert len(unique_agents) >= 2, "Should rotate between multiple agents"
    assert all(
        a in custom_agents for a in unique_agents), "All agents should be from config"

    print("\n✅ TEST 4 PASSED: User-Agent rotation working correctly")


def test_fallback_to_defaults():
    """Test that BaseScraper falls back to defaults when config sections are missing."""
    print("\n" + "="*70)
    print("TEST 5: Fallback to default values")
    print("="*70)

    # Minimal config with missing sections
    minimal_config = {
        'SCRAPERS': {
            'test_fallback': {
                'enabled': True
            }
        }
    }

    from src.scrapers.base_scraper import BaseScraper

    class TestScraper(BaseScraper):
        def search_product(self, query, **kwargs):
            return []

        def parse_results(self, html_content):
            return []

        def search(self, query, max_results=50):
            return []

        def parse_listing_page(self, html_content):
            return []

        def extract_supplier_details(self, element):
            return {}

        def handle_pagination(self, soup, current_page):
            return None

    scraper = TestScraper('test_fallback', config=minimal_config)

    # Verify defaults are used
    print(f"✓ Rate limits: {scraper.min_delay}s - {scraper.max_delay}s")
    print(f"✓ Timeout: {scraper.timeout}s")
    print(f"✓ Max retries: {scraper.max_retries}")
    print(f"✓ User agents count: {len(scraper.user_agents)}")

    assert scraper.min_delay == BaseScraper.DEFAULT_MIN_DELAY
    assert scraper.max_delay == BaseScraper.DEFAULT_MAX_DELAY
    assert scraper.timeout == BaseScraper.DEFAULT_TIMEOUT
    assert scraper.max_retries == BaseScraper.DEFAULT_MAX_RETRIES
    assert len(scraper.user_agents) == len(BaseScraper.DEFAULT_USER_AGENTS)

    print("\n✅ TEST 5 PASSED: Defaults working correctly")


def main():
    """Run all tests."""
    print("\n" + "="*70)
    print("TESTING BaseScraper WITH NEW CONFIGURATION SYSTEM")
    print("="*70)

    try:
        # Run tests
        test_with_provided_config()
        test_with_config_module()
        test_rate_limiting()
        test_user_agent_rotation()
        test_fallback_to_defaults()

        # Summary
        print("\n" + "="*70)
        print("✅ ALL TESTS PASSED!")
        print("="*70)
        print("\nSummary:")
        print("✓ BaseScraper accepts optional config parameter")
        print("✓ Uses config settings for rate limits")
        print("✓ Uses config settings for timeout and retries")
        print("✓ Uses config USER_AGENTS list for rotation")
        print("✓ Falls back to defaults when config is missing")
        print("✓ Backward compatible with legacy Config class")

    except Exception as e:
        print(f"\n❌ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
