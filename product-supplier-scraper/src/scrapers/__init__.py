"""
Web Scraper Implementations

This module contains all web scraper implementations for gathering supplier data
from various Indian trade and export portals.

Classes:
    BaseScraper: Abstract base class for all scrapers
    IndiamartScraper: Scraper for indiamart.com
    IndianTradePortalScraper: Scraper for indiantradeportal.in
    DGFTScraper: Scraper for dgft.gov.in
    TradeIndiaScraper: Scraper for tradeindia.com
    ExportersIndiaScraper: Scraper for exportersindia.com 
    GlobalSourcesScraper: Scraper for globalsources.com
    ScraperFactory: Factory class for creating scraper instances

Usage:
    from src.scrapers import ScraperFactory
    
    # Create a specific scraper
    scraper = ScraperFactory.create_scraper('globalsources')
    
    # Get all enabled scrapers
    scrapers = ScraperFactory.get_enabled_scrapers()
    
    # Scrape for products
    suppliers = scraper.scrape('goalkeeper gloves')

To add a new scraper:
    1. Create new class inheriting from BaseScraper
    2. Implement the 4 abstract methods
    3. Add to ScraperFactory._scraper_registry
    4. Add configuration to config/scraper_config.yaml
"""

from .base_scraper import BaseScraper
from .selenium_indiamart_scraper import SeleniumIndiamartScraper
from .exportersindia_scraper import ExportersIndiaScraper
from .scraper_factory import ScraperFactory

__all__ = [
    'BaseScraper',
    'SeleniumIndiamartScraper',
    'ExportersIndiaScraper',
    'ScraperFactory',
]
