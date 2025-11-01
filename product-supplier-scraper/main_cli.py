#!/usr/bin/env python3
"""
Main CLI Application for Web Scraping Pipeline

Orchestrates multi-source scraping, data aggregation, and export.

Usage:
    python main_cli.py --product "goalkeeper gloves"
    python main_cli.py --product "cotton bags" --sources exportersindia,indiamart
    python main_cli.py --product "leather shoes" --min-quality 60 --max-results 50

Author: AI Assistant
Created: October 2024
"""

from utils.aggregator import (
    ScraperResult,
    aggregate_and_prepare,
    prepare_export_data,
    generate_quality_report,
    compare_scrapers,
    get_pipeline_summary
)
import sys
import os
import argparse
import logging
import json
import signal
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Import aggregator module

# Try to import optional dependencies
try:
    from tqdm import tqdm
    TQDM_AVAILABLE = True
except ImportError:
    TQDM_AVAILABLE = False

try:
    from colorama import init, Fore, Style, Back
    init(autoreset=True)
    COLORAMA_AVAILABLE = True
except ImportError:
    COLORAMA_AVAILABLE = False

# Configure base logger
logger = logging.getLogger(__name__)

# Global flag for graceful shutdown
INTERRUPTED = False


# =============================================================================
# LOGGING SETUP
# =============================================================================

def setup_logging(verbose: bool = False, quiet: bool = False) -> str:
    """
    Configure logging based on verbosity flags.

    Args:
        verbose: Enable DEBUG level logging to console
        quiet: Only show WARNING+ to console

    Returns:
        Path to log file
    """
    # Create logs directory
    log_dir = Path('logs')
    log_dir.mkdir(exist_ok=True)

    # Generate log filename with timestamp
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    log_file = log_dir / f'scraper_run_{timestamp}.log'

    # Determine console log level
    if quiet:
        console_level = logging.WARNING
    elif verbose:
        console_level = logging.DEBUG
    else:
        console_level = logging.INFO

    # Configure root logger
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG)

    # Remove existing handlers
    root_logger.handlers.clear()

    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(console_level)
    console_formatter = logging.Formatter(
        '%(levelname)s: %(message)s' if not verbose else
        '%(asctime)s [%(levelname)s] %(name)s: %(message)s'
    )
    console_handler.setFormatter(console_formatter)
    root_logger.addHandler(console_handler)

    # File handler (always DEBUG)
    file_handler = logging.FileHandler(log_file, encoding='utf-8')
    file_handler.setLevel(logging.DEBUG)
    file_formatter = logging.Formatter(
        '%(asctime)s [%(levelname)s] %(name)s - %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S'
    )
    file_handler.setFormatter(file_formatter)
    root_logger.addHandler(file_handler)

    logger.info(
        f"Logging configured - console: {logging.getLevelName(console_level)}, file: {log_file}")
    return str(log_file)


# =============================================================================
# SCRAPER MAPPING & ORCHESTRATION
# =============================================================================

# Scraper class mapping
SCRAPER_MAP = {
    'exportersindia': ('src.scrapers.exportersindia_scraper', 'ExportersIndiaScraper'),
    'indiamart': ('src.scrapers.selenium_indiamart_scraper', 'SeleniumIndiamartScraper'),
    # 'tradeindia': ('src.scrapers.tradeindia_scraper', 'TradeIndiaScraper'),  # Not implemented yet
}


def import_scraper_class(source_name: str) -> Optional[type]:
    """
    Dynamically import scraper class by source name.

    Args:
        source_name: Name of scraper source (e.g., 'exportersindia')

    Returns:
        Scraper class or None if import fails
    """
    if source_name not in SCRAPER_MAP:
        logger.error(f"Unknown scraper source: {source_name}")
        return None

    module_path, class_name = SCRAPER_MAP[source_name]

    try:
        # Dynamic import
        module = __import__(module_path, fromlist=[class_name])
        scraper_class = getattr(module, class_name)
        logger.debug(f"Successfully imported {class_name} from {module_path}")
        return scraper_class
    except ImportError as e:
        logger.error(f"Failed to import {class_name}: {e}")
        return None
    except AttributeError as e:
        logger.error(f"Class {class_name} not found in {module_path}: {e}")
        return None


