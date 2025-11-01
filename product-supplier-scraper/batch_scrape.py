#!/usr/bin/env python3
"""
Batch Product Scraper
=====================
Scrapes multiple products from a file and generates consolidated reports.

Usage:
    python batch_scrape.py --input products.txt
    python batch_scrape.py --input products.txt --output master.csv --min-quality 50
    python batch_scrape.py --input products.txt --sources exportersindia --individual-files

Author: Product Supplier Scraper Team
Date: October 18, 2025
Version: 1.0.0
"""

import argparse
import sys
import json
import csv
import re
import time
import signal
from pathlib import Path
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import logging

# Optional imports with fallbacks
try:
    from tqdm import tqdm
    HAS_TQDM = True
except ImportError:
    HAS_TQDM = False
    print("Warning: tqdm not installed. Progress bars disabled.")

try:
    from colorama import init, Fore, Style
    init(autoreset=True)
    HAS_COLORAMA = True
except ImportError:
    HAS_COLORAMA = False
    # Fallback: no colors

    class Fore:
        GREEN = RED = YELLOW = CYAN = MAGENTA = BLUE = WHITE = ""

    class Style:
        BRIGHT = RESET_ALL = ""

try:
    import pandas as pd
    HAS_PANDAS = True
except ImportError:
    HAS_PANDAS = False

# Import from main.py
from main import (
    setup_logging as main_setup_logging,
    run_scrapers,
    SCRAPER_MAP
)
from utils.config_loader import load_config
from utils.aggregator import (
    ScraperResult,
    aggregate_and_prepare,
    prepare_export_data
)
from production_csv_exporter import export_to_csv

# Global variables for graceful shutdown
interrupted = False
checkpoint_data = {
    'completed_products': [],
    'failed_products': [],
    'results': []
}


def signal_handler(sig, frame):
    """Handle Ctrl+C gracefully."""
    global interrupted
    interrupted = True
    print(f"\n{Fore.YELLOW}⚠ Interrupt received. Saving progress...{Style.RESET_ALL}")


signal.signal(signal.SIGINT, signal_handler)


def sanitize_filename(name: str) -> str:
    """
    Sanitize product name for use as filename.

    Args:
        name: Product name

    Returns:
        Sanitized filename-safe string
    """
    # Remove or replace special characters
    sanitized = re.sub(r'[<>:"/\\|?*]', '', name)
    sanitized = re.sub(r'\s+', '_', sanitized.strip())
    sanitized = sanitized.lower()
    # Limit length
    if len(sanitized) > 100:
        sanitized = sanitized[:100]
    return sanitized


def load_products(filepath: str) -> List[str]:
    """
    Load product names from a text file.

    Args:
        filepath: Path to products file (one product per line)

    Returns:
        List of valid product names

    Raises:
        FileNotFoundError: If file doesn't exist
        ValueError: If no valid products found
    """
    file_path = Path(filepath)

    if not file_path.exists():
        raise FileNotFoundError(f"Products file not found: {filepath}")

    if not file_path.is_file():
        raise ValueError(f"Not a file: {filepath}")

    products = []

    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            for line_num, line in enumerate(f, 1):
                # Strip whitespace
                line = line.strip()

                # Skip empty lines
                if not line:
                    continue

                # Skip comments
                if line.startswith('#'):
                    continue

                # Validate product name
                if len(line) < 2:
                    logging.warning(
                        f"Line {line_num}: Product name too short, skipping: '{line}'")
                    continue

                if len(line) > 200:
                    logging.warning(
                        f"Line {line_num}: Product name too long, skipping: '{line[:50]}...'")
                    continue

                products.append(line)

        if not products:
            raise ValueError(f"No valid products found in {filepath}")

        logging.info(f"Loaded {len(products)} products from {filepath}")
        return products

    except UnicodeDecodeError as e:
        raise ValueError(
            f"File encoding error: {e}. Please ensure file is UTF-8 encoded.")
    except Exception as e:
        raise ValueError(f"Error reading products file: {e}")


