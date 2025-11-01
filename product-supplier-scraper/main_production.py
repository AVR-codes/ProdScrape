#!/usr/bin/env python3
"""
Main Production Script - Phase 1 Complete Pipeline

This is the main production script that ties together all Phase 1 components
for real-world supplier discovery and extraction.

Features:
- Complete end-to-end pipeline
- Production-ready supplier discovery
- Data validation and cleaning
- CSV export with summary reports
- Error handling and logging
- Ready for business use

Usage:
    python main_production.py "leather goods"
    python main_production.py "medical equipment" --max-sources 2
    python main_production.py "goalkeeper gloves" --output-dir custom_exports
"""

import argparse
import sys
from typing import Optional
from datetime import datetime
from pathlib import Path

# Import our production modules
from production_scraper_runner import ProductionScraperRunner
from production_html_parser import ProductionHTMLParser
from production_data_validator import ProductionDataValidator
from production_csv_exporter import ProductionCSVExporter
from src.utils import get_logger

logger = get_logger(__name__)


class MainProductionPipeline:
    """
    Main production pipeline for supplier discovery.

    This class orchestrates the complete supplier discovery pipeline:
    1. Scrape data from reliable sources
    2. Parse HTML to extract supplier info
    3. Validate and clean the data
    4. Export to business-ready CSV files
    """

    def __init__(self, output_dir: str = "data/exports"):
        """
        Initialize the production pipeline.

        Args:
            output_dir: Directory for output files
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # Initialize components
        self.scraper_runner = ProductionScraperRunner()
        self.html_parser = ProductionHTMLParser()
        self.data_validator = ProductionDataValidator()
        self.csv_exporter = ProductionCSVExporter(str(self.output_dir))

        logger.info("🚀 Production pipeline initialized")

    def discover_suppliers(self,
                           product_query: str,
                           max_sources: int = 2,
                           include_validation_report: bool = True) -> dict:
        """
        Complete supplier discovery pipeline.

        Args:
            product_query: Product to search for
            max_sources: Maximum number of sources to use
            include_validation_report: Whether to include validation details

        Returns:
            dict: Complete results including files and statistics
        """
        logger.info(f"🎯 Starting supplier discovery for: '{product_query}'")
        logger.info("=" * 60)

        start_time = datetime.now()

        try:
            # Step 1: Scrape data
            logger.info("🔍 Step 1: Scraping supplier data...")
            scraping_results = self.scraper_runner.scrape_suppliers(
                product_query, max_sources=max_sources
            )

            if scraping_results['success_count'] == 0:
                logger.error(
                    "❌ No data could be scraped. Check your connection and try again.")
                return {'success': False, 'error': 'No data scraped'}

            # Step 2: Parse HTML
            logger.info("📄 Step 2: Parsing HTML content...")
            raw_suppliers = self.html_parser.parse_scraping_results(
                scraping_results)

            if not raw_suppliers:
                logger.error("❌ No suppliers could be extracted from HTML.")
                return {'success': False, 'error': 'No suppliers extracted'}

            # Step 3: Validate and clean data
            logger.info("🧹 Step 3: Validating and cleaning data...")
            clean_suppliers, validation_report = self.data_validator.validate_and_clean_suppliers(
                raw_suppliers)

            if not clean_suppliers:
                logger.error("❌ No valid suppliers after validation.")
                return {'success': False, 'error': 'No valid suppliers'}

            # Step 4: Export to CSV
            logger.info("📊 Step 4: Exporting to CSV...")
            export_results = self.csv_exporter.export_with_summary(
                clean_suppliers, product_query, scraping_results
            )

            # Compile final results
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()

            final_results = {
                'success': True,
                'product_query': product_query,
                'execution_time': duration,
                'timestamp': end_time.isoformat(),

                # Data statistics
                'total_suppliers_found': len(clean_suppliers),
                'sources_used': scraping_results['sources_used'],
                'success_rate': validation_report['valid_records'] / validation_report['total_input'] * 100,

                # Output files
                'csv_file': export_results.get('csv_file', ''),
                'summary_file': export_results.get('summary_file', ''),

                # Quality metrics
                'avg_quality_score': sum(s.get('quality_score', 0) for s in clean_suppliers) / len(clean_suppliers),
                'high_quality_suppliers': len([s for s in clean_suppliers if s.get('quality_score', 0) >= 70]),

                # Contact coverage
                'suppliers_with_phone': len([s for s in clean_suppliers if s.get('phone')]),
                'suppliers_with_email': len([s for s in clean_suppliers if s.get('email')]),
                'suppliers_with_website': len([s for s in clean_suppliers if s.get('website')]),
            }

            if include_validation_report:
                final_results['validation_report'] = validation_report
                final_results['scraping_results'] = scraping_results

            # Log final summary
            self._log_final_summary(final_results)

            return final_results

        except Exception as e:
            logger.error(f"❌ Pipeline error: {e}")
            return {'success': False, 'error': str(e)}

    def quick_test(self, product_query: str = "leather goods") -> bool:
        """
        Quick test of the entire pipeline.

        Args:
            product_query: Test product query

        Returns:
            bool: True if pipeline works, False otherwise
        """
        logger.info(f"🧪 Running quick pipeline test with '{product_query}'...")

        results = self.discover_suppliers(
            product_query, max_sources=1, include_validation_report=False)

        success = results.get('success', False) and results.get(
            'total_suppliers_found', 0) > 0

        if success:
            logger.info("✅ Pipeline test successful!")
        else:
            logger.error("❌ Pipeline test failed")

        return success

    def _log_final_summary(self, results: dict):
        """Log final summary of the pipeline execution."""
        logger.info("\n" + "=" * 60)
        logger.info("🎉 SUPPLIER DISCOVERY COMPLETE!")
        logger.info("=" * 60)
        logger.info(f"Product: {results['product_query']}")
        logger.info(f"Execution Time: {results['execution_time']:.1f} seconds")
        logger.info(f"Sources Used: {', '.join(results['sources_used'])}")
        logger.info(
            f"Total Suppliers Found: {results['total_suppliers_found']}")
        logger.info(f"Success Rate: {results['success_rate']:.1f}%")
        logger.info(
            f"Average Quality Score: {results['avg_quality_score']:.1f}/100")
        logger.info(
            f"High Quality Suppliers: {results['high_quality_suppliers']}")

        logger.info("\n📊 Contact Information Coverage:")
        logger.info(f"  • Phone Numbers: {results['suppliers_with_phone']}")
        logger.info(f"  • Email Addresses: {results['suppliers_with_email']}")
        logger.info(f"  • Websites: {results['suppliers_with_website']}")

        logger.info("\n📁 Output Files:")
        logger.info(f"  • CSV File: {results['csv_file']}")
        logger.info(f"  • Summary Report: {results['summary_file']}")

        logger.info("\n💡 Next Steps:")
        logger.info("  1. Review the CSV file for supplier contacts")
        logger.info("  2. Check the summary report for data quality insights")
        logger.info("  3. Use the high-quality suppliers for business outreach")
        logger.info("=" * 60)

    def cleanup(self):
        """Clean up resources."""
        if hasattr(self.scraper_runner, 'cleanup'):
            self.scraper_runner.cleanup()


def main():
    """Main entry point for the production script."""
    parser = argparse.ArgumentParser(
        description="Production Supplier Discovery Pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main_production.py "leather goods"
  python main_production.py "medical equipment" --max-sources 2
  python main_production.py "goalkeeper gloves" --output-dir exports
  python main_production.py "steel pipes" --test-mode
        """
    )

    parser.add_argument(
        'product',
        help='Product or service to search for (e.g., "leather goods", "medical equipment")'
    )

    parser.add_argument(
        '--max-sources',
        type=int,
        default=2,
        help='Maximum number of sources to scrape (default: 2)'
    )

    parser.add_argument(
        '--output-dir',
        default='data/exports',
        help='Output directory for CSV files (default: data/exports)'
    )

    parser.add_argument(
        '--test-mode',
        action='store_true',
        help='Run in test mode (quick validation only)'
    )

    args = parser.parse_args()

    # Initialize pipeline
    pipeline = MainProductionPipeline(args.output_dir)

    try:
        if args.test_mode:
            # Test mode
            success = pipeline.quick_test(args.product)
            sys.exit(0 if success else 1)
        else:
            # Full production run
            results = pipeline.discover_suppliers(
                args.product,
                max_sources=args.max_sources
            )

            if results['success']:
                print(
                    f"\n✅ SUCCESS! Found {results['total_suppliers_found']} suppliers")
                print(f"📄 CSV File: {results['csv_file']}")
                print(f"📋 Summary: {results['summary_file']}")
                sys.exit(0)
            else:
                print(f"\n❌ FAILED: {results.get('error', 'Unknown error')}")
                sys.exit(1)

    except KeyboardInterrupt:
        logger.info("\n⏹️  Operation cancelled by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"\n💥 Unexpected error: {e}")
        sys.exit(1)
    finally:
        pipeline.cleanup()


if __name__ == "__main__":
    main()