def run_single_scraper(
    source_name: str,
    product: str,
    config: Optional[Dict] = None
) -> ScraperResult:
    """
    Run a single scraper and return ScraperResult.

    Args:
        source_name: Name of scraper source
        product: Product/keyword to search
        config: Optional configuration dictionary

    Returns:
        ScraperResult object (may have success=False if failed)
    """
    start_time = datetime.now()

    try:
        # Import scraper class
        scraper_class = import_scraper_class(source_name)
        if not scraper_class:
            return ScraperResult(
                scraper_name=source_name,
                product_query=product,
                results=[],
                scrape_timestamp=start_time,
                success=False,
                error_message=f"Failed to import scraper class",
                metadata={'execution_time': 0}
            )

        # Instantiate scraper
        logger.info(f"Running {source_name} scraper for '{product}'...")
        scraper = scraper_class(config=config)

        # Run search
        results = scraper.search_product(product)

        # Convert Supplier objects to dicts for aggregation
        # (Supplier is a Pydantic model, aggregator expects dicts)
        if results and hasattr(results[0], 'dict'):
            # Pydantic models have dict() method
            results_as_dicts = [r.dict() for r in results]
        elif results and hasattr(results[0], 'to_dict'):
            # Or custom to_dict() method
            results_as_dicts = [r.to_dict() for r in results]
        else:
            # Already dicts or empty
            results_as_dicts = results if results else []

        # Calculate execution time
        execution_time = (datetime.now() - start_time).total_seconds()

        # Create ScraperResult
        return ScraperResult(
            scraper_name=source_name,
            product_query=product,
            results=results_as_dicts,
            scrape_timestamp=start_time,
            success=True if results else False,
            error_message=None if results else "No results found",
            metadata={
                'execution_time': execution_time,
                'result_count': len(results) if results else 0
            }
        )

    except KeyboardInterrupt:
        raise  # Re-raise to handle gracefully at top level
    except Exception as e:
        execution_time = (datetime.now() - start_time).total_seconds()
        logger.error(
            f"Error running {source_name} scraper: {e}", exc_info=True)

        return ScraperResult(
            scraper_name=source_name,
            product_query=product,
            results=[],
            scrape_timestamp=start_time,
            success=False,
            error_message=str(e),
            metadata={'execution_time': execution_time}
        )


def run_scrapers(
    product: str,
    source_names: List[str],
    config: Optional[Dict] = None
) -> List[ScraperResult]:
    """
    Run multiple scrapers and collect results.

    Args:
        product: Product/keyword to search
        source_names: List of scraper source names
        config: Optional configuration dictionary

    Returns:
        List of ScraperResult objects
    """
    logger.info(f"Starting scraping for product: '{product}'")
    logger.info(f"Sources: {', '.join(source_names)}")

    scraper_results = []

    # Use tqdm if available
    if TQDM_AVAILABLE:
        iterator = tqdm(source_names, desc="Running scrapers", unit="scraper")
    else:
        iterator = source_names

    for source_name in iterator:
        if INTERRUPTED:
            logger.warning("Scraping interrupted by user")
            break

        result = run_single_scraper(source_name, product, config)
        scraper_results.append(result)

        # Log result
        if result.success:
            logger.info(
                f"✓ {source_name}: {len(result.results)} results in {result.metadata.get('execution_time', 0):.1f}s")
        else:
            logger.warning(f"✗ {source_name}: Failed - {result.error_message}")

    # Summary
    successful = sum(1 for r in scraper_results if r.success)
    logger.info(
        f"Scraping complete: {successful}/{len(scraper_results)} sources successful")

    return scraper_results


# =============================================================================
# OUTPUT & REPORTING
# =============================================================================

def colorize(text: str, color: str = 'white', style: str = 'normal') -> str:
    """
    Colorize text if colorama is available.

    Args:
        text: Text to colorize
        color: Color name (green, yellow, red, cyan, blue, magenta, white)
        style: Style (normal, bright, dim)

    Returns:
        Colorized text or plain text if colorama not available
    """
    if not COLORAMA_AVAILABLE:
        return text

    color_map = {
        'green': Fore.GREEN,
        'yellow': Fore.YELLOW,
        'red': Fore.RED,
        'cyan': Fore.CYAN,
        'blue': Fore.BLUE,
        'magenta': Fore.MAGENTA,
        'white': Fore.WHITE,
    }

    style_map = {
        'normal': Style.NORMAL,
        'bright': Style.BRIGHT,
        'dim': Style.DIM,
    }

    color_code = color_map.get(color.lower(), Fore.WHITE)
    style_code = style_map.get(style.lower(), Style.NORMAL)

    return f"{style_code}{color_code}{text}{Style.RESET_ALL}"