def save_checkpoint(checkpoint_file: Path, data: dict):
    """
    Save progress checkpoint.

    Args:
        checkpoint_file: Path to checkpoint file
        data: Checkpoint data to save
    """
    try:
        with open(checkpoint_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)
        logging.debug(f"Checkpoint saved: {checkpoint_file}")
    except Exception as e:
        logging.error(f"Failed to save checkpoint: {e}")


def load_checkpoint(checkpoint_file: Path) -> Optional[dict]:
    """
    Load progress checkpoint if exists.

    Args:
        checkpoint_file: Path to checkpoint file

    Returns:
        Checkpoint data or None
    """
    if not checkpoint_file.exists():
        return None

    try:
        with open(checkpoint_file, 'r', encoding='utf-8') as f:
            data = json.load(f)
        logging.info(
            f"Loaded checkpoint: {len(data.get('completed_products', []))} products completed")
        return data
    except Exception as e:
        logging.error(f"Failed to load checkpoint: {e}")
        return None


def scrape_single_product(
    product: str,
    args: argparse.Namespace,
    config: dict
) -> Optional[dict]:
    """
    Scrape a single product.

    Args:
        product: Product name
        args: Command-line arguments
        config: Configuration dictionary

    Returns:
        Results dictionary or None if failed
    """
    try:
        # Determine which sources to use
        if args.sources and args.sources.lower() != 'all':
            source_names = [s.strip() for s in args.sources.split(',')]
        else:
            source_names = list(SCRAPER_MAP.keys())

        # Run scrapers
        logging.info(f"Running scrapers for: {product}")
        scraper_results = run_scrapers(product, source_names, config)

        if not scraper_results:
            logging.warning(f"No results from any scraper for: {product}")
            return {
                'product': product,
                'suppliers': [],
                'count': 0,
                'success': False,
                'error': 'No results from scrapers'
            }

        # Check if any scraper succeeded
        successful_scrapers = [r for r in scraper_results if r.success]
        if not successful_scrapers:
            logging.warning(f"All scrapers failed for: {product}")
            return {
                'product': product,
                'suppliers': [],
                'count': 0,
                'success': False,
                'error': 'All scrapers failed'
            }

        # Aggregate and prepare data
        aggregated_data = aggregate_and_prepare(
            scraper_results,
            min_quality=args.min_quality or 0,
            max_results=args.max_results_per_product,
            dedupe=True  # Always dedupe in batch mode
        )

        suppliers = aggregated_data.get('suppliers', [])

        if not suppliers:
            logging.warning(f"No suppliers after aggregation for: {product}")
            return {
                'product': product,
                'suppliers': [],
                'count': 0,
                'success': True,  # Scraping succeeded, just no results
                'error': None
            }

        logging.info(f"Found {len(suppliers)} suppliers for: {product}")

        return {
            'product': product,
            'suppliers': suppliers,
            'count': len(suppliers),
            'success': True,
            'error': None,
            'aggregated_data': aggregated_data  # Keep full data for analysis
        }

    except Exception as e:
        logging.error(f"Error scraping {product}: {e}", exc_info=True)
        return {
            'product': product,
            'suppliers': [],
            'count': 0,
            'success': False,
            'error': str(e)
        }


