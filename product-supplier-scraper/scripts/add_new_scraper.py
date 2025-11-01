#!/usr/bin/env python3
"""
Add New Scraper Script

Interactive helper script that guides users through adding a new scraper source.
This script creates the scraper file, updates configuration, and provides
step-by-step instructions for completing the integration.

Usage:
    python scripts/add_new_scraper.py

The script will interactively guide you through:
1. Scraper name and validation
2. Website details (base URL, search endpoint)
3. File creation and config updates
4. Next steps instructions

Author: Web Scraper Factory
Created: October 11, 2025
"""

import re
import sys
from pathlib import Path
from datetime import datetime
from typing import Dict, Any

import yaml

# Add the project root to the path for imports
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))


def get_user_input(prompt: str, default: str = "") -> str:
    """
    Display prompt to user and get input with optional default.

    Args:
        prompt: The prompt message to display
        default: Default value to use if user presses enter

    Returns:
        User input string or default if empty, stripped of whitespace
    """
    if default:
        full_prompt = f"{prompt} [{default}]: "
    else:
        full_prompt = f"{prompt}: "

    user_input = input(full_prompt).strip()
    return user_input if user_input else default


def validate_scraper_name(name: str) -> bool:
    """
    Validate scraper name for correct format and uniqueness.

    Args:
        name: The proposed scraper name

    Returns:
        True if valid, False otherwise
    """
    if not name:
        print("❌ Error: Scraper name cannot be empty")
        return False

    # Check format: lowercase, alphanumeric + underscores only
    if not re.match(r'^[a-z][a-z0-9_]*$', name):
        print("❌ Error: Scraper name must be lowercase, start with a letter,")
        print("   and contain only letters, numbers, and underscores")
        print("   Examples: 'exportindia', 'trade_portal', 'b2b_site'")
        return False

    # Check if name already exists in config
    config_path = project_root / "config" / "scraper_config.yaml"
    if config_path.exists():
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)

            if config and 'scrapers' in config and name in config['scrapers']:
                print(
                    f"❌ Error: Scraper '{name}' already exists in configuration")
                return False
        except Exception as e:
            print(f"⚠️  Warning: Could not read config file: {e}")

    # Check if scraper file already exists
    scraper_file = project_root / "src" / "scrapers" / f"{name}_scraper.py"
    if scraper_file.exists():
        print(f"❌ Error: Scraper file already exists: {scraper_file}")
        return False

    return True


def create_scraper_template(scraper_name: str, class_name: str) -> str:
    """
    Generate Python code template for new scraper class.

    Args:
        scraper_name: The snake_case name of the scraper
        class_name: The PascalCase class name

    Returns:
        Complete Python code template as string
    """
    template = f'''"""
{class_name} - Scraper for {scraper_name}

TODO: Update this docstring with information about the target website
TODO: Inspect the website and update selectors in config/scraper_config.yaml
"""
from typing import Optional, List, Dict
from bs4 import BeautifulSoup

from .base_scraper import BaseScraper
from ..utils import get_logger

logger = get_logger(__name__)


class {class_name}(BaseScraper):
    """Scraper for {scraper_name}"""
    
    def __init__(self):
        super().__init__('{scraper_name}')
        logger.info(f"{class_name} initialized")
    
    def search(self, product_query: str) -> Optional[str]:
        """
        Search for products on {scraper_name}
        
        TODO: Implement search logic
        TODO: Build correct URL for this website
        
        Args:
            product_query: The product to search for
            
        Returns:
            HTML content of search results page or None if failed
        """
        logger.info(f"Searching {{self.name}} for: {{product_query}}")
        
        # TODO: Format product query for URL
        # TODO: Build search URL using config
        # TODO: Make HTTP request and return HTML
        
        return None
    
    def parse_listing_page(self, html: str) -> List[Dict]:
        """
        Parse search results page
        
        TODO: Implement parsing logic
        TODO: Update selectors in config
        
        Args:
            html: HTML content of the search results page
            
        Returns:
            List of supplier dictionaries
        """
        # TODO: Parse HTML and extract supplier listings
        return []
    
    def extract_supplier_details(self, element) -> Dict:
        """
        Extract details for a single supplier
        
        TODO: Implement extraction logic
        
        Args:
            element: BeautifulSoup element containing supplier info
            
        Returns:
            Dictionary with supplier details
        """
        # TODO: Extract all supplier fields using selectors
        return {{}}
    
    def handle_pagination(self, soup: BeautifulSoup) -> Optional[str]:
        """
        Handle pagination if website has multiple pages
        
        TODO: Implement pagination logic
        
        Args:
            soup: BeautifulSoup object of current page
            
        Returns:
            URL of next page or None if no more pages
        """
        # TODO: Find next page link
        return None
'''
    return template


def create_config_entry(scraper_name: str, base_url: str, search_endpoint: str) -> dict:
    """
    Create configuration dictionary for new scraper.

    Args:
        scraper_name: The snake_case name of the scraper
        base_url: Base URL of the website
        search_endpoint: Search endpoint pattern

    Returns:
        Configuration dictionary
    """
    return {
        'enabled': True,
        'base_url': base_url,
        'search_endpoint': search_endpoint,
        'rate_limit': 2,
        'selectors': {
            'company_name': '.company-name, .seller-name',  # Placeholders
            'product': '.product-name, .prd-name',
            'city': '.city, .location',
            'state': '.state, .location',
            'website': '.website a, a.company-url',
            'email': ".email, a[href^='mailto:']",
            'phone': ".phone, a[href^='tel:']"
        },
        'pagination': {
            'enabled': True,
            'next_page_selector': '.pagination .next',
            'page_param': 'page',
            'max_pages': 10,
            'results_per_page': 20
        }
    }