def print_summary(
    aggregated_data: Dict[str, Any],
    output_file: str,
    verbose: bool = False
) -> None:
    """
    Print human-readable summary of scraping results.

    Args:
        aggregated_data: Output from aggregate_and_prepare()
        output_file: Path to output file
        verbose: Show additional details
    """
    summary = aggregated_data['summary']
    metadata = aggregated_data['metadata']
    suppliers = aggregated_data['suppliers']

    # Header
    print("\n" + "=" * 60)
    print(colorize("  🎉 SCRAPING COMPLETE! 🎉", 'green', 'bright').center(60))
    print("=" * 60)

    # Basic info
    print(f"\n{colorize('Product:', 'cyan')} {metadata['query']}")
    print(
        f"{colorize('Sources:', 'cyan')} {', '.join(summary['sources_used'])}")
    print(
        f"{colorize('Timestamp:', 'cyan')} {metadata['timestamp'].strftime('%Y-%m-%d %H:%M:%S')}")

    # Results summary
    print(f"\n{colorize('Results:', 'yellow', 'bright')}")
    print(
        f"  • Total found: {colorize(str(summary['total_raw_results']), 'white', 'bright')} suppliers")
    print(
        f"  • After cleaning: {colorize(str(summary['total_after_cleaning']), 'white', 'bright')} suppliers")
    print(
        f"  • After dedup: {colorize(str(summary['total_after_dedup']), 'white', 'bright')} suppliers")
    print(
        f"  • Final count: {colorize(str(summary['final_count']), 'green', 'bright')} suppliers")

    # Multi-source
    multi_pct = (summary['multi_source_count'] / summary['final_count']
                 * 100) if summary['final_count'] > 0 else 0
    print(
        f"  • Multi-source: {colorize(str(summary['multi_source_count']), 'cyan')} suppliers ({multi_pct:.0f}%)")

    # Quality
    quality_color = 'green' if summary['avg_quality_score'] >= 70 else 'yellow' if summary['avg_quality_score'] >= 50 else 'red'
    quality_text = f"{summary['avg_quality_score']:.1f}/100"
    print(f"  • Avg quality: {colorize(quality_text, quality_color)}")

    # Quality distribution (if we have suppliers)
    if suppliers:
        report = generate_quality_report(suppliers)
        quality_dist = report.get('quality_distribution', {})

        if quality_dist:
            print(f"\n{colorize('Quality Distribution:', 'yellow', 'bright')}")
            total = report['total_suppliers']

            high = quality_dist.get('High', 0)
            medium = quality_dist.get('Medium', 0)
            low = quality_dist.get('Low', 0)

            if high > 0:
                print(
                    f"  • {colorize('High:', 'green')} {high} suppliers ({high/total*100:.0f}%)")
            if medium > 0:
                print(
                    f"  • {colorize('Medium:', 'yellow')} {medium} suppliers ({medium/total*100:.0f}%)")
            if low > 0:
                print(
                    f"  • {colorize('Low:', 'red')} {low} suppliers ({low/total*100:.0f}%)")

    # Performance
    print(f"\n{colorize('Performance:', 'yellow', 'bright')}")
    exec_time_text = f"{summary['execution_time_seconds']:.2f}s"
    print(f"  • Execution time: {colorize(exec_time_text, 'white', 'bright')}")

    # Output file
    print(f"\n{colorize('Output:', 'yellow', 'bright')}")
    print(f"  • File: {colorize(output_file, 'cyan')}")

    # Verbose details
    if verbose and suppliers:
        # Top 5 suppliers
        print(f"\n{colorize('Top 5 Suppliers:', 'magenta', 'bright')}")
        for i, supplier in enumerate(suppliers[:5], 1):
            name = supplier.get('company_name', 'Unknown')
            score = supplier.get('rank_score', 0)
            quality = supplier.get('quality_score', 0)
            multi = ' [MULTI-SOURCE]' if supplier.get('multi_source') else ''
            print(f"  {i}. {name}{colorize(multi, 'cyan')}")
            print(f"     Rank Score: {score:.1f} | Quality: {quality}/100")

        # Contact completeness
        contact_comp = report.get('contact_completeness', {})
        if contact_comp:
            print(f"\n{colorize('Contact Completeness:', 'magenta', 'bright')}")
            print(f"  • Email: {contact_comp['email_percentage']:.0f}%")
            print(f"  • Phone: {contact_comp['phone_percentage']:.0f}%")
            print(f"  • Website: {contact_comp['website_percentage']:.0f}%")
            print(
                f"  • Verified (email+phone): {contact_comp['verified_contacts']}")

        # Geographic distribution
        geo = report.get('geographic_distribution', {})
        if geo and geo.get('top_10_cities'):
            print(f"\n{colorize('Top 5 Cities:', 'magenta', 'bright')}")
            for city, count in list(geo['top_10_cities'].items())[:5]:
                print(f"  • {city}: {count} suppliers")

    # Footer
    print("\n" + "=" * 60 + "\n")


