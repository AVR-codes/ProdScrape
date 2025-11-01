"""
Parsers package for the product supplier scraper.

This package contains HTML parsing utilities and data cleaning functions
for processing scraped supplier data.
"""

# Import all functions from html_parser
from .html_parser import (
    parse_html,
    extract_text,
    extract_attribute,
    extract_all,
    safe_extract,
    extract_email,
    extract_phone,
    clean_whitespace,
    extract_contact_info,
    validate_extraction
)

# Import all functions from data_cleaner
from .data_cleaner import (
    clean_company_name,
    clean_url,
    clean_email,
    clean_phone,
    clean_location,
    standardize_supplier_data,
    validate_supplier_data,
    clean_text_content
)

# Export all public functions
__all__ = [
    # HTML parser functions
    'parse_html',
    'extract_text',
    'extract_attribute',
    'extract_all',
    'safe_extract',
    'extract_email',
    'extract_phone',
    'clean_whitespace',
    'extract_contact_info',
    'validate_extraction',

    # Data cleaner functions
    'clean_company_name',
    'clean_url',
    'clean_email',
    'clean_phone',
    'clean_location',
    'standardize_supplier_data',
    'validate_supplier_data',
    'clean_text_content'
]