def run_batch_scrape(
    products: List[str],
    args: argparse.Namespace,
    config: dict,
    checkpoint_file: Path
) -> dict:
    """
    Run batch scraping for multiple products.

    Args:
        products: List of product names
        args: Command-line arguments
        config: Configuration dictionary
        checkpoint_file: Path to checkpoint file

    Returns:
        Batch results dictionary
    """
    global interrupted, checkpoint_data

    start_time = time.time()
    products_data = []
    successful = 0
    failed = 0
    total_suppliers = 0

    # Load checkpoint if resuming
    if args.resume:
        checkpoint = load_checkpoint(checkpoint_file)
        if checkpoint:
            checkpoint_data = checkpoint
            completed = set(checkpoint_data.get('completed_products', []))
            products_data = checkpoint_data.get('results', [])
            products = [p for p in products if p not in completed]
            logging.info(f"Resuming: {len(products)} products remaining")

    # Progress bar setup
    if HAS_TQDM and not args.quiet:
        progress_bar = tqdm(
            total=len(products),
            desc="Batch Progress",
            unit="product",
            ncols=100
        )
    else:
        progress_bar = None

    # Process each product
    for idx, product in enumerate(products, 1):
        if interrupted:
            logging.warning("Interrupted by user. Saving progress...")
            break

        # Log progress
        if not progress_bar:
            print(
                f"\n{Fore.CYAN}Processing [{idx}/{len(products)}]: {product}{Style.RESET_ALL}")

        logging.info(f"Processing product {idx}/{len(products)}: {product}")

        # Scrape product
        result = scrape_single_product(product, args, config)

        if result and result['success']:
            successful += 1
            total_suppliers += result['count']

            # Save individual file if requested
            if args.individual_files and result['suppliers']:
                save_individual_file(product, result['suppliers'], args)

            if progress_bar:
                progress_bar.set_postfix({
                    'success': successful,
                    'suppliers': total_suppliers
                })
        else:
            failed += 1
            logging.error(f"Failed to scrape: {product}")
            checkpoint_data['failed_products'].append(product)

            if not args.continue_on_error:
                logging.error(
                    "Stopping batch due to error (--continue-on-error not set)")
                break

        # Store result
        products_data.append(result)
        checkpoint_data['completed_products'].append(product)
        checkpoint_data['results'] = products_data

        # Save checkpoint every 5 products
        if idx % 5 == 0:
            save_checkpoint(checkpoint_file, checkpoint_data)

        # Update progress bar
        if progress_bar:
            progress_bar.update(1)

        # Delay between products (except for last one)
        if idx < len(products) and args.delay_between_products > 0:
            delay = args.delay_between_products
            if not args.quiet:
                logging.info(f"Waiting {delay}s before next product...")
            time.sleep(delay)

    if progress_bar:
        progress_bar.close()

    execution_time = time.time() - start_time

    # Final checkpoint save
    save_checkpoint(checkpoint_file, checkpoint_data)

    return {
        'total_products': len(products) + len(checkpoint_data.get('completed_products', [])) - len(products),
        'successful': successful,
        'failed': failed,
        'total_suppliers_found': total_suppliers,
        'products_data': products_data,
        'execution_time': execution_time,
        'interrupted': interrupted
    }


def save_individual_file(product: str, suppliers: List[dict], args: argparse.Namespace):
    """
    Save individual CSV file for a product.

    Args:
        product: Product name
        suppliers: List of supplier dictionaries
        args: Command-line arguments
    """
    try:
        # Create output directory
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        output_dir = Path(args.output_dir) / f"batch_{timestamp}"
        output_dir.mkdir(parents=True, exist_ok=True)

        # Sanitize filename
        safe_name = sanitize_filename(product)
        output_file = output_dir / f"{safe_name}.csv"

        # Export to CSV
        export_to_csv(suppliers, str(output_file), format_type='detailed')

        # Save metadata
        metadata_file = output_dir / f"{safe_name}_metadata.json"
        metadata = {
            'product': product,
            'timestamp': datetime.now().isoformat(),
            'supplier_count': len(suppliers),
            'output_file': str(output_file)
        }
        with open(metadata_file, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2)

        logging.info(f"Individual file saved: {output_file}")

    except Exception as e:
        logging.error(f"Failed to save individual file for {product}: {e}")