def save_metadata(
    aggregated_data: Dict[str, Any],
    output_file: str,
    args: argparse.Namespace,
    log_file: str
) -> str:
    """
    Save run metadata as JSON file alongside output.

    Args:
        aggregated_data: Output from aggregate_and_prepare()
        output_file: Path to output CSV/Excel file
        args: Command-line arguments
        log_file: Path to log file

    Returns:
        Path to metadata file
    """
    # Create metadata dict
    metadata = {
        'run_info': {
            'timestamp': datetime.now().isoformat(),
            'product_query': args.product,
            'sources_requested': args.sources,
            'output_file': output_file,
            'log_file': log_file,
        },
        'arguments': {
            'min_quality': args.min_quality,
            'max_results': args.max_results,
            'no_dedupe': args.no_dedupe,
            'format': args.format,
        },
        'summary': aggregated_data['summary'],
        'filters_applied': aggregated_data['metadata']['filters_applied'],
    }

    # Determine metadata filename
    output_path = Path(output_file)
    metadata_file = output_path.parent / f"{output_path.stem}_metadata.json"

    # Save as JSON
    with open(metadata_file, 'w', encoding='utf-8') as f:
        json.dump(metadata, f, indent=2, default=str)

    logger.info(f"Metadata saved: {metadata_file}")
    return str(metadata_file)


# =============================================================================
# MAIN PIPELINE
# =============================================================================

def validate_arguments(args: argparse.Namespace) -> None:
    """
    Validate command-line arguments.

    Args:
        args: Parsed arguments

    Raises:
        ValueError: If arguments are invalid
    """
    # Product name
    if not args.product or not args.product.strip():
        raise ValueError("Product name cannot be empty")

    if len(args.product) > 200:
        raise ValueError("Product name too long (max 200 characters)")

    # Quality score
    if not (0 <= args.min_quality <= 100):
        raise ValueError("min-quality must be between 0 and 100")

    # Max results
    if args.max_results is not None and args.max_results < 1:
        raise ValueError("max-results must be positive")

    # Format
    valid_formats = ['simple', 'detailed', 'report']
    if args.format not in valid_formats:
        raise ValueError(f"format must be one of: {', '.join(valid_formats)}")

    # Output directory
    if args.output_dir:
        output_dir = Path(args.output_dir)
        if not output_dir.exists():
            raise ValueError(
                f"Output directory does not exist: {args.output_dir}")
        if not output_dir.is_dir():
            raise ValueError(
                f"Output path is not a directory: {args.output_dir}")

    logger.debug("Arguments validated successfully")


def determine_sources(args: argparse.Namespace) -> List[str]:
    """
    Determine which scrapers to use based on arguments.

    Args:
        args: Parsed arguments

    Returns:
        List of scraper source names
    """
    if args.sources.lower() == 'all':
        # Use all available scrapers
        sources = list(SCRAPER_MAP.keys())
        logger.info(f"Using all available scrapers: {', '.join(sources)}")
    else:
        # Parse comma-separated list
        sources = [s.strip().lower() for s in args.sources.split(',')]

        # Validate each source
        invalid_sources = [s for s in sources if s not in SCRAPER_MAP]
        if invalid_sources:
            logger.warning(
                f"Invalid sources (will be skipped): {', '.join(invalid_sources)}")
            sources = [s for s in sources if s in SCRAPER_MAP]

        if not sources:
            raise ValueError("No valid scrapers specified")

        logger.info(f"Using scrapers: {', '.join(sources)}")

    return sources


def generate_output_filename(
    product: str,
    output_dir: str,
    extension: str = 'csv'
) -> str:
    """
    Generate output filename with timestamp.

    Args:
        product: Product name
        output_dir: Output directory
        extension: File extension (csv or xlsx)

    Returns:
        Full path to output file
    """
    # Clean product name for filename
    clean_product = "".join(c if c.isalnum() or c in (
        ' ', '-', '_') else '_' for c in product)
    clean_product = clean_product.replace(' ', '_').lower()[:50]

    # Generate timestamp
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

    # Create filename
    filename = f"suppliers_{clean_product}_{timestamp}.{extension}"

    # Full path
    output_path = Path(output_dir) / filename

    return str(output_path)


