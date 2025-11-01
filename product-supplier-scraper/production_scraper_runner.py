#!/usr/bin/env python3
"""
Production Scraper Runner - Phase 1 Implementation

This module provides a production-ready interface for running the most reliable scrapers
(ExportersIndia and IndiaMart Selenium) to extract supplier data at scale.

Features:
- Uses the two most reliable scrapers
- Handles errors gracefully
- Provides detailed logging
- Returns structured data
- Built for real-world production use
"""

import time
from typing import List, Dict, Any, Optional
from datetime import datetime
from src.scrapers.scraper_factory import ScraperFactory
from src.utils import get_logger

logger = get_logger(__name__)


class ProductionScraperRunner:
    """
    Production-ready scraper runner using the most reliable scrapers.

    This class orchestrates the two proven working scrapers:
    1. ExportersIndia - Fast, reliable, excellent data quality
    2. IndiaMart Selenium - Comprehensive coverage, handles dynamic content
    """

    def __init__(self):
        """Initialize the production scraper runner."""
        self.working_scrapers = ['exportersindia', 'indiamart_selenium']
        self.scrapers = {}
        self.setup_scrapers()

    def setup_scrapers(self):
        """Initialize the working scrapers."""
        logger.info("🚀 Setting up production scrapers...")

        for scraper_name in self.working_scrapers:
            try:
                scraper = ScraperFactory.create_scraper(scraper_name)
                self.scrapers[scraper_name] = scraper
                logger.info(f"   ✅ {scraper_name} scraper ready")
            except Exception as e:
                logger.error(f"   ❌ Failed to setup {scraper_name}: {e}")

        logger.info(
            f"📊 Production ready with {len(self.scrapers)} working scrapers")

    def scrape_suppliers(self, product_query: str, max_sources: int = 2) -> Dict[str, Any]:
        """
        Scrape suppliers from multiple sources for a given product.

        Args:
            product_query: Product to search for (e.g., "leather goods", "medical equipment")
            max_sources: Maximum number of sources to use (default: 2 for both scrapers)

        Returns:
            Dict containing raw HTML results and metadata
        """
        logger.info(f"🔍 Starting production scraping for: '{product_query}'")

        results = {
            'product_query': product_query,
            'timestamp': datetime.now().isoformat(),
            'sources_used': [],
            'raw_html': {},
            'success_count': 0,
            'total_html_size': 0,
            'errors': []
        }

        sources_used = 0

        for scraper_name, scraper in self.scrapers.items():
            if sources_used >= max_sources:
                break

            logger.info(f"📡 Scraping from {scraper_name}...")

            try:
                # Add delay between scrapers to be respectful
                if sources_used > 0:
                    delay = 3  # 3 second delay between sources
                    logger.info(f"⏱️  Waiting {delay}s between sources...")
                    time.sleep(delay)

                start_time = time.time()
                html_content = scraper.search(product_query)
                end_time = time.time()

                if html_content and len(html_content) > 1000:
                    results['raw_html'][scraper_name] = html_content
                    results['sources_used'].append(scraper_name)
                    results['success_count'] += 1
                    results['total_html_size'] += len(html_content)

                    logger.info(
                        f"   ✅ {scraper_name}: {len(html_content):,} chars in {end_time-start_time:.1f}s")
                    sources_used += 1
                else:
                    error_msg = f"{scraper_name}: No data or insufficient content"
                    results['errors'].append(error_msg)
                    logger.warning(f"   ❌ {error_msg}")

            except Exception as e:
                error_msg = f"{scraper_name}: {str(e)}"
                results['errors'].append(error_msg)
                logger.error(f"   ❌ {error_msg}")

        # Summary
        logger.info(f"📋 Scraping complete:")
        logger.info(f"   • Product: {product_query}")
        logger.info(
            f"   • Sources successful: {results['success_count']}/{len(self.scrapers)}")
        logger.info(
            f"   • Total HTML collected: {results['total_html_size']:,} characters")
        logger.info(f"   • Sources used: {', '.join(results['sources_used'])}")

        if results['errors']:
            logger.warning(f"   • Errors: {len(results['errors'])}")
            for error in results['errors']:
                logger.warning(f"     - {error}")

        return results

    def quick_test(self, product_query: str = "leather goods") -> bool:
        """
        Quick test to verify production readiness.

        Args:
            product_query: Test product query

        Returns:
            bool: True if system is working, False otherwise
        """
        logger.info(
            f"🧪 Running quick production test with '{product_query}'...")

        results = self.scrape_suppliers(product_query)

        is_working = results['success_count'] >= 1 and results['total_html_size'] > 10000

        if is_working:
            logger.info("✅ Production system is working correctly!")
        else:
            logger.error("❌ Production system has issues - check errors above")

        return is_working

    def get_available_scrapers(self) -> List[str]:
        """Get list of available working scrapers."""
        return list(self.scrapers.keys())

    def cleanup(self):
        """Clean up resources."""
        logger.info("🧹 Cleaning up scraper resources...")
        for scraper_name, scraper in self.scrapers.items():
            try:
                if hasattr(scraper, 'cleanup'):
                    scraper.cleanup()
                elif hasattr(scraper, 'driver') and scraper.driver:
                    scraper.driver.quit()
            except Exception as e:
                logger.warning(f"Cleanup warning for {scraper_name}: {e}")
        logger.info("✅ Cleanup complete")


# Convenience function for quick access
def scrape_product(product_query: str) -> Dict[str, Any]:
    """
    Convenience function to quickly scrape a product.

    Args:
        product_query: Product to search for

    Returns:
        Dict: Scraping results
    """
    runner = ProductionScraperRunner()
    try:
        return runner.scrape_suppliers(product_query)
    finally:
        runner.cleanup()


if __name__ == "__main__":
    # Example usage
    runner = ProductionScraperRunner()

    try:
        # Test the system
        runner.quick_test("medical equipment")

        # Scrape a real product
        results = runner.scrape_suppliers("goalkeeper gloves")

        print(f"\n🎯 PRODUCTION RESULTS:")
        print(f"Sources used: {results['sources_used']}")
        print(f"Total data: {results['total_html_size']:,} characters")
        print(
            f"Success rate: {results['success_count']}/{len(runner.working_scrapers)}")

    finally:
        runner.cleanup()