def consolidate_results(products_data: List[dict]) -> List[dict]:
    """
    Consolidate results from all products.

    Args:
        products_data: List of product result dictionaries

    Returns:
        Consolidated supplier list with cross-product deduplication
    """
    all_suppliers = []
    supplier_products = {}  # Track which products each supplier appears in

    # Collect all suppliers
    for product_result in products_data:
        if not product_result or not product_result.get('success'):
            continue

        product_name = product_result['product']
        suppliers = product_result.get('suppliers', [])

        for supplier in suppliers:
            # Add product_searched field
            supplier['product_searched'] = product_name

            # Track for cross-product dedup
            supplier_key = (
                supplier.get('company_name', '').lower().strip(),
                supplier.get('email', '').lower().strip()
            )

            if supplier_key in supplier_products:
                # Merge products for existing supplier
                existing_products = supplier_products[supplier_key]['products']
                if product_name not in existing_products:
                    existing_products.append(product_name)
                    supplier_products[supplier_key]['supplier']['product_searched'] = ', '.join(
                        existing_products)
            else:
                # New supplier
                supplier_products[supplier_key] = {
                    'supplier': supplier.copy(),
                    'products': [product_name]
                }
                all_suppliers.append(supplier)

    # Update product_searched field for multi-product suppliers
    for supplier in all_suppliers:
        supplier_key = (
            supplier.get('company_name', '').lower().strip(),
            supplier.get('email', '').lower().strip()
        )
        if supplier_key in supplier_products:
            products = supplier_products[supplier_key]['products']
            supplier['product_searched'] = ', '.join(products)
            supplier['product_count'] = len(products)

    # Sort by quality score and product count
    all_suppliers.sort(
        key=lambda x: (x.get('product_count', 1), x.get('quality_score', 0)),
        reverse=True
    )

    logging.info(
        f"Consolidated {len(all_suppliers)} unique suppliers from {len(products_data)} products")

    return all_suppliers


def export_master_file(
    consolidated_data: List[dict],
    filepath: str,
    format_type: str = 'detailed'
) -> bool:
    """
    Export consolidated results to master file.

    Args:
        consolidated_data: Consolidated supplier list
        filepath: Output file path
        format_type: Export format ('simple', 'detailed', 'report')

    Returns:
        True if successful, False otherwise
    """
    try:
        file_path = Path(filepath)

        # Determine format from extension if not Excel
        if file_path.suffix.lower() in ['.xlsx', '.xls']:
            if not HAS_PANDAS:
                logging.warning(
                    "Pandas not installed. Falling back to CSV export.")
                filepath = str(file_path.with_suffix('.csv'))
                export_to_csv(consolidated_data, filepath, format_type)
            else:
                export_to_excel(consolidated_data, filepath, format_type)
        else:
            export_to_csv(consolidated_data, filepath, format_type)

        logging.info(
            f"Master file saved: {filepath} ({len(consolidated_data)} suppliers)")
        return True

    except Exception as e:
        logging.error(f"Failed to export master file: {e}", exc_info=True)
        return False


def export_to_excel(data: List[dict], filepath: str, format_type: str):
    """
    Export to Excel with summary sheet.

    Args:
        data: Supplier data
        filepath: Output file path
        format_type: Export format
    """
    # Create DataFrame
    df = pd.DataFrame(data)

    # Create Excel writer
    with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
        # Write main data
        df.to_excel(writer, sheet_name='Suppliers', index=False)

        # Create summary sheet
        summary_data = generate_excel_summary(data)
        summary_df = pd.DataFrame(
            list(summary_data.items()), columns=['Metric', 'Value'])
        summary_df.to_excel(writer, sheet_name='Summary', index=False)

        # Create multi-product suppliers sheet
        multi_product = [s for s in data if s.get('product_count', 1) > 1]
        if multi_product:
            multi_df = pd.DataFrame(multi_product)
            multi_df.to_excel(writer, sheet_name='Multi-Product', index=False)


