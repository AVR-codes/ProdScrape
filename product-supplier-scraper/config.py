"""
Configuration settings for the web scraper project.

This module contains all configuration settings for the scraper system including
scraper-specific settings, rate limiting, request settings, output settings,
logging configuration, and user agents.

All settings can be overridden using environment variables for production deployments.
"""

from typing import Dict, List, Any

# =============================================================================
# SCRAPER SETTINGS
# =============================================================================

SCRAPERS: Dict[str, Dict[str, Any]] = {
    'exportersindia': {
        'enabled': True,
        'priority': 1,  # Lower number = higher priority
        'max_results': 100,
        'fetch_profiles': True,  # Fetch detailed company profiles
        'base_url': 'https://www.exportersindia.com',
        'search_endpoint': '/search.php',
        'timeout': 30,
    },
    'indiamart': {
        'enabled': True,
        'priority': 2,
        'max_results': 100,
        'fetch_profiles': True,
        'base_url': 'https://www.indiamart.com',
        'search_endpoint': '/search.mp',
        'timeout': 30,
        'use_selenium': True,  # Uses Selenium for JavaScript rendering
        'headless': True,  # Run browser in headless mode
        'wait_timeout': 10,  # Selenium explicit wait timeout
    }
}

# =============================================================================
# RATE LIMITING SETTINGS
# =============================================================================

RATE_LIMITING: Dict[str, Any] = {
    'min_delay': 2,  # Minimum delay between requests in seconds
    'max_delay': 5,  # Maximum delay between requests in seconds
    'respect_robots_txt': True,  # Honor robots.txt directives
    # Number of concurrent requests (for future async support)
    'concurrent_requests': 1,
}

# =============================================================================
# REQUEST SETTINGS
# =============================================================================

REQUEST_SETTINGS: Dict[str, Any] = {
    'timeout': 10,  # Default request timeout in seconds
    'max_retries': 3,  # Maximum number of retry attempts
    # Exponential backoff delays in seconds [1st retry, 2nd retry, 3rd retry]
    'retry_backoff': [1, 2, 4],
    'verify_ssl': True,  # Verify SSL certificates
    'allow_redirects': True,  # Follow redirects
    'max_redirects': 5,  # Maximum number of redirects to follow
    'connection_pool_size': 10,  # HTTP connection pool size
    'keep_alive': True,  # Keep HTTP connections alive
}

# =============================================================================
# OUTPUT SETTINGS
# =============================================================================

OUTPUT_SETTINGS: Dict[str, Any] = {
    'output_dir': 'data/exports/',  # Directory for output files
    'csv_encoding': 'utf-8',  # CSV file encoding
    'excel_format': 'xlsx',  # Excel format (xlsx or xls)
    'add_timestamp': True,  # Add timestamp to output filenames
    'timestamp_format': '%Y%m%d_%H%M%S',  # Timestamp format
    'include_raw_data': False,  # Include raw HTML/JSON in output
    'create_summary': True,  # Create summary file with statistics
    'overwrite_existing': False,  # Overwrite existing files or create new ones
}

# =============================================================================
# LOGGING SETTINGS
# =============================================================================

LOGGING_SETTINGS: Dict[str, Any] = {
    'log_dir': 'logs/',  # Directory for log files
    # Overall log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
    'log_level': 'INFO',
    'console_log_level': 'INFO',  # Console output log level
    'file_log_level': 'DEBUG',  # File output log level
    # Log message format
    'log_format': '%(asctime)s | %(levelname)s | %(name)s | %(message)s',
    'date_format': '%Y-%m-%d %H:%M:%S',  # Log date format
    'log_filename': 'scraper_{date}.log',  # Log filename pattern
    'max_log_size': 10 * 1024 * 1024,  # Maximum log file size (10 MB)
    'backup_count': 5,  # Number of backup log files to keep
    'log_to_console': True,  # Enable console logging
    'log_to_file': True,  # Enable file logging
    'colored_logs': True,  # Use colored output for console (if supported)
}

# =============================================================================
# USER AGENTS
# =============================================================================

USER_AGENTS: List[str] = [
    # Chrome on Windows
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',

    # Chrome on macOS
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',

    # Firefox on Windows
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',

    # Safari on macOS
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15',

    # Chrome on Linux
    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',

    # Edge on Windows
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0',

    # Firefox on macOS
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:121.0) Gecko/20100101 Firefox/121.0',
]

# =============================================================================
# DATA VALIDATION SETTINGS
# =============================================================================

VALIDATION_SETTINGS: Dict[str, Any] = {
    'validate_emails': True,  # Validate email format
    'validate_phones': True,  # Validate phone number format
    'validate_urls': True,  # Validate URL format
    # Required fields for each supplier
    'required_fields': ['company_name', 'city', 'source'],
    'optional_fields': ['state', 'phone', 'email', 'website', 'contact_person', 'full_address', 'product'],
    'remove_duplicates': True,  # Remove duplicate suppliers based on company name
    'min_company_name_length': 3,  # Minimum length for company name
    'phone_regex': r'^\d{10}$',  # Indian phone number format (10 digits)
    'email_regex': r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$',
}

# =============================================================================
# CACHE SETTINGS (for future implementation)
# =============================================================================

CACHE_SETTINGS: Dict[str, Any] = {
    'enabled': False,  # Enable caching (not implemented yet)
    'cache_dir': 'cache/',
    'cache_expiry': 3600,  # Cache expiry in seconds (1 hour)
    'cache_max_size': 100 * 1024 * 1024,  # Maximum cache size (100 MB)
}

# =============================================================================
# PERFORMANCE SETTINGS
# =============================================================================

PERFORMANCE_SETTINGS: Dict[str, Any] = {
    'enable_compression': True,  # Enable gzip compression for requests
    'connection_timeout': 5,  # Connection timeout in seconds
    'read_timeout': 15,  # Read timeout in seconds
    'max_content_length': 10 * 1024 * 1024,  # Maximum content length (10 MB)
}

# =============================================================================
# DEVELOPMENT/DEBUG SETTINGS
# =============================================================================

DEBUG_SETTINGS: Dict[str, Any] = {
    'debug_mode': False,  # Enable debug mode
    'save_debug_html': True,  # Save HTML responses for debugging
    'debug_html_dir': 'debug/',  # Directory for debug HTML files
    'verbose_logging': False,  # Enable verbose logging
    'profile_performance': False,  # Profile performance (for optimization)
}

# =============================================================================
# EXPORT ALL SETTINGS
# =============================================================================

ALL_SETTINGS: Dict[str, Any] = {
    'scrapers': SCRAPERS,
    'rate_limiting': RATE_LIMITING,
    'request': REQUEST_SETTINGS,
    'output': OUTPUT_SETTINGS,
    'logging': LOGGING_SETTINGS,
    'user_agents': USER_AGENTS,
    'validation': VALIDATION_SETTINGS,
    'cache': CACHE_SETTINGS,
    'performance': PERFORMANCE_SETTINGS,
    'debug': DEBUG_SETTINGS,
}