def export_results(
    aggregated_data: Dict[str, Any],
    output_file: str,
    format: str = 'detailed'
) -> str:
    """
    Export results to CSV or Excel file.

    Args:
        aggregated_data: Output from aggregate_and_prepare()
        output_file: Path to output file
        format: Export format (simple/detailed/report)

    Returns:
        Path to exported file
    """
    import csv

    # Prepare export data
    export_data = prepare_export_data(aggregated_data, format=format)

    if not export_data:
        logger.warning("No data to export")
        return output_file

    # Ensure output directory exists
    output_path = Path(output_file)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    # Export to CSV
    if output_path.suffix.lower() == '.csv':
        with open(output_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=export_data[0].keys())
            writer.writeheader()
            writer.writerows(export_data)

        logger.info(
            f"Exported {len(export_data)} records to CSV: {output_file}")

    # Export to Excel (if xlsxwriter available)
    elif output_path.suffix.lower() in ['.xlsx', '.xls']:
        try:
            import pandas as pd
            df = pd.DataFrame(export_data)
            df.to_excel(output_file, index=False, engine='openpyxl')
            logger.info(
                f"Exported {len(export_data)} records to Excel: {output_file}")
        except ImportError:
            logger.error(
                "pandas/openpyxl not installed - cannot export to Excel")
            # Fallback to CSV
            csv_file = output_file.rsplit('.', 1)[0] + '.csv'
            with open(csv_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=export_data[0].keys())
                writer.writeheader()
                writer.writerows(export_data)
            logger.info(f"Exported to CSV instead: {csv_file}")
            return csv_file

    else:
        logger.error(f"Unsupported file extension: {output_path.suffix}")
        raise ValueError(f"Unsupported file extension: {output_path.suffix}")

    return output_file


def main_pipeline(args: argparse.Namespace) -> Tuple[Dict[str, Any], str]:
    """
    Execute the complete scraping and aggregation pipeline.

    Args:
        args: Parsed command-line arguments

    Returns:
        Tuple of (aggregated_data, output_filepath)

    Raises:
        Exception: If pipeline fails
    """
    # Validate arguments
    validate_arguments(args)

    # Determine sources
    source_names = determine_sources(args)

    # Load configuration (optional - can pass None to use defaults)
    config = None
    try:
        from config import ALL_SETTINGS
        config = ALL_SETTINGS
        logger.debug("Loaded configuration from config.py")
    except ImportError:
        logger.debug("No config.py found - using defaults")

    # Run scrapers
    scraper_results = run_scrapers(args.product, source_names, config)

    # Check if any scrapers succeeded
    successful_results = [r for r in scraper_results if r.success]
    if not successful_results:
        raise Exception("All scrapers failed - no data to process")

    logger.info(
        f"Processing data from {len(successful_results)} successful scrapers...")

    # Aggregate and prepare data
    aggregated_data = aggregate_and_prepare(
        scraper_results,
        remove_duplicates=(not args.no_dedupe),
        min_quality_score=args.min_quality,
        max_results=args.max_results
    )

    # Check if we have results after filtering
    if aggregated_data['summary']['final_count'] == 0:
        logger.warning("No suppliers remaining after filtering")
        raise Exception("No suppliers found matching criteria")

    # Generate output filename if not specified
    if args.output:
        output_file = args.output
        # Add extension if not present
        if not output_file.endswith(('.csv', '.xlsx', '.xls')):
            output_file += '.csv'
    else:
        output_dir = args.output_dir if args.output_dir else 'data/exports'
        extension = 'csv'  # Default to CSV
        output_file = generate_output_filename(
            args.product, output_dir, extension)

    # Export results
    output_file = export_results(
        aggregated_data, output_file, format=args.format)

    return aggregated_data, output_file


# =============================================================================
# SIGNAL HANDLING
# =============================================================================

def signal_handler(signum, frame):
    """Handle Ctrl+C gracefully."""
    global INTERRUPTED
    INTERRUPTED = True
    logger.warning("\n\nInterrupted by user - cleaning up...")
    print(colorize(
        "\n\n⚠️  Interrupted by user - saving partial results...\n", 'yellow', 'bright'))


# =============================================================================
# CLI ARGUMENT PARSER
# =============================================================================

