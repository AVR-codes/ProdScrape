#!/usr/bin/env python3
"""
Production CSV Exporter - Phase 1 Implementation

This module provides business-ready CSV export functionality for supplier data.

Features:
- Exports structured supplier data to CSV
- Business-friendly column names
- Data validation and formatting
- Timestamped file names
- Multiple export formats
- Production-ready output
"""

import csv
import os
import re
from typing import List, Dict, Any, Optional
from datetime import datetime
from pathlib import Path
from src.utils import get_logger

logger = get_logger(__name__)


class ProductionCSVExporter:
    """
    Production-ready CSV exporter for supplier data.

    This class handles exporting structured supplier data to business-ready
    CSV files with proper formatting and validation.
    """

    def __init__(self, output_dir: str = "data/exports"):
        """
        Initialize the CSV exporter.

        Args:
            output_dir: Directory to save CSV files
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # Business-friendly column mapping
        self.column_mapping = {
            'company_name': 'Company Name',
            'product': 'Product/Service',
            'city': 'City',
            'state': 'State',
            'phone': 'Phone Number',
            'email': 'Email Address',
            'website': 'Website',
            'contact_person': 'Contact Person',
            'full_address': 'Full Address',
            'source': 'Data Source',
            'scraped_at': 'Date Collected'
        }

        # Default columns to include in export
        self.default_columns = [
            'company_name', 'product', 'city', 'state',
            'phone', 'email', 'website', 'contact_person', 'full_address', 'source'
        ]

    def export_suppliers(self,
                         suppliers: List[Dict[str, Any]],
                         product_query: str,
                         filename: Optional[str] = None,
                         include_metadata: bool = True) -> str:
        """
        Export suppliers to CSV file.

        Args:
            suppliers: List of supplier dictionaries
            product_query: The product that was searched
            filename: Custom filename (optional)
            include_metadata: Whether to include metadata columns

        Returns:
            str: Path to the exported CSV file
        """
        logger.info(f"📊 Exporting {len(suppliers)} suppliers to CSV...")

        if not suppliers:
            logger.warning("No suppliers to export")
            return ""

        # Generate filename if not provided
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            safe_query = self._sanitize_filename(product_query)
            filename = f"suppliers_{safe_query}_{timestamp}.csv"

        filepath = self.output_dir / filename

        try:
            # Prepare data for export
            export_data = self._prepare_export_data(
                suppliers, include_metadata)

            # Write CSV file with space after commas for better readability
            with open(filepath, 'w', newline='', encoding='utf-8') as csvfile:
                if export_data:
                    fieldnames = list(export_data[0].keys())

                    # Write header with spaces after commas
                    header_line = ', '.join(fieldnames) + '\n'
                    csvfile.write(header_line)

                    # Write data rows with spaces after commas
                    for row in export_data:
                        # Convert all values to strings and handle None values
                        row_values = []
                        for field in fieldnames:
                            value = row.get(field, '')
                            if value is None:
                                value = ''
                            # Quote values that contain commas, quotes, or newlines
                            str_value = str(value)
                            if ',' in str_value or '"' in str_value or '\n' in str_value:
                                # Escape quotes by doubling them and wrap in quotes
                                str_value = '"' + \
                                    str_value.replace('"', '""') + '"'
                            row_values.append(str_value)

                        data_line = ', '.join(row_values) + '\n'
                        csvfile.write(data_line)

            logger.info(f"✅ CSV exported successfully:")
            logger.info(f"   • File: {filepath}")
            logger.info(f"   • Records: {len(export_data)}")
            logger.info(
                f"   • Columns: {len(fieldnames) if export_data else 0}")

            return str(filepath)

        except Exception as e:
            logger.error(f"❌ Error exporting CSV: {e}")
            return ""

    def export_with_summary(self,
                            suppliers: List[Dict[str, Any]],
                            product_query: str,
                            scraping_results: Dict[str, Any]) -> Dict[str, str]:
        """
        Export suppliers with a summary report.

        Args:
            suppliers: List of supplier dictionaries
            product_query: The product that was searched
            scraping_results: Original scraping results for metadata

        Returns:
            Dict with paths to exported files
        """
        logger.info(f"📋 Exporting suppliers with summary report...")

        results = {}

        # Export main CSV
        csv_path = self.export_suppliers(suppliers, product_query)
        results['csv_file'] = csv_path

        # Create summary report
        summary_path = self._create_summary_report(
            suppliers, product_query, scraping_results)
        results['summary_file'] = summary_path

        return results

    def _prepare_export_data(self, suppliers: List[Dict[str, Any]], include_metadata: bool) -> List[Dict[str, str]]:
        """Prepare supplier data for CSV export."""
        export_data = []

        for supplier in suppliers:
            row = {}

            # Add main columns
            for col in self.default_columns:
                business_name = self.column_mapping.get(col, col)
                value = supplier.get(col, '')

                # Format the value
                if isinstance(value, str):
                    row[business_name] = value.strip()
                elif value is None:
                    row[business_name] = ''
                else:
                    row[business_name] = str(value)

            # Add metadata columns if requested
            if include_metadata:
                scraped_at = supplier.get('scraped_at', '')
                if scraped_at:
                    try:
                        # Parse ISO format and make it readable
                        dt = datetime.fromisoformat(
                            scraped_at.replace('Z', '+00:00'))
                        row[self.column_mapping['scraped_at']
                            ] = dt.strftime("%Y-%m-%d %H:%M")
                    except:
                        row[self.column_mapping['scraped_at']] = scraped_at
                else:
                    row[self.column_mapping['scraped_at']
                        ] = datetime.now().strftime("%Y-%m-%d %H:%M")

            export_data.append(row)

        return export_data

    def _create_summary_report(self,
                               suppliers: List[Dict[str, Any]],
                               product_query: str,
                               scraping_results: Dict[str, Any]) -> str:
        """Create a summary report file."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        safe_query = self._sanitize_filename(product_query)
        filename = f"summary_{safe_query}_{timestamp}.txt"
        filepath = self.output_dir / filename

        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write("SUPPLIER EXTRACTION SUMMARY REPORT\n")
                f.write("=" * 50 + "\n\n")

                f.write(f"Product Searched: {product_query}\n")
                f.write(
                    f"Date Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")

                # Scraping statistics
                f.write("SCRAPING STATISTICS:\n")
                f.write("-" * 20 + "\n")
                f.write(
                    f"Sources Used: {', '.join(scraping_results.get('sources_used', []))}\n")
                f.write(
                    f"Total HTML Collected: {scraping_results.get('total_html_size', 0):,} characters\n")
                f.write(
                    f"Success Rate: {scraping_results.get('success_count', 0)}/{len(scraping_results.get('sources_used', []))}\n\n")

                # Supplier statistics
                f.write("SUPPLIER STATISTICS:\n")
                f.write("-" * 20 + "\n")
                f.write(f"Total Suppliers Found: {len(suppliers)}\n")

                # By source
                source_counts = {}
                for supplier in suppliers:
                    source = supplier.get('source', 'Unknown')
                    source_counts[source] = source_counts.get(source, 0) + 1

                f.write("\nBy Source:\n")
                for source, count in source_counts.items():
                    f.write(f"  • {source}: {count} suppliers\n")

                # By location
                city_counts = {}
                for supplier in suppliers:
                    city = supplier.get('city', 'Unknown')
                    if city and city != 'Unknown':
                        city_counts[city] = city_counts.get(city, 0) + 1

                if city_counts:
                    f.write("\nTop Cities:\n")
                    sorted_cities = sorted(
                        city_counts.items(), key=lambda x: x[1], reverse=True)
                    for city, count in sorted_cities[:10]:
                        f.write(f"  • {city}: {count} suppliers\n")

                # Data quality
                f.write(f"\nDATA QUALITY:\n")
                f.write("-" * 20 + "\n")
                phone_count = sum(1 for s in suppliers if s.get('phone'))
                email_count = sum(1 for s in suppliers if s.get('email'))
                website_count = sum(1 for s in suppliers if s.get('website'))

                f.write(
                    f"Suppliers with Phone: {phone_count} ({phone_count/len(suppliers)*100:.1f}%)\n")
                f.write(
                    f"Suppliers with Email: {email_count} ({email_count/len(suppliers)*100:.1f}%)\n")
                f.write(
                    f"Suppliers with Website: {website_count} ({website_count/len(suppliers)*100:.1f}%)\n")

                if scraping_results.get('errors'):
                    f.write(f"\nERRORS:\n")
                    f.write("-" * 20 + "\n")
                    for error in scraping_results['errors']:
                        f.write(f"• {error}\n")

            logger.info(f"✅ Summary report created: {filepath}")
            return str(filepath)

        except Exception as e:
            logger.error(f"❌ Error creating summary report: {e}")
            return ""

    def _sanitize_filename(self, text: str) -> str:
        """Sanitize text for use in filename."""
        # Remove or replace invalid characters
        sanitized = re.sub(r'[<>:"/\\|?*]', '_', text)
        sanitized = re.sub(r'\s+', '_', sanitized)
        return sanitized[:50]  # Limit length


