#!/usr/bin/env python3
"""
Production Data Validator - Phase 1 Implementation

This module provides data validation and cleanup for supplier records
to ensure high-quality, business-ready data.

Features:
- Validates company names, contacts, locations
- Cleans and standardizes data formats
- Removes invalid or duplicate entries
- Adds quality scores
- Production-ready validation rules
"""

import re
from typing import List, Dict, Any, Optional, Tuple
from src.utils import get_logger

logger = get_logger(__name__)


class ProductionDataValidator:
    """
    Production-ready data validator for supplier records.

    This class validates and cleans supplier data to ensure
    high quality results for business use.
    """

    def __init__(self):
        """Initialize the data validator."""
        # Common words that indicate invalid company names
        self.invalid_company_words = {
            'product', 'service', 'category', 'click', 'view', 'more',
            'details', 'info', 'price', 'buy', 'sell', 'contact',
            'phone', 'email', 'website', 'address', 'location'
        }

        # Indian state names for validation
        self.indian_states = {
            'andhra pradesh', 'arunachal pradesh', 'assam', 'bihar', 'chhattisgarh',
            'goa', 'gujarat', 'haryana', 'himachal pradesh', 'jharkhand', 'karnataka',
            'kerala', 'madhya pradesh', 'maharashtra', 'manipur', 'meghalaya',
            'mizoram', 'nagaland', 'odisha', 'punjab', 'rajasthan', 'sikkim',
            'tamil nadu', 'telangana', 'tripura', 'uttar pradesh', 'uttarakhand',
            'west bengal', 'delhi', 'mumbai', 'kolkata', 'chennai', 'bangalore'
        }

        # Common email domains to validate
        self.common_domains = {
            'gmail.com', 'yahoo.com', 'hotmail.com', 'outlook.com', 'rediffmail.com',
            'indiatimes.com', 'sify.com', 'in.com'
        }

    def validate_and_clean_suppliers(self, suppliers: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
        """
        Validate and clean a list of supplier records.

        Args:
            suppliers: List of raw supplier dictionaries

        Returns:
            Tuple of (cleaned_suppliers, validation_report)
        """
        logger.info(
            f"🧹 Validating and cleaning {len(suppliers)} supplier records...")

        cleaned_suppliers = []
        validation_stats = {
            'total_input': len(suppliers),
            'valid_records': 0,
            'invalid_records': 0,
            'duplicates_removed': 0,
            'validation_errors': []
        }

        seen_companies = set()

        for i, supplier in enumerate(suppliers):
            try:
                # Clean the supplier record
                cleaned_supplier = self._clean_supplier_record(supplier)

                # Validate the cleaned record
                is_valid, validation_errors = self._validate_supplier_record(
                    cleaned_supplier)

                if is_valid:
                    # Check for duplicates
                    company_key = self._generate_company_key(cleaned_supplier)
                    if company_key not in seen_companies:
                        # Add quality score
                        cleaned_supplier['quality_score'] = self._calculate_quality_score(
                            cleaned_supplier)

                        cleaned_suppliers.append(cleaned_supplier)
                        seen_companies.add(company_key)
                        validation_stats['valid_records'] += 1
                    else:
                        validation_stats['duplicates_removed'] += 1
                        logger.debug(
                            f"Duplicate removed: {cleaned_supplier.get('company_name', 'Unknown')}")
                else:
                    validation_stats['invalid_records'] += 1
                    validation_stats['validation_errors'].extend(
                        validation_errors)
                    logger.debug(f"Invalid record {i+1}: {validation_errors}")

            except Exception as e:
                validation_stats['invalid_records'] += 1
                validation_stats['validation_errors'].append(
                    f"Record {i+1}: Processing error - {str(e)}")
                logger.debug(f"Error processing record {i+1}: {e}")

        # Sort by quality score (highest first)
        cleaned_suppliers.sort(key=lambda x: x.get(
            'quality_score', 0), reverse=True)

        logger.info(f"✅ Validation complete:")
        logger.info(f"   • Input records: {validation_stats['total_input']}")
        logger.info(f"   • Valid records: {validation_stats['valid_records']}")
        logger.info(
            f"   • Invalid records: {validation_stats['invalid_records']}")
        logger.info(
            f"   • Duplicates removed: {validation_stats['duplicates_removed']}")
        logger.info(
            f"   • Success rate: {validation_stats['valid_records']/validation_stats['total_input']*100:.1f}%")

        return cleaned_suppliers, validation_stats

    def _clean_supplier_record(self, supplier: Dict[str, Any]) -> Dict[str, Any]:
        """Clean a single supplier record."""
        cleaned = supplier.copy()

        # Clean company name
        if cleaned.get('company_name'):
            cleaned['company_name'] = self._clean_company_name(
                cleaned['company_name'])

        # Clean product name
        if cleaned.get('product'):
            cleaned['product'] = self._clean_text_field(cleaned['product'])

        # Clean location fields
        if cleaned.get('city'):
            cleaned['city'] = self._clean_location(cleaned['city'])

        if cleaned.get('state'):
            cleaned['state'] = self._clean_location(cleaned['state'])

        # Clean contact fields
        if cleaned.get('phone'):
            cleaned['phone'] = self._clean_phone_number(cleaned['phone'])

        if cleaned.get('email'):
            cleaned['email'] = self._clean_email_address(cleaned['email'])

        if cleaned.get('website'):
            cleaned['website'] = self._clean_website_url(cleaned['website'])

        return cleaned

    def _validate_supplier_record(self, supplier: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """Validate a supplier record."""
        errors = []

        # Company name validation
        company_name = supplier.get('company_name', '').strip()
        if not company_name or len(company_name) < 3:
            errors.append("Company name too short or missing")
        elif len(company_name) > 200:
            errors.append("Company name too long")
        elif self._is_invalid_company_name(company_name):
            errors.append("Invalid company name (contains generic terms)")

        # Phone validation
        phone = supplier.get('phone') or ''
        phone = phone.strip() if isinstance(phone, str) else ''
        if phone and not self._is_valid_phone(phone):
            errors.append("Invalid phone number format")

        # Email validation
        email = supplier.get('email') or ''
        email = email.strip() if isinstance(email, str) else ''
        if email and not self._is_valid_email(email):
            errors.append("Invalid email address format")

        # Website validation
        website = supplier.get('website') or ''
        website = website.strip() if isinstance(website, str) else ''
        if website and not self._is_valid_website(website):
            errors.append("Invalid website URL format")

        # Must have at least one contact method (more lenient for Phase 1)
        has_contact = any([
            phone and self._is_valid_phone(phone),
            email and self._is_valid_email(email),
            website and self._is_valid_website(website),
            # Company name with website is acceptable for Phase 1
            company_name and website
        ])

        if not has_contact:
            errors.append(
                "No valid contact information (need phone, email, website, or company profile)")

        return len(errors) == 0, errors

    def _calculate_quality_score(self, supplier: Dict[str, Any]) -> float:
        """Calculate a quality score for the supplier (0-100)."""
        score = 0.0

        # Company name (30 points)
        company_name = supplier.get('company_name', '').strip()
        if company_name:
            score += 20  # Base points for having a name
            if len(company_name) > 10:
                score += 5  # Bonus for descriptive name
            if any(word in company_name.lower() for word in ['ltd', 'pvt', 'inc', 'corp', 'company']):
                score += 5  # Bonus for formal company indicators

        # Contact information (40 points total)
        if supplier.get('phone') and self._is_valid_phone(supplier['phone']):
            score += 15

        if supplier.get('email') and self._is_valid_email(supplier['email']):
            score += 15

        if supplier.get('website') and self._is_valid_website(supplier['website']):
            score += 10
            # Extra points for company profile pages (common in B2B platforms)
            if any(platform in supplier['website'].lower() for platform in ['exportersindia', 'indiamart', 'tradeindia']):
                score += 5

        # Location information (20 points)
        if supplier.get('city'):
            score += 10

        if supplier.get('state'):
            score += 5
            # Bonus for recognized Indian state
            if supplier['state'].lower() in self.indian_states:
                score += 5

        # Product information (10 points)
        if supplier.get('product') and len(supplier['product'].strip()) > 5:
            score += 10

        return min(score, 100.0)  # Cap at 100

    def _clean_company_name(self, name: str) -> str:
        """Clean company name."""
        if not name:
            return ""

        # Remove extra whitespace
        cleaned = re.sub(r'\s+', ' ', name.strip())

        # Remove common prefixes/suffixes that aren't company names
        patterns_to_remove = [
            r'^(click here|view|more|details?|info)\s+',
            r'\s+(click here|view|more|details?|info)$',
            r'^\d+\.\s*',  # Remove numbering
            r'^•\s*',      # Remove bullet points
        ]

        for pattern in patterns_to_remove:
            cleaned = re.sub(pattern, '', cleaned, flags=re.IGNORECASE)

        return cleaned.strip()

    def _clean_text_field(self, text: str) -> str:
        """Clean general text fields."""
        if not text:
            return ""

        # Remove extra whitespace and normalize
        cleaned = re.sub(r'\s+', ' ', text.strip())

        # Remove HTML entities
        cleaned = cleaned.replace('&amp;', '&').replace(
            '&lt;', '<').replace('&gt;', '>')

        return cleaned

    def _clean_location(self, location: str) -> str:
        """Clean location fields."""
        if not location:
            return ""

        cleaned = self._clean_text_field(location)

        # Remove common location prefixes
        cleaned = re.sub(r'^(located in|based in|from)\s+',
                         '', cleaned, flags=re.IGNORECASE)

        # Capitalize properly
        cleaned = cleaned.title()

        return cleaned

    def _clean_phone_number(self, phone: str) -> str:
        """Clean phone number."""
        if not phone:
            return ""

        # Remove all non-digit characters except + and spaces
        cleaned = re.sub(r'[^\d+\s()-]', '', phone.strip())

        # Normalize spaces
        cleaned = re.sub(r'\s+', ' ', cleaned)

        return cleaned.strip()

    def _clean_email_address(self, email: str) -> str:
        """Clean email address."""
        if not email:
            return ""

        return email.strip().lower()

    def _clean_website_url(self, website: str) -> str:
        """Clean website URL."""
        if not website:
            return ""

        cleaned = website.strip().lower()

        # Add protocol if missing
        if cleaned and not cleaned.startswith(('http://', 'https://')):
            if cleaned.startswith('www.'):
                cleaned = f"https://{cleaned}"
            else:
                cleaned = f"https://www.{cleaned}"

        return cleaned

    def _is_invalid_company_name(self, name: str) -> bool:
        """Check if company name contains invalid terms."""
        name_lower = name.lower()
        return any(word in name_lower for word in self.invalid_company_words)

    def _is_valid_phone(self, phone: str) -> bool:
        """Validate phone number."""
        if not phone:
            return False

        # Extract digits only
        digits = re.sub(r'[^\d]', '', phone)

        # Indian phone numbers: 10 digits (mobile) or 11 digits (with area code)
        return 10 <= len(digits) <= 15

    def _is_valid_email(self, email: str) -> bool:
        """Validate email address."""
        if not email:
            return False

        # Basic email pattern
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return bool(re.match(pattern, email))

    def _is_valid_website(self, website: str) -> bool:
        """Validate website URL."""
        if not website:
            return False

        # Basic URL pattern
        pattern = r'^https?://[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}.*$'
        return bool(re.match(pattern, website))

    def _generate_company_key(self, supplier: Dict[str, Any]) -> str:
        """Generate a unique key for duplicate detection."""
        company_name = supplier.get('company_name', '').lower().strip()

        # Remove common company suffixes for better duplicate detection
        suffixes = ['ltd', 'pvt', 'inc', 'corp',
                    'company', 'enterprises', 'industries']
        for suffix in suffixes:
            company_name = re.sub(rf'\s+{suffix}\.?$', '', company_name)

        # Remove extra spaces and punctuation
        company_name = re.sub(r'[^\w\s]', '', company_name)
        company_name = re.sub(r'\s+', ' ', company_name).strip()

        return company_name


# Convenience function
def validate_and_clean_data(suppliers: List[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """
    Convenience function to validate and clean supplier data.

    Args:
        suppliers: List of raw supplier dictionaries

    Returns:
        Tuple of (cleaned_suppliers, validation_report)
    """
    validator = ProductionDataValidator()
    return validator.validate_and_clean_suppliers(suppliers)


if __name__ == "__main__":
    # Example usage
    from production_scraper_runner import ProductionScraperRunner
    from production_html_parser import ProductionHTMLParser

    # Full pipeline test
    runner = ProductionScraperRunner()
    parser = ProductionHTMLParser()
    validator = ProductionDataValidator()

    try:
        print("🔍 Scraping suppliers...")
        results = runner.scrape_suppliers("leather goods")

        print("📄 Parsing HTML...")
        suppliers = parser.parse_scraping_results(results)

        print("🧹 Validating and cleaning data...")
        cleaned_suppliers, validation_report = validator.validate_and_clean_suppliers(
            suppliers)

        print(f"\n🎯 VALIDATION RESULTS:")
        print(f"Input records: {validation_report['total_input']}")
        print(f"Valid records: {validation_report['valid_records']}")
        print(
            f"Success rate: {validation_report['valid_records']/validation_report['total_input']*100:.1f}%")

        # Show top quality suppliers
        print(f"\nTop 3 Quality Suppliers:")
        for i, supplier in enumerate(cleaned_suppliers[:3], 1):
            print(
                f"{i}. {supplier.get('company_name')} (Score: {supplier.get('quality_score', 0):.1f})")

    finally:
        runner.cleanup()