def update_scraper_config(scraper_name: str, config_entry: dict):
    """
    Update the scraper configuration file with new scraper entry.

    Args:
        scraper_name: The snake_case name of the scraper
        config_entry: Configuration dictionary for the scraper
    """
    config_path = project_root / "config" / "scraper_config.yaml"

    try:
        # Load existing config
        if config_path.exists():
            with open(config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f) or {}
        else:
            config = {}

        # Ensure scrapers section exists
        if 'scrapers' not in config:
            config['scrapers'] = {}

        # Add new scraper entry
        config['scrapers'][scraper_name] = config_entry

        # Save back to file
        with open(config_path, 'w', encoding='utf-8') as f:
            yaml.dump(config, f, default_flow_style=False,
                      sort_keys=False, indent=2)

        print(f"✓ Updated config: {config_path}")

    except Exception as e:
        print(f"❌ Error updating config file: {e}")
        sys.exit(1)


def update_factory_registry(scraper_name: str, class_name: str):
    """
    Print instructions for updating scraper_factory.py.

    Args:
        scraper_name: The snake_case name of the scraper
        class_name: The PascalCase class name
    """
    print(f"""
📝 Manual Update Required for Factory Registry:

In src/scrapers/scraper_factory.py:

1. Add import:
   from .{scraper_name}_scraper import {class_name}

2. Add to _scraper_registry dictionary:
   '{scraper_name}': {class_name},

Note: This is not automated to avoid accidentally breaking the factory.
""")


def snake_to_pascal(snake_str: str) -> str:
    """
    Convert snake_case string to PascalCase.

    Args:
        snake_str: String in snake_case format

    Returns:
        String in PascalCase format
    """
    return ''.join(word.capitalize() for word in snake_str.split('_'))


def main():
    """Main interactive flow for adding a new scraper."""

    # Welcome banner
    print("═" * 60)
    print("           Add New Scraper Source")
    print("═" * 60)
    print("This script will help you add a new scraper source.")
    print("Please have the target website ready for inspection.")
    print()

    try:
        # Get scraper information
        print("📋 Scraper Information:")
        print("-" * 25)

        while True:
            scraper_name = get_user_input(
                "Scraper name (e.g., 'exportindia', 'trade_portal')"
            ).lower()

            if validate_scraper_name(scraper_name):
                break
            print()

        class_name = snake_to_pascal(scraper_name) + "Scraper"
        print(f"Generated class name: {class_name}")
        print()

        base_url = get_user_input(
            "Base URL (e.g., 'https://www.exportindia.com')"
        )
        # Fix common typos and ensure proper protocol
        if base_url.startswith('htts://'):
            base_url = base_url.replace('htts://', 'https://')
        elif base_url.startswith('htt://'):
            base_url = base_url.replace('htt://', 'https://')
        elif not base_url.startswith(('http://', 'https://')):
            base_url = 'https://' + base_url

        search_endpoint = get_user_input(
            "Search endpoint (e.g., '/search?q={{product}}')",
            f"/search?q={{product}}"
        )

        # Confirm details
        print()
        print("📋 Summary:")
        print("-" * 20)
        print(f"Scraper name:     {scraper_name}")
        print(f"Class name:       {class_name}")
        print(f"Base URL:         {base_url}")
        print(f"Search endpoint:  {search_endpoint}")
        print(f"Config file:      config/scraper_config.yaml")
        print(f"Scraper file:     src/scrapers/{scraper_name}_scraper.py")
        print()

        proceed = get_user_input("Proceed? (y/n)", "y").lower()
        if proceed not in ['y', 'yes']:
            print("Aborted by user")
            sys.exit(0)

        print()
        print("🔧 Creating files...")
        print("-" * 20)

        # Create scraper file
        scraper_file_path = project_root / "src" / \
            "scrapers" / f"{scraper_name}_scraper.py"
        scraper_code = create_scraper_template(scraper_name, class_name)

        scraper_file_path.write_text(scraper_code, encoding='utf-8')
        print(f"✓ Created scraper file: {scraper_file_path}")

        # Update config
        config_entry = create_config_entry(
            scraper_name, base_url, search_endpoint)
        update_scraper_config(scraper_name, config_entry)

        # Show success and next steps
        print()
        print("🎉 Success!")
        print("=" * 60)
        print(
            f"✓ Created scraper file: src/scrapers/{scraper_name}_scraper.py")
        print(f"✓ Updated config: config/scraper_config.yaml")

        update_factory_registry(scraper_name, class_name)

        print("""
📝 Next Steps:
1. Update src/scrapers/scraper_factory.py (see instructions above)
2. Update src/scrapers/__init__.py to export new scraper
3. Inspect the target website and update selectors in config
4. Test the scraper: python main.py --product "test" --sources """ + scraper_name + """

🔍 Implementation Tips:
- Use browser developer tools to find CSS selectors
- Test selectors in browser console: document.querySelector('selector')
- Start with simple selectors and refine them
- Check the website's robots.txt for scraping policies
- Implement proper error handling and rate limiting

Good luck with your new scraper! 🚀
""")

    except KeyboardInterrupt:
        print("\n\nAborted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nAborted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Error: {e}")
        sys.exit(1)