def generate_excel_summary(data: List[dict]) -> dict:
    """
    Generate summary statistics for Excel export.

    Args:
        data: Supplier data

    Returns:
        Summary dictionary
    """
    if not data:
        return {'Total Suppliers': 0}

    # Quality distribution
    high_quality = len([s for s in data if s.get('quality_score', 0) >= 70])
    medium_quality = len(
        [s for s in data if 40 <= s.get('quality_score', 0) < 70])
    low_quality = len([s for s in data if s.get('quality_score', 0) < 40])

    # Multi-product suppliers
    multi_product = len([s for s in data if s.get('product_count', 1) > 1])

    # Average quality
    avg_quality = sum(s.get('quality_score', 0) for s in data) / len(data)

    return {
        'Total Suppliers': len(data),
        'Multi-Product Suppliers': multi_product,
        'Average Quality Score': f"{avg_quality:.1f}",
        'High Quality (≥70)': high_quality,
        'Medium Quality (40-69)': medium_quality,
        'Low Quality (<40)': low_quality
    }


def generate_batch_report(batch_results: dict, products_data: List[dict]) -> dict:
    """
    Generate comprehensive batch statistics.

    Args:
        batch_results: Batch execution results
        products_data: List of product result dictionaries

    Returns:
        Report dictionary
    """
    total = batch_results['total_products']
    successful = batch_results['successful']

    # Success rate
    success_rate = (successful / total * 100) if total > 0 else 0

    # Average suppliers per product
    successful_products = [p for p in products_data if p and p.get('success')]
    avg_suppliers = (
        sum(p['count'] for p in successful_products) / len(successful_products)
        if successful_products else 0
    )

    # Products with most results
    top_products = sorted(
        successful_products,
        key=lambda x: x['count'],
        reverse=True
    )[:5]

    # Products with no results
    no_results = [
        p['product'] for p in products_data
        if p and (not p.get('success') or p['count'] == 0)
    ]

    # Multi-product suppliers
    all_suppliers = []
    for product_result in successful_products:
        all_suppliers.extend(product_result.get('suppliers', []))

    multi_product_count = len([
        s for s in all_suppliers if s.get('product_count', 1) > 1
    ])

    # Quality distribution
    if all_suppliers:
        avg_quality = sum(s.get('quality_score', 0)
                          for s in all_suppliers) / len(all_suppliers)
        high_quality = len(
            [s for s in all_suppliers if s.get('quality_score', 0) >= 70])
        medium_quality = len(
            [s for s in all_suppliers if 40 <= s.get('quality_score', 0) < 70])
        low_quality = len(
            [s for s in all_suppliers if s.get('quality_score', 0) < 40])
    else:
        avg_quality = 0
        high_quality = medium_quality = low_quality = 0

    # Execution time breakdown
    execution_time = batch_results['execution_time']
    avg_time_per_product = execution_time / total if total > 0 else 0

    return {
        'total_products': total,
        'successful': successful,
        'failed': batch_results['failed'],
        'success_rate': success_rate,
        'total_unique_suppliers': batch_results['total_suppliers_found'],
        'avg_suppliers_per_product': avg_suppliers,
        'top_products': top_products,
        'no_results': no_results,
        'multi_product_suppliers': multi_product_count,
        'avg_quality': avg_quality,
        'high_quality': high_quality,
        'medium_quality': medium_quality,
        'low_quality': low_quality,
        'execution_time': execution_time,
        'avg_time_per_product': avg_time_per_product
    }


def format_time(seconds: float) -> str:
    """Format seconds as human-readable string."""
    if seconds < 60:
        return f"{seconds:.0f}s"
    elif seconds < 3600:
        minutes = seconds / 60
        return f"{minutes:.0f}m {seconds % 60:.0f}s"
    else:
        hours = seconds / 3600
        minutes = (seconds % 3600) / 60
        return f"{hours:.0f}h {minutes:.0f}m"


