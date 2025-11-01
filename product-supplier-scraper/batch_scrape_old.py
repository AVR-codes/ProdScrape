#!/usr/bin/env python3
"""
Batch Product Scraper

Automates scraping of multiple products by reading from a file,
running the main CLI for each, and aggregating results into a master file
with comprehensive comparison reports.

Author: Web Scraper Pipeline
Date: October 18, 2025
Version: 1.0.0
"""

import argparse
import subprocess
import sys
import csv
import json
import logging
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any, Optional
from collections import defaultdict, Counter
import time

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    handlers=[
        logging.FileHandler('logs/batch_scrape.log'),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger(__name__)


class BatchScraper:
    """
    Manages batch scraping operations for multiple products.

    Features:
    - Reads product list from file
    - Runs main_cli.py for each product
    - Aggregates results into master file
    - Generates comparison reports
    - Tracks success/failure rates
    """

    def __init__(
        self,
        input_file: str,
        output_file: str,
        sources: Optional[str] = 'all',
        min_quality: int = 0,
        max_results: Optional[int] = None,
        verbose: bool = False,
        delay: int = 5
    ):
        """
        Initialize batch scraper.

        Args:
            input_file: Path to file containing product list
            output_file: Path to master output CSV file
            sources: Comma-separated scraper sources or 'all'
            min_quality: Minimum quality score filter
            max_results: Maximum results per product
            verbose: Enable verbose logging
            delay: Delay between products (seconds)
        """
        self.input_file = Path(input_file)
        self.output_file = Path(output_file)
        self.sources = sources
        self.min_quality = min_quality
        self.max_results = max_results
        self.verbose = verbose
        self.delay = delay

        # Create necessary directories
        self.output_dir = Path('data/batch_exports')
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.report_dir = Path('data/batch_reports')
        self.report_dir.mkdir(parents=True, exist_ok=True)

        # Tracking
        self.products: List[str] = []
        self.results: List[Dict[str, Any]] = []
        self.run_stats: List[Dict[str, Any]] = []
        self.all_suppliers: List[Dict[str, Any]] = []

        # Timestamp for this batch
        self.batch_timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

    def load_products(self) -> bool:
        """
        Load product list from input file.

        Returns:
            True if successful, False otherwise
        """
        if not self.input_file.exists():
            logger.error(f"Input file not found: {self.input_file}")
            return False

        try:
            with open(self.input_file, 'r', encoding='utf-8') as f:
                # Read lines, strip whitespace, skip empty lines and comments
                self.products = [
                    line.strip()
                    for line in f
                    if line.strip() and not line.strip().startswith('#')
                ]

            logger.info(
                f"Loaded {len(self.products)} products from {self.input_file}")

            if not self.products:
                logger.warning("No products found in input file")
                return False

            return True

        except Exception as e:
            logger.error(f"Error loading products: {e}")
            return False

    def run_scraper_for_product(self, product: str) -> Dict[str, Any]:
        """
        Run main_cli.py for a single product.

        Args:
            product: Product name to scrape

        Returns:
            Dictionary with run statistics
        """
        logger.info(f"\n{'='*60}")
        logger.info(f"Scraping: {product}")
        logger.info(f"{'='*60}")

        start_time = time.time()

        # Build command
        cmd = [
            sys.executable,  # Use same Python interpreter
            'main_cli.py',
            '--product', product,
            '--sources', self.sources,
            '--min-quality', str(self.min_quality),
            '--output-dir', str(self.output_dir)
        ]

        if self.max_results:
            cmd.extend(['--max-results', str(self.max_results)])

        if self.verbose:
            cmd.append('--verbose')

        # Run the scraper
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=600  # 10 minute timeout
            )

            execution_time = time.time() - start_time

            # Parse output to find generated files
            output_file = self._extract_output_file(result.stdout)
            metadata_file = self._extract_metadata_file(output_file)

            # Load metadata if available
            metadata = None
            if metadata_file and metadata_file.exists():
                metadata = self._load_metadata(metadata_file)

            # Determine success
            success = result.returncode == 0

            stats = {
                'product': product,
                'success': success,
                'return_code': result.returncode,
                'execution_time': execution_time,
                'output_file': str(output_file) if output_file else None,
                'metadata_file': str(metadata_file) if metadata_file else None,
                'metadata': metadata,
                'timestamp': datetime.now().isoformat(),
                'stdout': result.stdout if not success else None,
                'stderr': result.stderr if not success else None
            }

            if success:
                logger.info(f"✓ Successfully scraped {product}")
                if metadata:
                    logger.info(
                        f"  - Found: {metadata.get('summary', {}).get('final_count', 0)} suppliers")
                    logger.info(
                        f"  - Quality: {metadata.get('summary', {}).get('avg_quality_score', 0):.1f}/100")
            else:
                logger.error(f"✗ Failed to scrape {product}")
                logger.error(f"  - Error: {result.stderr[:200]}")

            return stats

        except subprocess.TimeoutExpired:
            logger.error(f"✗ Timeout scraping {product} (>10 minutes)")
            return {
                'product': product,
                'success': False,
                'return_code': -1,
                'execution_time': 600,
                'error': 'Timeout',
                'timestamp': datetime.now().isoformat()
            }

        except Exception as e:
            logger.error(f"✗ Error scraping {product}: {e}")
            return {
                'product': product,
                'success': False,
                'return_code': -2,
                'execution_time': time.time() - start_time,
                'error': str(e),
                'timestamp': datetime.now().isoformat()
            }

    def _extract_output_file(self, stdout: str) -> Optional[Path]:
        """Extract output file path from CLI stdout."""
        for line in stdout.split('\n'):
            if 'File:' in line or 'Output:' in line:
                # Try to extract file path
                parts = line.split(':', 1)
                if len(parts) > 1:
                    file_path = parts[1].strip()
                    path = Path(file_path)
                    if path.exists():
                        return path
        return None

    def _extract_metadata_file(self, output_file: Optional[Path]) -> Optional[Path]:
        """Get metadata file path from output CSV file."""
        if not output_file:
            return None

        # Metadata file has same name with _metadata.json suffix
        metadata_path = output_file.parent / \
            f"{output_file.stem}_metadata.json"

        if metadata_path.exists():
            return metadata_path

        return None

    def _load_metadata(self, metadata_file: Path) -> Optional[Dict]:
        """Load metadata JSON file."""
        try:
            with open(metadata_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.warning(f"Failed to load metadata: {e}")
            return None

    def aggregate_results(self) -> bool:
        """
        Aggregate all individual CSV files into master file.

        Returns:
            True if successful
        """
        logger.info("\nAggregating results into master file...")

        # Collect all CSV files
        all_rows = []

        for stat in self.run_stats:
            if not stat['success'] or not stat.get('output_file'):
                continue

            csv_file = Path(stat['output_file'])
            if not csv_file.exists():
                continue

            try:
                with open(csv_file, 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        # Add batch metadata
                        row['batch_product'] = stat['product']
                        row['batch_timestamp'] = self.batch_timestamp
                        all_rows.append(row)

            except Exception as e:
                logger.error(f"Error reading {csv_file}: {e}")

        if not all_rows:
            logger.warning("No data to aggregate")
            return False

        # Write master file
        try:
            # Get all unique field names
            fieldnames = set()
            for row in all_rows:
                fieldnames.update(row.keys())

            fieldnames = sorted(list(fieldnames))

            with open(self.output_file, 'w', encoding='utf-8', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(all_rows)

            self.all_suppliers = all_rows
            logger.info(f"✓ Master file created: {self.output_file}")
            logger.info(f"  - Total suppliers: {len(all_rows)}")

            return True

        except Exception as e:
            logger.error(f"Error writing master file: {e}")
            return False

    def generate_comparison_report(self) -> bool:
        """
        Generate comprehensive comparison report across all products.

        Returns:
            True if successful
        """
        logger.info("\nGenerating comparison report...")

        report_file = self.report_dir / \
            f"comparison_report_{self.batch_timestamp}.txt"

        try:
            with open(report_file, 'w', encoding='utf-8') as f:
                self._write_report_header(f)
                self._write_execution_summary(f)
                self._write_product_comparison(f)
                self._write_supplier_analysis(f)
                self._write_quality_analysis(f)
                self._write_source_analysis(f)
                self._write_geographic_analysis(f)
                self._write_recommendations(f)

            logger.info(f"✓ Comparison report: {report_file}")

            # Also generate JSON report
            self._generate_json_report()

            return True

        except Exception as e:
            logger.error(f"Error generating report: {e}")
            return False

    def _write_report_header(self, f):
        """Write report header."""
        f.write("="*80 + "\n")
        f.write("BATCH SCRAPING COMPARISON REPORT\n")
        f.write("="*80 + "\n")
        f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"Batch ID: {self.batch_timestamp}\n")
        f.write(f"Products Processed: {len(self.products)}\n")
        f.write(f"Master File: {self.output_file}\n")
        f.write("="*80 + "\n\n")

    def _write_execution_summary(self, f):
        """Write execution summary."""
        f.write("EXECUTION SUMMARY\n")
        f.write("-"*80 + "\n")

        successful = sum(1 for s in self.run_stats if s['success'])
        failed = len(self.run_stats) - successful
        total_time = sum(s['execution_time'] for s in self.run_stats)

        f.write(f"Total Products: {len(self.run_stats)}\n")
        f.write(
            f"Successful: {successful} ({successful/len(self.run_stats)*100:.1f}%)\n")
        f.write(f"Failed: {failed} ({failed/len(self.run_stats)*100:.1f}%)\n")
        f.write(
            f"Total Execution Time: {total_time:.1f}s ({total_time/60:.1f} minutes)\n")
        f.write(
            f"Average Time per Product: {total_time/len(self.run_stats):.1f}s\n")
        f.write("\n")

        # Product-by-product results
        f.write("Product Results:\n")
        for stat in self.run_stats:
            status = "✓" if stat['success'] else "✗"
            f.write(f"  {status} {stat['product']:<40} ")

            if stat['success'] and stat.get('metadata'):
                count = stat['metadata'].get(
                    'summary', {}).get('final_count', 0)
                quality = stat['metadata'].get(
                    'summary', {}).get('avg_quality_score', 0)
                f.write(f"{count:>4} suppliers, quality: {quality:>5.1f}/100\n")
            else:
                f.write("FAILED\n")

        f.write("\n")

    def _write_product_comparison(self, f):
        """Write product-by-product comparison."""
        f.write("PRODUCT COMPARISON\n")
        f.write("-"*80 + "\n")

        # Group suppliers by product
        by_product = defaultdict(list)
        for supplier in self.all_suppliers:
            by_product[supplier['batch_product']].append(supplier)

        f.write(
            f"{'Product':<40} {'Suppliers':>10} {'Avg Quality':>12} {'Top City':<20}\n")
        f.write("-"*80 + "\n")

        for product, suppliers in sorted(by_product.items()):
            count = len(suppliers)

            # Average quality
            qualities = [float(s.get('quality_score', 0))
                         for s in suppliers if s.get('quality_score')]
            avg_quality = sum(qualities) / len(qualities) if qualities else 0

            # Top city
            cities = [s.get('city', '') for s in suppliers if s.get('city')]
            if cities:
                top_city = Counter(cities).most_common(1)[0][0]
            else:
                top_city = 'N/A'

            f.write(
                f"{product:<40} {count:>10} {avg_quality:>12.1f} {top_city:<20}\n")

        f.write("\n")

    def _write_supplier_analysis(self, f):
        """Write supplier analysis."""
        f.write("SUPPLIER ANALYSIS\n")
        f.write("-"*80 + "\n")

        total = len(self.all_suppliers)

        # Unique companies
        unique_companies = len(set(s.get('company_name', '')
                               for s in self.all_suppliers))

        # Multi-source suppliers
        multi_source = sum(
            1 for s in self.all_suppliers if s.get('multi_source'))

        # Contact completeness
        with_email = sum(1 for s in self.all_suppliers if s.get('email'))
        with_phone = sum(1 for s in self.all_suppliers if s.get('phone'))
        with_website = sum(1 for s in self.all_suppliers if s.get('website'))

        f.write(f"Total Supplier Records: {total}\n")
        f.write(f"Unique Companies: {unique_companies}\n")
        f.write(
            f"Multi-Source Suppliers: {multi_source} ({multi_source/total*100:.1f}%)\n")
        f.write("\nContact Information Completeness:\n")
        f.write(
            f"  Email: {with_email}/{total} ({with_email/total*100:.1f}%)\n")
        f.write(
            f"  Phone: {with_phone}/{total} ({with_phone/total*100:.1f}%)\n")
        f.write(
            f"  Website: {with_website}/{total} ({with_website/total*100:.1f}%)\n")
        f.write("\n")

    def _write_quality_analysis(self, f):
        """Write quality score analysis."""
        f.write("QUALITY ANALYSIS\n")
        f.write("-"*80 + "\n")

        qualities = [float(s.get('quality_score', 0))
                     for s in self.all_suppliers if s.get('quality_score')]

        if qualities:
            avg = sum(qualities) / len(qualities)
            min_q = min(qualities)
            max_q = max(qualities)

            high = sum(1 for q in qualities if q >= 80)
            medium = sum(1 for q in qualities if 60 <= q < 80)
            low = sum(1 for q in qualities if q < 60)

            f.write(f"Average Quality Score: {avg:.1f}/100\n")
            f.write(f"Range: {min_q:.1f} - {max_q:.1f}\n")
            f.write("\nQuality Distribution:\n")
            f.write(f"  High (≥80): {high} ({high/len(qualities)*100:.1f}%)\n")
            f.write(
                f"  Medium (60-79): {medium} ({medium/len(qualities)*100:.1f}%)\n")
            f.write(f"  Low (<60): {low} ({low/len(qualities)*100:.1f}%)\n")
        else:
            f.write("No quality data available\n")

        f.write("\n")

    def _write_source_analysis(self, f):
        """Write data source analysis."""
        f.write("SOURCE ANALYSIS\n")
        f.write("-"*80 + "\n")

        sources = [s.get('source', 'unknown') for s in self.all_suppliers]
        source_counts = Counter(sources)

        f.write("Suppliers by Source:\n")
        for source, count in source_counts.most_common():
            f.write(
                f"  {source:<20} {count:>6} ({count/len(sources)*100:.1f}%)\n")

        f.write("\n")

    def _write_geographic_analysis(self, f):
        """Write geographic distribution analysis."""
        f.write("GEOGRAPHIC DISTRIBUTION\n")
        f.write("-"*80 + "\n")

        # Top cities
        cities = [s.get('city', '')
                  for s in self.all_suppliers if s.get('city')]
        city_counts = Counter(cities)

        f.write("Top 10 Cities:\n")
        for city, count in city_counts.most_common(10):
            f.write(f"  {city:<30} {count:>6} suppliers\n")

        f.write("\n")

        # Top states
        states = [s.get('state', '')
                  for s in self.all_suppliers if s.get('state')]
        state_counts = Counter(states)

        f.write("Top 10 States:\n")
        for state, count in state_counts.most_common(10):
            f.write(f"  {state:<30} {count:>6} suppliers\n")

        f.write("\n")

    def _write_recommendations(self, f):
        """Write recommendations based on analysis."""
        f.write("RECOMMENDATIONS\n")
        f.write("-"*80 + "\n")

        # Product with most suppliers
        by_product = defaultdict(int)
        for supplier in self.all_suppliers:
            by_product[supplier['batch_product']] += 1

        if by_product:
            top_product = max(by_product, key=by_product.get)
            f.write(
                f"1. Best Product Coverage: '{top_product}' with {by_product[top_product]} suppliers\n")

        # Quality recommendations
        qualities = [float(s.get('quality_score', 0))
                     for s in self.all_suppliers if s.get('quality_score')]
        if qualities:
            avg = sum(qualities) / len(qualities)
            if avg < 70:
                f.write(
                    f"2. Quality Alert: Average quality is {avg:.1f}/100. Consider:\n")
                f.write("   - Increasing minimum quality threshold\n")
                f.write("   - Targeting specific high-quality sources\n")
            else:
                f.write(f"2. Quality is good ({avg:.1f}/100)\n")

        # Multi-source recommendation
        multi_source = sum(
            1 for s in self.all_suppliers if s.get('multi_source'))
        if multi_source / len(self.all_suppliers) < 0.1:
            f.write(
                "3. Low Multi-Source Coverage: Consider enabling all scrapers for better overlap\n")

        f.write("\n")

    def _generate_json_report(self):
        """Generate JSON version of the report."""
        report_file = self.report_dir / \
            f"comparison_report_{self.batch_timestamp}.json"

        # Build comprehensive JSON report
        by_product = defaultdict(list)
        for supplier in self.all_suppliers:
            by_product[supplier['batch_product']].append(supplier)

        report = {
            'batch_id': self.batch_timestamp,
            'generated': datetime.now().isoformat(),
            'summary': {
                'total_products': len(self.products),
                'successful_products': sum(1 for s in self.run_stats if s['success']),
                'total_suppliers': len(self.all_suppliers),
                'total_execution_time': sum(s['execution_time'] for s in self.run_stats)
            },
            'products': {
                product: {
                    'supplier_count': len(suppliers),
                    'avg_quality': sum(float(s.get('quality_score', 0)) for s in suppliers if s.get('quality_score')) / len([s for s in suppliers if s.get('quality_score')]) if any(s.get('quality_score') for s in suppliers) else 0,
                    'top_cities': dict(Counter(s.get('city', '') for s in suppliers if s.get('city')).most_common(5))
                }
                for product, suppliers in by_product.items()
            },
            'run_stats': self.run_stats
        }

        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2)

        logger.info(f"✓ JSON report: {report_file}")

    def run(self) -> bool:
        """
        Execute the complete batch scraping workflow.

        Returns:
            True if successful
        """
        logger.info("="*80)
        logger.info("BATCH SCRAPER STARTED")
        logger.info("="*80)
        logger.info(f"Input: {self.input_file}")
        logger.info(f"Output: {self.output_file}")
        logger.info(f"Sources: {self.sources}")
        logger.info(f"Min Quality: {self.min_quality}")
        logger.info(
            f"Max Results per Product: {self.max_results or 'unlimited'}")
        logger.info(f"Delay between products: {self.delay}s")
        logger.info("="*80)

        # Load products
        if not self.load_products():
            return False

        # Process each product
        for i, product in enumerate(self.products, 1):
            logger.info(f"\nProgress: {i}/{len(self.products)}")

            # Run scraper
            stats = self.run_scraper_for_product(product)
            self.run_stats.append(stats)

            # Delay before next product (except last)
            if i < len(self.products):
                logger.info(f"Waiting {self.delay}s before next product...")
                time.sleep(self.delay)

        # Aggregate results
        if not self.aggregate_results():
            logger.warning("Failed to aggregate results, but continuing...")

        # Generate report
        if not self.generate_comparison_report():
            logger.warning("Failed to generate report, but continuing...")

        # Final summary
        logger.info("\n" + "="*80)
        logger.info("BATCH SCRAPING COMPLETED")
        logger.info("="*80)
        successful = sum(1 for s in self.run_stats if s['success'])
        logger.info(f"Products Processed: {len(self.run_stats)}")
        logger.info(
            f"Successful: {successful}/{len(self.run_stats)} ({successful/len(self.run_stats)*100:.1f}%)")
        logger.info(f"Total Suppliers: {len(self.all_suppliers)}")
        logger.info(f"Master File: {self.output_file}")
        logger.info("="*80)

        return True


def create_parser() -> argparse.ArgumentParser:
    """Create argument parser."""
    parser = argparse.ArgumentParser(
        description='Batch product scraper - Process multiple products from a file',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --input products.txt --output master_suppliers.csv
  %(prog)s -i products.txt -o results.csv --sources exportersindia
  %(prog)s -i products.txt -o results.csv --min-quality 70 --max-results 50
  %(prog)s -i products.txt -o results.csv --delay 10 --verbose

Input File Format (products.txt):
  goalkeeper gloves
  cotton bags
  # This is a comment
  leather shoes
  sports equipment

Output:
  - Master CSV file with all suppliers
  - Comparison report (TXT and JSON)
  - Individual product CSV files
  - Batch log file
        """
    )

    # Required arguments
    parser.add_argument(
        '-i', '--input',
        type=str,
        required=True,
        help='Input file containing product list (one per line)'
    )

    parser.add_argument(
        '-o', '--output',
        type=str,
        required=True,
        help='Master output CSV file for all aggregated results'
    )

    # Optional arguments
    parser.add_argument(
        '--sources',
        type=str,
        default='all',
        help='Comma-separated scraper sources or "all" (default: all)'
    )

    parser.add_argument(
        '--min-quality',
        type=int,
        default=0,
        help='Minimum quality score (0-100, default: 0)'
    )

    parser.add_argument(
        '--max-results',
        type=int,
        default=None,
        help='Maximum results per product (default: unlimited)'
    )

    parser.add_argument(
        '--delay',
        type=int,
        default=5,
        help='Delay between products in seconds (default: 5)'
    )

    parser.add_argument(
        '-v', '--verbose',
        action='store_true',
        help='Enable verbose logging for each scraper run'
    )

    return parser


def main():
    """Main entry point."""
    parser = create_parser()
    args = parser.parse_args()

    # Create batch scraper
    scraper = BatchScraper(
        input_file=args.input,
        output_file=args.output,
        sources=args.sources,
        min_quality=args.min_quality,
        max_results=args.max_results,
        verbose=args.verbose,
        delay=args.delay
    )

    # Run batch scraping
    success = scraper.run()

    sys.exit(0 if success else 1)


if __name__ == '__main__':
    main()
