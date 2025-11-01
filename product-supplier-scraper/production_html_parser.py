#!/usr/bin/env python3
"""
Production HTML Parser - Phase 1 Implementation

This module parses HTML content from the working scrapers and extracts
structured supplier data ready for business use.

Features:
- Parses ExportersIndia and IndiaMart HTML
- Extracts company names, products, locations, contacts
- Handles different HTML structures
- Returns clean, structured data
- Built for production reliability
- Enhanced with company profile fetching for complete contact details
"""

import re
from typing import List, Dict, Any, Optional
from bs4 import BeautifulSoup
from src.utils import get_logger
from src.scrapers.exportersindia_scraper import ExportersIndiaScraper

logger = get_logger(__name__)


class ProductionHTMLParser:
    """
    Production-ready HTML parser for extracting supplier data.

    This class handles parsing HTML from the working scrapers and
    extracts structured supplier information.
    """

    def __init__(self):
        """Initialize the production HTML parser."""
        self.parsers = {
            'exportersindia': self._parse_exportersindia,
            'indiamart_selenium': self._parse_indiamart
        }
        # Initialize scraper for profile fetching
        self.exportersindia_scraper = None

    def parse_scraping_results(self, results: Dict[str, Any]) -> List[Dict[str, Any]]:
        """
        Parse HTML results from multiple scrapers into structured supplier data.

        Args:
            results: Results dict from ProductionScraperRunner

        Returns:
            List of supplier dictionaries with structured data
        """
        logger.info(
            f"🔍 Parsing HTML results for: {results.get('product_query', 'Unknown')}")

        all_suppliers = []

        for source, html_content in results.get('raw_html', {}).items():
            logger.info(
                f"📄 Parsing {source} content ({len(html_content):,} chars)...")

            try:
                if source in self.parsers:
                    suppliers = self.parsers[source](
                        html_content, results['product_query'])

                    # Add source info to each supplier
                    for supplier in suppliers:
                        supplier['source'] = source
                        supplier['scraped_at'] = results['timestamp']

                    all_suppliers.extend(suppliers)
                    logger.info(
                        f"   ✅ Extracted {len(suppliers)} suppliers from {source}")
                else:
                    logger.warning(f"   ⚠️  No parser available for {source}")

            except Exception as e:
                logger.error(f"   ❌ Error parsing {source}: {e}")

        # Remove duplicates based on company name
        unique_suppliers = self._remove_duplicates(all_suppliers)

        logger.info(f"📊 Parsing complete:")
        logger.info(f"   • Total suppliers found: {len(all_suppliers)}")
        logger.info(f"   • Unique suppliers: {len(unique_suppliers)}")
        logger.info(f"   • Sources parsed: {len(results.get('raw_html', {}))}")

        return unique_suppliers

    def _parse_exportersindia(self, html_content: str, product_query: str) -> List[Dict[str, Any]]:
        """Parse ExportersIndia HTML content with enhanced extraction and profile fetching."""
        suppliers = []

        try:
            soup = BeautifulSoup(html_content, 'html.parser')

            # Initialize scraper for profile fetching if not already done
            if not self.exportersindia_scraper:
                self.exportersindia_scraper = ExportersIndiaScraper()

            # First, try to extract from .com_nam elements (most reliable for ExportersIndia)
            company_elements = soup.select('.com_nam')
            logger.debug(f"Found {len(company_elements)} .com_nam elements")

            if company_elements:
                # Use .com_nam elements as primary source
                # Limit for performance
                for i, element in enumerate(company_elements[:50]):
                    supplier = self._extract_exportersindia_supplier(
                        element, soup, product_query)
                    if supplier and supplier.get('company_name'):
                        # Fetch company profile for enhanced contact details
                        if supplier.get('website'):
                            profile_data = self.exportersindia_scraper.fetch_company_profile(
                                supplier['website'])
                            if profile_data:
                                # Merge profile data with basic supplier data
                                supplier.update(profile_data)
                                logger.debug(
                                    f"Enhanced supplier {i+1} with profile data")

                        suppliers.append(supplier)
            else:
                # Fallback to general listing selectors
                listing_selectors = [
                    '.company-profile',
                    '.company-info',
                    '.supplier-info',
                    '.listing-item',
                    '.company-list-item',
                    '.search-result'
                ]

                listings = []
                for selector in listing_selectors:
                    elements = soup.select(selector)
                    if elements:
                        listings = elements
                        logger.debug(
                            f"Found {len(listings)} listings with selector: {selector}")
                        break

                for i, listing in enumerate(listings[:50]):
                    supplier = self._extract_supplier_from_element(
                        listing, 'exportersindia')
                    if supplier and supplier.get('company_name'):
                        # Fetch company profile for enhanced contact details
                        if supplier.get('website'):
                            profile_data = self.exportersindia_scraper.fetch_company_profile(
                                supplier['website'])
                            if profile_data:
                                # Merge profile data with basic supplier data
                                supplier.update(profile_data)
                                logger.debug(
                                    f"Enhanced supplier {i+1} with profile data")

                        suppliers.append(supplier)

            logger.info(
                f"   🔗 Profile fetching complete for {len(suppliers)} suppliers")

        except Exception as e:
            logger.error(f"Error parsing ExportersIndia content: {e}")

        return suppliers

    def _extract_exportersindia_supplier(self, com_nam_element, soup, product_query: str) -> Optional[Dict[str, Any]]:
        """Extract detailed supplier information from ExportersIndia .com_nam element."""
        try:
            supplier = {
                'company_name': None,
                'product': None,
                'city': None,
                'state': None,
                'phone': None,
                'email': None,
                'website': None,
                'contact_person': None,
                'full_address': None
            }

            # Extract company name and website
            supplier['company_name'] = com_nam_element.get_text(strip=True)
            supplier['website'] = com_nam_element.get('href')

            # Ensure website URL is absolute
            if supplier['website'] and not supplier['website'].startswith('http'):
                supplier['website'] = f"https://www.exportersindia.com{supplier['website']}"

            # Find associated product information
            # Look for h3 a elements in the same container or nearby
            container = com_nam_element.find_parent()
            if container:
                # Look for product information in the same container or nearby containers
                product_elem = container.find_previous(
                    'h3') or container.find_next('h3')
                if product_elem:
                    product_link = product_elem.find('a')
                    if product_link:
                        supplier['product'] = product_link.get_text(strip=True)

                # Try to extract location information from the container
                container_text = container.get_text()

                # Look for Indian states/cities
                indian_locations = [
                    'Gujarat', 'Maharashtra', 'Delhi', 'Mumbai', 'Pune', 'Ahmedabad',
                    'Bangalore', 'Chennai', 'Kolkata', 'Hyderabad', 'Surat', 'Rajkot',
                    'Vadodara', 'Tamil Nadu', 'Karnataka', 'Punjab', 'Haryana'
                ]

                for location in indian_locations:
                    if location in container_text:
                        if location in ['Gujarat', 'Maharashtra', 'Tamil Nadu', 'Karnataka', 'Punjab', 'Haryana']:
                            supplier['state'] = location
                        else:
                            supplier['city'] = location
                        break

            # If no product found in container, use a generic description based on search query
            if not supplier['product']:
                supplier['product'] = f"Products related to {product_query}"

            return supplier

        except Exception as e:
            logger.error(f"Error extracting ExportersIndia supplier: {e}")
            return None

    def _parse_indiamart(self, html_content: str, product_query: str) -> List[Dict[str, Any]]:
        """Parse IndiaMart HTML content."""
        suppliers = []

        try:
            soup = BeautifulSoup(html_content, 'html.parser')

            # IndiaMart specific selectors
            listing_selectors = [
                '.cardbody',
                '.search-card',
                '.company-dtl',
                '.supplier-card',
                '.product-card',
                '.listing-card'
            ]

            listings = []
            for selector in listing_selectors:
                elements = soup.select(selector)
                if elements:
                    listings = elements
                    logger.debug(
                        f"Found {len(listings)} listings with selector: {selector}")
                    break

            if not listings:
                # Fallback: look for divs with typical IndiaMart classes
                listings = soup.find_all(
                    'div', class_=re.compile(r'card|company|supplier'))
                logger.debug(
                    f"Fallback: Found {len(listings)} potential listing divs")

            for listing in listings[:50]:  # Limit to first 50 for performance
                supplier = self._extract_supplier_from_element(
                    listing, 'indiamart')
                if supplier and supplier.get('company_name'):
                    suppliers.append(supplier)

        except Exception as e:
            logger.error(f"Error parsing IndiaMart content: {e}")

        return suppliers

    def _extract_supplier_from_element(self, element, source: str) -> Optional[Dict[str, Any]]:
        """Extract supplier information from a single HTML element."""
        try:
            supplier = {
                'company_name': None,
                'product': None,
                'city': None,
                'state': None,
                'phone': None,
                'email': None,
                'website': None,
                'contact_person': None,
                'full_address': None
            }

            # Company name extraction
            company_selectors = [
                '.company-name', '.companyname', '.business-name',
                '.supplier-name', '.firm-name', 'h2', 'h3', 'h4',
                'a[href*="company"]', 'a[href*="supplier"]'
            ]
            supplier['company_name'] = self._extract_text_by_selectors(
                element, company_selectors)

            # Product extraction
            product_selectors = [
                '.product-name', '.producttitle', '.product-title',
                '.service-name', '.category', '.business-type'
            ]
            supplier['product'] = self._extract_text_by_selectors(
                element, product_selectors)

            # Location extraction
            location_selectors = [
                '.city', '.location', '.place', '.address',
                '.newLocationUi', '.loc'
            ]
            location = self._extract_text_by_selectors(
                element, location_selectors)
            if location:
                # Try to split city and state
                parts = location.split(',')
                supplier['city'] = parts[0].strip() if parts else location
                supplier['state'] = parts[1].strip() if len(
                    parts) > 1 else None

            # Contact extraction
            phone_selectors = [
                'a[href^="tel:"]', '.mobile', '.phone', '.contact-phone'
            ]
            phone_element = self._find_element_by_selectors(
                element, phone_selectors)
            if phone_element:
                phone = phone_element.get('href', '').replace(
                    'tel:', '') or phone_element.get_text(strip=True)
                supplier['phone'] = self._clean_phone(phone)

            # Email extraction
            email_selectors = [
                'a[href^="mailto:"]', '.email', '.contact-email'
            ]
            email_element = self._find_element_by_selectors(
                element, email_selectors)
            if email_element:
                email = email_element.get('href', '').replace(
                    'mailto:', '') or email_element.get_text(strip=True)
                supplier['email'] = self._clean_email(email)

            # Website extraction
            website_selectors = [
                'a[href*="http"]', '.website a', '.company-url'
            ]
            website_element = self._find_element_by_selectors(
                element, website_selectors)
            if website_element:
                supplier['website'] = website_element.get('href', '').strip()

            # Only return if we have a company name
            if supplier['company_name'] and len(supplier['company_name']) > 2:
                return supplier

        except Exception as e:
            logger.debug(f"Error extracting supplier from element: {e}")

        return None

    def _extract_text_by_selectors(self, element, selectors: List[str]) -> Optional[str]:
        """Extract text using multiple CSS selectors."""
        for selector in selectors:
            found = element.select_one(selector)
            if found:
                text = found.get_text(strip=True)
                if text and len(text) > 1:
                    return text
        return None

    def _find_element_by_selectors(self, element, selectors: List[str]):
        """Find element using multiple CSS selectors."""
        for selector in selectors:
            found = element.select_one(selector)
            if found:
                return found
        return None

    def _clean_phone(self, phone: str) -> Optional[str]:
        """Clean and validate phone number."""
        if not phone:
            return None

        # Remove non-digits except + and spaces
        cleaned = re.sub(r'[^\d+\s-()]', '', phone.strip())

        # Must have at least 10 digits
        digits = re.sub(r'[^\d]', '', cleaned)
        if len(digits) >= 10:
            return cleaned

        return None

    def _clean_email(self, email: str) -> Optional[str]:
        """Clean and validate email address."""
        if not email:
            return None

        email = email.strip().lower()

        # Basic email validation
        if '@' in email and '.' in email:
            return email

        return None

    def _remove_duplicates(self, suppliers: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Remove duplicate suppliers based on company name."""
        seen = set()
        unique = []

        for supplier in suppliers:
            company_name = supplier.get('company_name', '').lower().strip()
            if company_name and company_name not in seen:
                seen.add(company_name)
                unique.append(supplier)

        return unique


# Convenience function
def parse_html_results(results: Dict[str, Any]) -> List[Dict[str, Any]]:
    """
    Convenience function to parse HTML results.

    Args:
        results: Results from ProductionScraperRunner

    Returns:
        List of structured supplier data
    """
    parser = ProductionHTMLParser()
    return parser.parse_scraping_results(results)


if __name__ == "__main__":
    # Example usage
    from production_scraper_runner import ProductionScraperRunner

    # Get some HTML data
    runner = ProductionScraperRunner()
    try:
        results = runner.scrape_suppliers("leather goods")

        # Parse the HTML
        parser = ProductionHTMLParser()
        suppliers = parser.parse_scraping_results(results)

        print(f"\n🎯 PARSING RESULTS:")
        print(f"Suppliers found: {len(suppliers)}")

        # Show first few suppliers
        for i, supplier in enumerate(suppliers[:3], 1):
            print(f"\n{i}. {supplier.get('company_name', 'Unknown')}")
            print(f"   Product: {supplier.get('product', 'N/A')}")
            print(f"   Location: {supplier.get('city', 'N/A')}")
            print(f"   Source: {supplier.get('source', 'N/A')}")

    finally:
        runner.cleanup()