def print_batch_summary(
    batch_results: dict,
    report: dict,
    output_file: str,
    args: argparse.Namespace
):
    """
    Print beautiful batch summary.

    Args:
        batch_results: Batch execution results
        report: Report dictionary
        output_file: Output file path
        args: Command-line arguments
    """
    if args.quiet:
        return

    # Header
    print(f"\n{Fore.CYAN}{'═' * 63}")
    print(f"{Fore.GREEN}{Style.BRIGHT}Batch Scraping Complete!{Style.RESET_ALL}")
    print(f"{Fore.CYAN}{'═' * 63}{Style.RESET_ALL}\n")

    # Basic stats
    print(f"{Fore.WHITE}Products Processed: {Fore.GREEN}{report['successful']}/{report['total_products']} "
          f"({report['success_rate']:.0f}%){Style.RESET_ALL}")
    print(
        f"{Fore.WHITE}Execution Time: {Fore.CYAN}{format_time(report['execution_time'])}{Style.RESET_ALL}\n")

    # Results overview
    print(f"{Fore.YELLOW}Results Overview:{Style.RESET_ALL}")
    print(
        f"  • Total Suppliers: {Fore.GREEN}{report['total_unique_suppliers']} unique{Style.RESET_ALL}")
    print(
        f"  • Avg per Product: {Fore.CYAN}{report['avg_suppliers_per_product']:.1f} suppliers{Style.RESET_ALL}")

    if report['multi_product_suppliers'] > 0:
        pct = report['multi_product_suppliers'] / \
            report['total_unique_suppliers'] * 100
        print(f"  • Multi-product: {Fore.MAGENTA}{report['multi_product_suppliers']} suppliers "
              f"({pct:.0f}%){Style.RESET_ALL}")

    print(
        f"  • Overall Quality: {Fore.YELLOW}{report['avg_quality']:.1f}/100{Style.RESET_ALL}\n")

    # Top performing products
    if report['top_products']:
        print(f"{Fore.YELLOW}Top Performing Products:{Style.RESET_ALL}")
        for idx, product in enumerate(report['top_products'][:3], 1):
            print(f"  {idx}. {Fore.WHITE}{product['product']}: "
                  f"{Fore.GREEN}{product['count']} suppliers{Style.RESET_ALL}")
        print()

    # Products with no results
    if report['no_results']:
        print(f"{Fore.RED}Products with No Results:{Style.RESET_ALL}")
        for product in report['no_results'][:3]:
            print(f"  • {product}")
        if len(report['no_results']) > 3:
            print(f"  • ... and {len(report['no_results']) - 3} more")
        print()

    # Quality distribution
    total_suppliers = report['total_unique_suppliers']
    if total_suppliers > 0:
        print(f"{Fore.YELLOW}Quality Distribution:{Style.RESET_ALL}")
        high_pct = report['high_quality'] / total_suppliers * 100
        medium_pct = report['medium_quality'] / total_suppliers * 100
        low_pct = report['low_quality'] / total_suppliers * 100

        print(
            f"  • High (≥70): {Fore.GREEN}{report['high_quality']} suppliers ({high_pct:.0f}%){Style.RESET_ALL}")
        print(
            f"  • Medium (40-69): {Fore.YELLOW}{report['medium_quality']} suppliers ({medium_pct:.0f}%){Style.RESET_ALL}")
        print(
            f"  • Low (<40): {Fore.RED}{report['low_quality']} suppliers ({low_pct:.0f}%){Style.RESET_ALL}\n")

    # Output files
    print(f"{Fore.CYAN}Output Files:{Style.RESET_ALL}")
    print(f"  • Master File: {Fore.GREEN}{output_file}{Style.RESET_ALL}")

    if args.individual_files:
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        output_dir = Path(args.output_dir) / f"batch_{timestamp}"
        print(
            f"  • Individual Files: {Fore.CYAN}{output_dir}/{Style.RESET_ALL}")

    # Footer
    print(f"\n{Fore.CYAN}{'═' * 63}{Style.RESET_ALL}\n")