def create_parser() -> argparse.ArgumentParser:
    """
    Create and configure argument parser.

    Returns:
        Configured ArgumentParser
    """
    parser = argparse.ArgumentParser(
        description='Web Scraping Pipeline - Multi-source supplier data aggregation',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  %(prog)s --product "goalkeeper gloves"
  %(prog)s --product "cotton bags" --sources exportersindia,indiamart
  %(prog)s --product "leather shoes" --min-quality 60 --max-results 50
  %(prog)s --product "sports equipment" --format detailed --output results.csv
  %(prog)s --product "medical supplies" --sources all --verbose

Available Sources:
  - exportersindia  : ExportersIndia.com scraper
  - indiamart       : IndiaMart.com scraper (Selenium-based)
  - all             : Use all available scrapers (default)

Output Formats:
  - simple   : Essential fields only (company, contacts, location)
  - detailed : Full information with quality metrics (default)
  - report   : All fields plus summary row at top
        """
    )

    # Required arguments
    parser.add_argument(
        '--product',
        type=str,
        required=True,
        help='Product name or keyword to search for'
    )

    # Optional arguments
    parser.add_argument(
        '--sources',
        type=str,
        default='all',
        help='Comma-separated list of scrapers or "all" (default: all)'
    )

    parser.add_argument(
        '--output',
        type=str,
        default=None,
        help='Output filename (default: auto-generated with timestamp)'
    )

    parser.add_argument(
        '--format',
        type=str,
        choices=['simple', 'detailed', 'report'],
        default='detailed',
        help='Export format (default: detailed)'
    )

    parser.add_argument(
        '--min-quality',
        type=int,
        default=0,
        metavar='SCORE',
        help='Minimum quality score (0-100, default: 0)'
    )

    parser.add_argument(
        '--max-results',
        type=int,
        default=None,
        metavar='N',
        help='Maximum number of results (default: unlimited)'
    )

    parser.add_argument(
        '--no-dedupe',
        action='store_true',
        help='Skip deduplication (default: deduplication enabled)'
    )

    parser.add_argument(
        '--output-dir',
        type=str,
        default=None,
        help='Output directory (default: data/exports/)'
    )

    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Enable verbose logging (DEBUG level)'
    )

    parser.add_argument(
        '--quiet', '-q',
        action='store_true',
        help='Suppress console output except errors'
    )

    return parser


# =============================================================================
# MAIN ENTRY POINT
# =============================================================================

def main():
    """Main entry point for CLI application."""
    # Register signal handler for Ctrl+C
    signal.signal(signal.SIGINT, signal_handler)

    # Parse arguments
    parser = create_parser()
    args = parser.parse_args()

    # Setup logging
    log_file = setup_logging(verbose=args.verbose, quiet=args.quiet)

    try:
        # Print header (unless quiet)
        if not args.quiet:
            print("\n" + "=" * 60)
            print(colorize("  WEB SCRAPING PIPELINE", 'cyan', 'bright').center(60))
            print("=" * 60)
            print(f"\n{colorize('Product:', 'cyan')} {args.product}")
            print(f"{colorize('Sources:', 'cyan')} {args.sources}")
            if args.min_quality > 0:
                print(f"{colorize('Min Quality:', 'cyan')} {args.min_quality}/100")
            if args.max_results:
                print(f"{colorize('Max Results:', 'cyan')} {args.max_results}")
            print()

        # Run pipeline
        aggregated_data, output_file = main_pipeline(args)

        # Save metadata
        metadata_file = save_metadata(
            aggregated_data, output_file, args, log_file)

        # Print summary (unless quiet)
        if not args.quiet:
            print_summary(aggregated_data, output_file, verbose=args.verbose)
        else:
            # At least show output file
            print(f"Output: {output_file}")

        # Success
        logger.info("Pipeline completed successfully")
        return 0

    except KeyboardInterrupt:
        print(colorize("\n\n⚠️  Operation cancelled by user\n", 'yellow', 'bright'))
        logger.warning("Operation cancelled by user")
        return 130  # Standard exit code for Ctrl+C

    except ValueError as e:
        print(colorize(f"\n❌ Invalid argument: {e}\n", 'red', 'bright'))
        logger.error(f"Invalid argument: {e}")
        return 1

    except Exception as e:
        print(colorize(f"\n❌ Error: {e}\n", 'red', 'bright'))
        logger.error(f"Pipeline failed: {e}", exc_info=True)

        if args.verbose:
            print(colorize("Check log file for details:", 'yellow'))
            print(f"  {log_file}\n")

        return 1


if __name__ == "__main__":
    sys.exit(main())