# Convenience function
def export_to_csv(suppliers: List[Dict[str, Any]],
                  product_query: str,
                  scraping_results: Optional[Dict[str, Any]] = None) -> Dict[str, str]:
    """
    Convenience function to export suppliers to CSV.

    Args:
        suppliers: List of supplier dictionaries
        product_query: The product that was searched
        scraping_results: Optional scraping metadata

    Returns:
        Dict with paths to exported files
    """
    exporter = ProductionCSVExporter()

    if scraping_results:
        return exporter.export_with_summary(suppliers, product_query, scraping_results)
    else:
        csv_path = exporter.export_suppliers(suppliers, product_query)
        return {'csv_file': csv_path}


if __name__ == "__main__":
    # Example usage
    from production_scraper_runner import ProductionScraperRunner
    from production_html_parser import ProductionHTMLParser

    # Full pipeline test
    runner = ProductionScraperRunner()
    parser = ProductionHTMLParser()
    exporter = ProductionCSVExporter()

    try:
        # Scrape data
        print("🔍 Scraping suppliers...")
        results = runner.scrape_suppliers("medical equipment")

        # Parse HTML
        print("📄 Parsing HTML...")
        suppliers = parser.parse_scraping_results(results)

        # Export to CSV
        print("📊 Exporting to CSV...")
        export_results = exporter.export_with_summary(
            suppliers, "medical equipment", results)

        print(f"\n🎯 EXPORT COMPLETE:")
        print(f"CSV File: {export_results.get('csv_file', 'N/A')}")
        print(f"Summary: {export_results.get('summary_file', 'N/A')}")
        print(f"Suppliers: {len(suppliers)}")

    finally:
        runner.cleanup()