def create_parser() -> argparse.ArgumentParser:
    """
    Create and configure argument parser.

    Returns:
        Configured ArgumentParser
    """
    parser = argparse.ArgumentParser(
        description='Batch Product Scraper - Scrape multiple products and generate consolidated reports',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --input products.txt
  %(prog)s --input products.txt --output master.csv --min-quality 50
  %(prog)s --input products.txt --sources exportersindia --individual-files
  %(prog)s --input products.txt --max-results-per-product 20 --delay 5
  %(prog)s --input products.txt --resume --verbose

For more information, see BATCH_SCRAPER_DOCUMENTATION.md
        """
    )

    # Required arguments
    parser.add_argument(
        '--input', '-i',
        type=str,
        required=True,
        help='Input file containing product names (one per line)'
    )

    # Optional arguments
    parser.add_argument(
        '--output', '-o',
        type=str,
        default=None,
        help='Master output file (default: batch_results_TIMESTAMP.csv)'
    )

    parser.add_argument(
        '--sources',
        type=str,
        default='all',
        help='Comma-separated list of scrapers to use (default: all)'
    )

    parser.add_argument(
        '--min-quality',
        type=int,
        default=None,
        metavar='N',
        help='Minimum quality score filter (0-100)'
    )

    parser.add_argument(
        '--max-results-per-product',
        type=int,
        default=None,
        metavar='N',
        help='Maximum results per product'
    )

    parser.add_argument(
        '--delay-between-products',
        type=int,
        default=10,
        metavar='N',
        help='Seconds to wait between products (default: 10)'
    )

    parser.add_argument(
        '--individual-files',
        action='store_true',
        help='Save separate CSV for each product'
    )

    parser.add_argument(
        '--output-dir',
        type=str,
        default='data/exports',
        help='Output directory for files (default: data/exports)'
    )

    parser.add_argument(
        '--continue-on-error',
        action='store_true',
        default=True,
        help='Continue batch if one product fails (default: True)'
    )

    parser.add_argument(
        '--resume',
        action='store_true',
        help='Resume from checkpoint if available'
    )

    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Validate products without scraping'
    )

    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Enable verbose logging'
    )

    parser.add_argument(
        '--quiet', '-q',
        action='store_true',
        help='Minimal output (errors only)'
    )

    return parser


def validate_arguments(args: argparse.Namespace) -> bool:
    """
    Validate command-line arguments.

    Args:
        args: Parsed arguments

    Returns:
        True if valid, False otherwise
    """
    # Check input file
    if not Path(args.input).exists():
        print(f"{Fore.RED}Error: Input file not found: {args.input}{Style.RESET_ALL}")
        return False

    # Check quality score range
    if args.min_quality is not None:
        if args.min_quality < 0 or args.min_quality > 100:
            print(
                f"{Fore.RED}Error: min-quality must be between 0 and 100{Style.RESET_ALL}")
            return False

    # Check max results
    if args.max_results_per_product is not None:
        if args.max_results_per_product < 1:
            print(
                f"{Fore.RED}Error: max-results-per-product must be positive{Style.RESET_ALL}")
            return False

    # Check delay
    if args.delay_between_products < 0:
        print(
            f"{Fore.RED}Error: delay-between-products must be non-negative{Style.RESET_ALL}")
        return False

    # Check output directory
    output_dir = Path(args.output_dir)
    if not output_dir.exists():
        try:
            output_dir.mkdir(parents=True, exist_ok=True)
        except Exception as e:
            print(
                f"{Fore.RED}Error: Cannot create output directory: {e}{Style.RESET_ALL}")
            return False

    return True


def main():
    """Main entry point."""
    # Parse arguments
    parser = create_parser()
    args = parser.parse_args()

    # Validate arguments
    if not validate_arguments(args):
        sys.exit(1)

    # Setup logging
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    log_file = Path('logs') / f'batch_scrape_{timestamp}.log'
    log_file.parent.mkdir(parents=True, exist_ok=True)

    log_level = logging.DEBUG if args.verbose else logging.INFO
    if args.quiet:
        log_level = logging.ERROR

    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    )

    logging.info("=" * 60)
    logging.info("Batch Product Scraper Started")
    logging.info("=" * 60)
    logging.info(f"Input file: {args.input}")
    logging.info(f"Output directory: {args.output_dir}")

    try:
        # Load products
        print(f"\n{Fore.CYAN}Loading products from {args.input}...{Style.RESET_ALL}")
        products = load_products(args.input)
        print(f"{Fore.GREEN}✓ Loaded {len(products)} products{Style.RESET_ALL}")

        # Dry run mode
        if args.dry_run:
            print(
                f"\n{Fore.YELLOW}Dry run mode - Products to scrape:{Style.RESET_ALL}")
            for idx, product in enumerate(products, 1):
                print(f"  {idx}. {product}")
            print(
                f"\n{Fore.GREEN}✓ Validation complete. Run without --dry-run to scrape.{Style.RESET_ALL}")
            sys.exit(0)

        # Load config
        config = load_config()

        # Setup checkpoint file
        checkpoint_file = Path('logs') / f'batch_checkpoint_{timestamp}.json'

        # Run batch scrape
        print(f"\n{Fore.CYAN}Starting batch scrape...{Style.RESET_ALL}")
        batch_results = run_batch_scrape(
            products, args, config, checkpoint_file)

        # Check if interrupted
        if batch_results['interrupted']:
            print(
                f"\n{Fore.YELLOW}⚠ Batch scraping interrupted. Progress saved to checkpoint.{Style.RESET_ALL}")
            print(
                f"{Fore.CYAN}Resume with: python batch_scrape.py --input {args.input} --resume{Style.RESET_ALL}")
            sys.exit(130)  # Standard Ctrl+C exit code

        # Consolidate results
        print(f"\n{Fore.CYAN}Consolidating results...{Style.RESET_ALL}")
        consolidated_data = consolidate_results(batch_results['products_data'])

        # Determine output file
        if args.output:
            output_file = args.output
        else:
            output_file = str(Path(args.output_dir) /
                              f'batch_results_{timestamp}.csv')

        # Export master file
        print(f"{Fore.CYAN}Exporting master file...{Style.RESET_ALL}")
        export_success = export_master_file(
            consolidated_data, output_file, 'detailed')

        if not export_success:
            print(f"{Fore.RED}✗ Failed to export master file{Style.RESET_ALL}")
            sys.exit(1)

        print(f"{Fore.GREEN}✓ Master file saved: {output_file}{Style.RESET_ALL}")

        # Generate report
        report = generate_batch_report(
            batch_results, batch_results['products_data'])

        # Save report as JSON
        report_file = Path(args.output_dir) / f'batch_report_{timestamp}.json'
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report, f, indent=2)
        logging.info(f"Batch report saved: {report_file}")

        # Print summary
        print_batch_summary(batch_results, report, output_file, args)

        # Cleanup checkpoint
        if checkpoint_file.exists():
            checkpoint_file.unlink()
            logging.debug("Checkpoint file cleaned up")

        # Exit with appropriate code
        if batch_results['failed'] == 0:
            logging.info("Batch scraping completed successfully")
            sys.exit(0)
        else:
            logging.warning(
                f"Batch completed with {batch_results['failed']} failures")
            sys.exit(0)  # Still exit 0 if some products succeeded

    except KeyboardInterrupt:
        print(f"\n{Fore.YELLOW}⚠ Interrupted by user{Style.RESET_ALL}")
        logging.warning("Interrupted by user")
        sys.exit(130)

    except Exception as e:
        print(f"\n{Fore.RED}✗ Fatal error: {e}{Style.RESET_ALL}")
        logging.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    main()
