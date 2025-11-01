"""
Data aggregation module for combining results from multiple scrapers.

This module provides functionality to merge, deduplicate, enrich, and rank
supplier data from multiple scraper sources. It includes a complete pipeline
for preparing export-ready datasets with quality scoring and statistics.

Main Classes:
    - ScraperResult: Dataclass for holding scraper results

Main Functions:
    - merge_results: Combine results from multiple scrapers
    - cross_source_deduplication: Aggressive deduplication across sources
    - enrich_records: Add computed fields and metadata
    - rank_suppliers: Score and rank suppliers by quality/completeness
    - aggregate_and_prepare: Complete pipeline orchestrator
    - prepare_export_data: Format data for CSV/Excel export
    - generate_quality_report: Comprehensive quality statistics
    - compare_scrapers: Performance comparison between scrapers

Example:
    >>> from utils.aggregator import ScraperResult, aggregate_and_prepare
    >>> 
    >>> # Create scraper results
    >>> result1 = ScraperResult(
    ...     scraper_name='exportersindia',
    ...     product_query='goalkeeper gloves',
    ...     results=[...],
    ...     success=True
    ... )
    >>> 
    >>> # Aggregate and prepare
    >>> final_data = aggregate_and_prepare([result1, result2])
    >>> suppliers = final_data['suppliers']
    >>> summary = final_data['summary']
"""

import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Dict, Optional, Any, Tuple
from collections import Counter, defaultdict
from urllib.parse import urlparse
import time

# Optional progress bar
try:
    from tqdm import tqdm
    HAS_TQDM = True
except ImportError:
    HAS_TQDM = False

# Import data cleaner
try:
    from .data_cleaner import clean_dataset, _calculate_similarity
    HAS_DATA_CLEANER = True
except ImportError:
    try:
        from data_cleaner import clean_dataset, _calculate_similarity
        HAS_DATA_CLEANER = True
    except ImportError:
        HAS_DATA_CLEANER = False
        logging.warning(
            "data_cleaner module not found, some features will be limited")

# Setup logging
logger = logging.getLogger(__name__)


# =============================================================================
# DATA CLASSES
# =============================================================================

@dataclass
class ScraperResult:
    """
    Container for scraper results with metadata.

    Attributes:
        scraper_name: Name of the scraper (e.g., 'exportersindia')
        product_query: Search query used
        results: List of supplier records
        scrape_timestamp: When the scraping occurred
        success: Whether scraping succeeded
        error_message: Error details if scraping failed
        metadata: Additional info (execution time, result count, etc.)

    Example:
        >>> result = ScraperResult(
        ...     scraper_name='exportersindia',
        ...     product_query='goalkeeper gloves',
        ...     results=[{'company_name': 'ABC Ltd', ...}],
        ...     success=True,
        ...     metadata={'execution_time': 12.5, 'result_count': 10}
        ... )
    """
    scraper_name: str
    product_query: str
    results: List[Dict[str, Any]]
    scrape_timestamp: datetime = field(default_factory=datetime.now)
    success: bool = True
    error_message: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self):
        """Validate and set default metadata."""
        if not self.metadata.get('result_count'):
            self.metadata['result_count'] = len(self.results)

        # Note: Source field is already included in Supplier model,
        # so we don't need to add it here. If results are dicts,
        # they should already have the source field.


# =============================================================================
# CORE AGGREGATION FUNCTIONS
# =============================================================================

def merge_results(scraper_results: List[ScraperResult]) -> List[Dict[str, Any]]:
    """
    Combine results from multiple scrapers into unified list.

    For suppliers found in multiple sources:
    - Merges into single record
    - Keeps most complete contact info
    - Combines descriptions
    - Tracks all source names
    - Uses highest quality_score

    Args:
        scraper_results: List of ScraperResult objects

    Returns:
        Unified list of supplier records with 'sources' field

    Example:
        >>> result1 = ScraperResult('scraper1', 'query', [{'company_name': 'ABC'}])
        >>> result2 = ScraperResult('scraper2', 'query', [{'company_name': 'ABC'}])
        >>> merged = merge_results([result1, result2])
        >>> merged[0]['sources']
        ['scraper1', 'scraper2']
    """
    if not scraper_results:
        logger.warning("No scraper results provided to merge_results")
        return []

    logger.info(f"Merging results from {len(scraper_results)} scrapers")

    # Collect all records
    all_records = []
    for result in scraper_results:
        if result.success and result.results:
            for record in result.results:
                # Ensure source is set
                if 'source' not in record:
                    record['source'] = result.scraper_name

                # Initialize sources list
                if 'sources' not in record:
                    record['sources'] = [result.scraper_name]

                all_records.append(record)

            logger.info(
                f"Added {len(result.results)} records from {result.scraper_name}")
        elif not result.success:
            logger.warning(
                f"Skipping failed scraper: {result.scraper_name} - {result.error_message}")

    if not all_records:
        logger.warning("No valid records found in scraper results")
        return []

    logger.info(f"Total records before merging: {len(all_records)}")

    # Group by company_name + city for basic merging
    grouped = defaultdict(list)
    for record in all_records:
        key = (
            record.get('company_name', '').lower().strip(),
            record.get('city', '').lower().strip()
        )
        grouped[key].append(record)

    # Merge duplicates
    merged_records = []
    merge_count = 0

    for key, records in grouped.items():
        if len(records) == 1:
            merged_records.append(records[0])
        else:
            # Merge multiple records
            merged = _merge_supplier_records(records)
            merged_records.append(merged)
            merge_count += 1
            logger.debug(f"Merged {len(records)} records for {key[0]}")

    logger.info(
        f"Merged {merge_count} duplicate groups, final count: {len(merged_records)}")

    return merged_records


def _merge_supplier_records(records: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Merge multiple records of the same supplier.

    Strategy:
    - Keep most complete contact info
    - Combine descriptions
    - Track all sources
    - Use highest quality_score

    Args:
        records: List of records to merge (same supplier)

    Returns:
        Single merged record
    """
    if not records:
        return {}

    if len(records) == 1:
        return records[0]

    # Start with first record as base
    merged = records[0].copy()

    # Collect all sources
    all_sources = set()
    for record in records:
        sources = record.get('sources', [record.get('source')])
        if isinstance(sources, list):
            all_sources.update(sources)
        else:
            all_sources.add(sources)

    merged['sources'] = sorted(list(all_sources))

    # Merge contact info (prefer non-empty values)
    for field in ['email', 'phone', 'website', 'address']:
        values = [r.get(field) for r in records if r.get(field)]
        if values:
            # Keep the most complete (longest) value
            merged[field] = max(values, key=lambda x: len(str(x)) if x else 0)

    # Combine descriptions
    descriptions = []
    for record in records:
        desc = record.get('description') or record.get('raw_description')
        if desc and desc not in descriptions:
            descriptions.append(desc)

    if descriptions:
        merged['description'] = ' | '.join(descriptions)

    # Use highest quality_score
    quality_scores = [r.get('quality_score', 0) for r in records]
    if quality_scores:
        merged['quality_score'] = max(quality_scores)

    # Use best data_quality label
    quality_order = {'High': 3, 'Medium': 2, 'Low': 1}
    qualities = [(r.get('data_quality', 'Low'), quality_order.get(r.get('data_quality', 'Low'), 0))
                 for r in records]
    if qualities:
        merged['data_quality'] = max(qualities, key=lambda x: x[1])[0]

    return merged


def cross_source_deduplication(
    records: List[Dict[str, Any]],
    name_threshold: float = 0.90
) -> List[Dict[str, Any]]:
    """
    Aggressive deduplication across multiple sources.

    Matching criteria:
    - Exact company_name + city match
    - Fuzzy name match (90% threshold) + same state
    - Same website domain (if available)

    When merging:
    - Combines sources list
    - Keeps record with most complete data
    - Updates quality_score

    Args:
        records: List of supplier records
        name_threshold: Similarity threshold for fuzzy name matching (0.0-1.0)

    Returns:
        Deduplicated list of records

    Example:
        >>> records = [
        ...     {'company_name': 'ABC Ltd', 'city': 'Mumbai', 'sources': ['s1']},
        ...     {'company_name': 'ABC Limited', 'city': 'Mumbai', 'sources': ['s2']}
        ... ]
        >>> deduped = cross_source_deduplication(records)
        >>> len(deduped)
        1
        >>> deduped[0]['sources']
        ['s1', 's2']
    """
    if not records:
        return []

    logger.info(
        f"Starting cross-source deduplication of {len(records)} records")

    # Build website domain index
    domain_index = defaultdict(list)
    for i, record in enumerate(records):
        website = record.get('website')
        if website:
            domain = _extract_domain(website)
            if domain:
                domain_index[domain].append(i)

    # Track which records have been merged
    merged_indices = set()
    deduplicated = []

    # Progress bar if available
    iterator = enumerate(records)
    if HAS_TQDM:
        iterator = tqdm(iterator, total=len(records), desc="Deduplicating")

    for i, record1 in iterator:
        if i in merged_indices:
            continue

        # Find potential duplicates
        duplicates = [i]

        name1 = record1.get('company_name', '').lower().strip()
        city1 = record1.get('city', '').lower().strip()
        state1 = record1.get('state', '').lower().strip()
        domain1 = _extract_domain(record1.get('website', ''))

        # Check against remaining records
        for j in range(i + 1, len(records)):
            if j in merged_indices:
                continue

            record2 = records[j]
            name2 = record2.get('company_name', '').lower().strip()
            city2 = record2.get('city', '').lower().strip()
            state2 = record2.get('state', '').lower().strip()
            domain2 = _extract_domain(record2.get('website', ''))

            is_duplicate = False

            # Check exact match (name + city)
            if name1 and name2 and city1 and city2:
                if name1 == name2 and city1 == city2:
                    is_duplicate = True
                    logger.debug(f"Exact match: {name1} ({city1})")

            # Check fuzzy match (name + state)
            if not is_duplicate and name1 and name2 and HAS_DATA_CLEANER:
                similarity = _calculate_similarity(name1, name2)
                if similarity >= name_threshold:
                    if not state1 or not state2 or state1 == state2:
                        is_duplicate = True
                        logger.debug(
                            f"Fuzzy match ({similarity:.2f}): {name1} ~ {name2}")

            # Check website domain match
            if not is_duplicate and domain1 and domain2:
                if domain1 == domain2:
                    is_duplicate = True
                    logger.debug(f"Domain match: {domain1}")

            if is_duplicate:
                duplicates.append(j)
                merged_indices.add(j)

        # Merge all duplicates into one record
        if len(duplicates) > 1:
            duplicate_records = [records[idx] for idx in duplicates]
            merged = _merge_supplier_records(duplicate_records)
            deduplicated.append(merged)
            logger.info(f"Merged {len(duplicates)} duplicate records: {name1}")
        else:
            deduplicated.append(record1)

    logger.info(
        f"Deduplication complete: {len(records)} -> {len(deduplicated)} records")

    return deduplicated


def _extract_domain(url: Optional[str]) -> Optional[str]:
    """
    Extract domain from URL for comparison.

    Args:
        url: URL string

    Returns:
        Domain name (e.g., 'example.com') or None
    """
    if not url:
        return None

    try:
        parsed = urlparse(url)
        domain = parsed.netloc or parsed.path
        # Remove www. prefix
        if domain.startswith('www.'):
            domain = domain[4:]
        return domain.lower()
    except Exception:
        return None


def enrich_records(records: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Add computed fields and metadata to records.

    Adds:
    - data_completeness: Percentage of filled fields
    - multi_source: True if found in 2+ scrapers
    - confidence_level: High/Medium/Low based on multiple factors
    - verified_contacts: True if email AND phone exist

    Args:
        records: List of supplier records

    Returns:
        List of enriched records

    Example:
        >>> records = [{'company_name': 'ABC', 'email': 'a@b.c', 'phone': '123'}]
        >>> enriched = enrich_records(records)
        >>> enriched[0]['verified_contacts']
        True
    """
    if not records:
        return []

    logger.info(f"Enriching {len(records)} records")

    # Important fields for completeness calculation
    important_fields = [
        'company_name', 'product', 'city', 'state', 'country',
        'email', 'phone', 'website', 'address', 'description'
    ]

    enriched = []
    for record in records:
        enriched_record = record.copy()

        # Calculate data completeness
        filled_fields = sum(
            1 for field in important_fields if record.get(field))
        completeness = (filled_fields / len(important_fields)) * 100
        enriched_record['data_completeness'] = round(completeness, 1)

        # Check multi-source
        sources = record.get('sources', [record.get('source', '')])
        if isinstance(sources, str):
            sources = [sources]
        enriched_record['multi_source'] = len(sources) >= 2

        # Check verified contacts
        has_email = bool(record.get('email'))
        has_phone = bool(record.get('phone'))
        enriched_record['verified_contacts'] = has_email and has_phone

        # Calculate confidence level
        confidence_score = 0

        # Multi-source boost
        if enriched_record['multi_source']:
            confidence_score += 50

        # Quality score
        quality_score = record.get('quality_score', 0)
        confidence_score += quality_score * 0.3  # 0-30 points

        # Data completeness
        confidence_score += completeness * 0.2  # 0-20 points

        # Verified contacts
        if enriched_record['verified_contacts']:
            confidence_score += 10

        # Assign confidence level
        if confidence_score >= 70:
            enriched_record['confidence_level'] = 'High'
        elif confidence_score >= 40:
            enriched_record['confidence_level'] = 'Medium'
        else:
            enriched_record['confidence_level'] = 'Low'

        enriched.append(enriched_record)

    logger.info("Record enrichment complete")

    return enriched


def rank_suppliers(
    records: List[Dict[str, Any]],
    criteria: Optional[Dict[str, int]] = None
) -> List[Dict[str, Any]]:
    """
    Score and rank suppliers by quality and completeness.

    Default criteria:
    - Multi-source (found in 2+ scrapers): +50 points
    - Quality score: 0-100 points (direct)
    - Verified contacts: +25 points
    - Data completeness >80%: +15 points

    Args:
        records: List of supplier records
        criteria: Optional custom scoring criteria dict

    Returns:
        Sorted list with rank_score and rank fields

    Example:
        >>> records = [
        ...     {'company_name': 'ABC', 'quality_score': 80, 'multi_source': True},
        ...     {'company_name': 'XYZ', 'quality_score': 50}
        ... ]
        >>> ranked = rank_suppliers(records)
        >>> ranked[0]['rank']
        1
        >>> ranked[0]['rank_score'] > ranked[1]['rank_score']
        True
    """
    if not records:
        return []

    logger.info(f"Ranking {len(records)} suppliers")

    # Default criteria
    default_criteria = {
        'multi_source_bonus': 50,
        'quality_score_weight': 1.0,
        'verified_contacts_bonus': 25,
        'high_completeness_bonus': 15  # If >80%
    }

    if criteria:
        default_criteria.update(criteria)

    # Calculate rank scores
    ranked = []
    for record in records:
        score = 0

        # Multi-source bonus
        if record.get('multi_source', False):
            score += default_criteria['multi_source_bonus']

        # Quality score
        quality = record.get('quality_score', 0)
        score += quality * default_criteria['quality_score_weight']

        # Verified contacts bonus
        if record.get('verified_contacts', False):
            score += default_criteria['verified_contacts_bonus']

        # High completeness bonus
        completeness = record.get('data_completeness', 0)
        if completeness > 80:
            score += default_criteria['high_completeness_bonus']

        record['rank_score'] = round(score, 2)
        ranked.append(record)

    # Sort by rank_score descending
    ranked.sort(key=lambda x: x['rank_score'], reverse=True)

    # Add rank positions
    for i, record in enumerate(ranked, 1):
        record['rank'] = i

    logger.info(f"Ranking complete. Top score: {ranked[0]['rank_score']:.2f}")

    return ranked


# =============================================================================
# PIPELINE ORCHESTRATOR
# =============================================================================

def aggregate_and_prepare(
    scraper_results: List[ScraperResult],
    remove_duplicates: bool = True,
    min_quality_score: int = 0,
    max_results: Optional[int] = None
) -> Dict[str, Any]:
    """
    Complete pipeline to aggregate and prepare supplier data.

    Pipeline steps:
    1. Merge results from all scrapers
    2. Clean all records (using data_cleaner if available)
    3. Cross-source deduplication (if enabled)
    4. Enrich records with computed fields
    5. Rank suppliers by quality
    6. Filter by min_quality_score
    7. Limit to max_results
    8. Generate summary statistics

    Args:
        scraper_results: List of ScraperResult objects
        remove_duplicates: Enable cross-source deduplication
        min_quality_score: Minimum quality score filter (0-100)
        max_results: Maximum number of results to return

    Returns:
        Dictionary with 'suppliers', 'summary', and 'metadata' keys

    Example:
        >>> result1 = ScraperResult('scraper1', 'query', [...])
        >>> result2 = ScraperResult('scraper2', 'query', [...])
        >>> data = aggregate_and_prepare([result1, result2])
        >>> suppliers = data['suppliers']
        >>> summary = data['summary']
        >>> print(f"Found {summary['final_count']} suppliers")
    """
    start_time = time.time()

    logger.info("="*70)
    logger.info("STARTING AGGREGATION PIPELINE")
    logger.info("="*70)

    if not scraper_results:
        logger.error("No scraper results provided")
        return {
            'suppliers': [],
            'summary': {'total_raw_results': 0, 'final_count': 0},
            'metadata': {'error': 'No scraper results provided'}
        }

    # Extract query from first successful result
    query = next(
        (r.product_query for r in scraper_results if r.success), 'unknown')

    # Step 1: Merge results
    logger.info("Step 1: Merging results from scrapers")
    merged = merge_results(scraper_results)
    total_raw = len(merged)
    logger.info(f"✓ Merged: {total_raw} total records")

    if not merged:
        logger.warning("No records to process after merging")
        return {
            'suppliers': [],
            'summary': {
                'total_raw_results': 0,
                'total_after_cleaning': 0,
                'total_after_dedup': 0,
                'final_count': 0,
                'sources_used': [r.scraper_name for r in scraper_results]
            },
            'metadata': {'query': query, 'timestamp': datetime.now()}
        }

    # Step 2: Clean records
    logger.info("Step 2: Cleaning and validating records")
    if HAS_DATA_CLEANER:
        cleaned = clean_dataset(
            merged, remove_invalid=True, remove_dupes=False, sort_by_quality=False)
    else:
        logger.warning("data_cleaner not available, skipping cleaning step")
        cleaned = merged

    total_after_cleaning = len(cleaned)
    logger.info(
        f"✓ Cleaned: {total_after_cleaning} records ({total_raw - total_after_cleaning} removed)")

    # Step 3: Cross-source deduplication
    if remove_duplicates:
        logger.info("Step 3: Cross-source deduplication")
        deduplicated = cross_source_deduplication(cleaned)
        total_after_dedup = len(deduplicated)
        logger.info(
            f"✓ Deduplicated: {total_after_dedup} records ({total_after_cleaning - total_after_dedup} merged)")
    else:
        logger.info("Step 3: Skipping deduplication (disabled)")
        deduplicated = cleaned
        total_after_dedup = len(deduplicated)

    # Step 4: Enrich records
    logger.info("Step 4: Enriching records with computed fields")
    enriched = enrich_records(deduplicated)
    logger.info(f"✓ Enriched: {len(enriched)} records")

    # Step 5: Rank suppliers
    logger.info("Step 5: Ranking suppliers")
    ranked = rank_suppliers(enriched)
    logger.info(f"✓ Ranked: {len(ranked)} records")

    # Step 6: Filter by quality score
    if min_quality_score > 0:
        logger.info(
            f"Step 6: Filtering by min_quality_score >= {min_quality_score}")
        filtered = [r for r in ranked if r.get(
            'quality_score', 0) >= min_quality_score]
        logger.info(
            f"✓ Filtered: {len(filtered)} records ({len(ranked) - len(filtered)} removed)")
    else:
        logger.info("Step 6: No quality score filter applied")
        filtered = ranked

    # Step 7: Limit results
    if max_results and len(filtered) > max_results:
        logger.info(f"Step 7: Limiting to top {max_results} results")
        limited = filtered[:max_results]
        logger.info(f"✓ Limited: {len(limited)} records")
    else:
        logger.info("Step 7: No result limit applied")
        limited = filtered

    # Step 8: Generate summary statistics
    logger.info("Step 8: Generating summary statistics")

    multi_source_count = sum(
        1 for r in limited if r.get('multi_source', False))
    avg_quality = sum(r.get('quality_score', 0)
                      for r in limited) / len(limited) if limited else 0
    sources_used = list(
        set(r.scraper_name for r in scraper_results if r.success))

    execution_time = time.time() - start_time

    summary = {
        'total_raw_results': total_raw,
        'total_after_cleaning': total_after_cleaning,
        'total_after_dedup': total_after_dedup,
        'final_count': len(limited),
        'multi_source_count': multi_source_count,
        'avg_quality_score': round(avg_quality, 2),
        'sources_used': sources_used,
        'execution_time_seconds': round(execution_time, 2)
    }

    metadata = {
        'query': query,
        'timestamp': datetime.now(),
        'filters_applied': {
            'remove_duplicates': remove_duplicates,
            'min_quality_score': min_quality_score,
            'max_results': max_results
        }
    }

    logger.info("="*70)
    logger.info("AGGREGATION PIPELINE COMPLETE")
    logger.info(f"Final Count: {summary['final_count']} suppliers")
    logger.info(
        f"Multi-Source: {multi_source_count} ({multi_source_count/len(limited)*100:.1f}%)" if limited else "Multi-Source: 0")
    logger.info(f"Avg Quality: {summary['avg_quality_score']:.1f}")
    logger.info(f"Execution Time: {execution_time:.2f}s")
    logger.info("="*70)

    return {
        'suppliers': limited,
        'summary': summary,
        'metadata': metadata
    }


# =============================================================================
# EXPORT PREPARATION
# =============================================================================

def prepare_export_data(
    aggregated_data: Dict[str, Any],
    format: str = 'detailed'
) -> List[Dict[str, Any]]:
    """
    Prepare data for CSV/Excel export with formatted columns.

    Formats:
    - 'detailed': All fields including rank_score, sources, metadata
    - 'simple': Only essential fields (company, contacts, location)
    - 'report': Detailed with summary row at top

    Args:
        aggregated_data: Output from aggregate_and_prepare()
        format: Export format ('detailed', 'simple', 'report')

    Returns:
        List of formatted records ready for export

    Example:
        >>> data = aggregate_and_prepare([...])
        >>> export_data = prepare_export_data(data, format='simple')
        >>> # Ready for CSV export
    """
    suppliers = aggregated_data.get('suppliers', [])

    if not suppliers:
        logger.warning("No suppliers to export")
        return []

    logger.info(
        f"Preparing {len(suppliers)} records for export (format: {format})")

    if format == 'simple':
        # Essential fields only
        fields_order = [
            'rank', 'company_name', 'product', 'city', 'state', 'country',
            'email', 'phone', 'website', 'address'
        ]
    elif format == 'report':
        # All fields for reporting
        fields_order = [
            'rank', 'company_name', 'product', 'city', 'state', 'country',
            'email', 'phone', 'website', 'address',
            'quality_score', 'data_quality', 'confidence_level',
            'rank_score', 'data_completeness', 'multi_source',
            'verified_contacts', 'sources', 'description'
        ]
    else:  # detailed (default)
        # Most fields in logical order
        fields_order = [
            'rank', 'company_name', 'product', 'city', 'state', 'country',
            'email', 'phone', 'website', 'address',
            'quality_score', 'data_quality', 'rank_score',
            'confidence_level', 'multi_source', 'verified_contacts',
            'data_completeness', 'sources', 'description'
        ]

    # Reorder fields
    export_data = []
    for record in suppliers:
        ordered_record = {}

        # Add fields in order
        for field in fields_order:
            if field in record:
                value = record[field]

                # Format sources list as comma-separated string
                if field == 'sources' and isinstance(value, list):
                    value = ', '.join(value)

                ordered_record[field] = value
            else:
                ordered_record[field] = None

        # Add any remaining fields (for detailed format)
        if format == 'detailed' or format == 'report':
            for key, value in record.items():
                if key not in ordered_record:
                    ordered_record[key] = value

        export_data.append(ordered_record)

    # Add summary row for report format
    if format == 'report' and export_data:
        summary = aggregated_data.get('summary', {})
        summary_row = {
            'rank': 'SUMMARY',
            'company_name': f"Total: {summary.get('final_count', 0)} suppliers",
            'quality_score': f"Avg: {summary.get('avg_quality_score', 0):.1f}",
            'multi_source': f"{summary.get('multi_source_count', 0)} multi-source",
            'sources': ', '.join(summary.get('sources_used', []))
        }
        export_data.insert(0, summary_row)

    logger.info(f"Export data prepared: {len(export_data)} records")

    return export_data


# =============================================================================
# STATISTICS & REPORTING
# =============================================================================

def generate_quality_report(suppliers: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Generate comprehensive quality statistics for dataset.

    Analyzes:
    - Quality distribution (High/Medium/Low)
    - Average quality score per source
    - Contact info completeness
    - Geographic distribution
    - Multi-source percentage

    Args:
        suppliers: List of supplier records

    Returns:
        Dictionary with comprehensive statistics

    Example:
        >>> suppliers = [...]
        >>> report = generate_quality_report(suppliers)
        >>> print(f"High quality: {report['quality_distribution']['High']}")
    """
    if not suppliers:
        return {
            'total_suppliers': 0,
            'quality_distribution': {},
            'contact_completeness': {},
            'geographic_distribution': {},
            'source_statistics': {},
            'multi_source_percentage': 0
        }

    logger.info(f"Generating quality report for {len(suppliers)} suppliers")

    # Quality distribution
    quality_dist = Counter(s.get('data_quality', 'Unknown') for s in suppliers)

    # Contact completeness
    has_email = sum(1 for s in suppliers if s.get('email'))
    has_phone = sum(1 for s in suppliers if s.get('phone'))
    has_website = sum(1 for s in suppliers if s.get('website'))
    has_address = sum(1 for s in suppliers if s.get('address'))

    total = len(suppliers)
    contact_completeness = {
        'email_percentage': round(has_email / total * 100, 1),
        'phone_percentage': round(has_phone / total * 100, 1),
        'website_percentage': round(has_website / total * 100, 1),
        'address_percentage': round(has_address / total * 100, 1),
        'verified_contacts': sum(1 for s in suppliers if s.get('verified_contacts', False))
    }

    # Geographic distribution
    city_dist = Counter(s.get('city', 'Unknown') for s in suppliers)
    state_dist = Counter(s.get('state', 'Unknown') for s in suppliers)

    # Source statistics
    source_quality = defaultdict(list)
    source_counts = Counter()

    for supplier in suppliers:
        sources = supplier.get('sources', [])
        if isinstance(sources, str):
            sources = [sources]

        quality_score = supplier.get('quality_score', 0)

        for source in sources:
            source_counts[source] += 1
            source_quality[source].append(quality_score)

    source_stats = {}
    for source, scores in source_quality.items():
        source_stats[source] = {
            'count': source_counts[source],
            'avg_quality': round(sum(scores) / len(scores), 2) if scores else 0
        }

    # Multi-source statistics
    multi_source_count = sum(
        1 for s in suppliers if s.get('multi_source', False))
    multi_source_pct = round(multi_source_count /
                             total * 100, 1) if total > 0 else 0

    # Overall quality
    avg_quality = sum(s.get('quality_score', 0)
                      for s in suppliers) / total if total > 0 else 0
    avg_completeness = sum(s.get('data_completeness', 0)
                           for s in suppliers) / total if total > 0 else 0

    report = {
        'total_suppliers': total,
        'overall_quality': {
            'average_quality_score': round(avg_quality, 2),
            'average_data_completeness': round(avg_completeness, 1)
        },
        'quality_distribution': dict(quality_dist),
        'confidence_distribution': dict(Counter(s.get('confidence_level', 'Unknown') for s in suppliers)),
        'contact_completeness': contact_completeness,
        'geographic_distribution': {
            'top_10_cities': dict(city_dist.most_common(10)),
            'top_10_states': dict(state_dist.most_common(10)),
            'unique_cities': len(city_dist),
            'unique_states': len(state_dist)
        },
        'source_statistics': source_stats,
        'multi_source_statistics': {
            'count': multi_source_count,
            'percentage': multi_source_pct
        }
    }

    logger.info("Quality report generated")

    return report


def compare_scrapers(scraper_results: List[ScraperResult]) -> Dict[str, Any]:
    """
    Compare performance and quality across scrapers.

    Compares:
    - Result counts per scraper
    - Average quality score per scraper
    - Unique suppliers per scraper
    - Overlap between scrapers
    - Execution time per scraper

    Args:
        scraper_results: List of ScraperResult objects

    Returns:
        Dictionary with comparison metrics

    Example:
        >>> results = [result1, result2, result3]
        >>> comparison = compare_scrapers(results)
        >>> print(comparison['scraper_performance'])
    """
    if not scraper_results:
        return {'error': 'No scraper results provided'}

    logger.info(f"Comparing {len(scraper_results)} scrapers")

    comparison = {
        'scraper_performance': {},
        'overlap_analysis': {},
        'success_rate': {}
    }

    # Per-scraper statistics
    for result in scraper_results:
        scraper_name = result.scraper_name

        perf = {
            'result_count': len(result.results),
            'success': result.success,
            'execution_time': result.metadata.get('execution_time', 0),
            'error_message': result.error_message
        }

        # Calculate average quality if available
        if result.results:
            quality_scores = [r.get('quality_score', 0)
                              for r in result.results if 'quality_score' in r]
            if quality_scores:
                perf['avg_quality_score'] = round(
                    sum(quality_scores) / len(quality_scores), 2)

        comparison['scraper_performance'][scraper_name] = perf

    # Success rate
    total_scrapers = len(scraper_results)
    successful = sum(1 for r in scraper_results if r.success)
    comparison['success_rate'] = {
        'total_scrapers': total_scrapers,
        'successful': successful,
        'failed': total_scrapers - successful,
        'success_percentage': round(successful / total_scrapers * 100, 1) if total_scrapers > 0 else 0
    }

    # Overlap analysis (companies found by multiple scrapers)
    if len(scraper_results) > 1:
        # Collect company names per scraper
        scraper_companies = {}
        for result in scraper_results:
            if result.success:
                companies = set(
                    r.get('company_name', '').lower().strip()
                    for r in result.results
                    if r.get('company_name')
                )
                scraper_companies[result.scraper_name] = companies

        # Calculate overlaps
        if len(scraper_companies) >= 2:
            scrapers = list(scraper_companies.keys())
            overlaps = {}

            for i, scraper1 in enumerate(scrapers):
                for scraper2 in scrapers[i+1:]:
                    overlap = scraper_companies[scraper1] & scraper_companies[scraper2]
                    key = f"{scraper1}_vs_{scraper2}"
                    overlaps[key] = {
                        'common_count': len(overlap),
                        'scraper1_unique': len(scraper_companies[scraper1] - overlap),
                        'scraper2_unique': len(scraper_companies[scraper2] - overlap)
                    }

            comparison['overlap_analysis'] = overlaps

    logger.info("Scraper comparison complete")

    return comparison


# =============================================================================
# UTILITY FUNCTIONS
# =============================================================================

def get_pipeline_summary(aggregated_data: Dict[str, Any]) -> str:
    """
    Generate human-readable summary of aggregation pipeline results.

    Args:
        aggregated_data: Output from aggregate_and_prepare()

    Returns:
        Formatted summary string
    """
    summary = aggregated_data.get('summary', {})
    metadata = aggregated_data.get('metadata', {})

    lines = [
        "="*70,
        "AGGREGATION PIPELINE SUMMARY",
        "="*70,
        f"Query: {metadata.get('query', 'N/A')}",
        f"Timestamp: {metadata.get('timestamp', 'N/A')}",
        "",
        "Results:",
        f"  Raw results: {summary.get('total_raw_results', 0)}",
        f"  After cleaning: {summary.get('total_after_cleaning', 0)}",
        f"  After deduplication: {summary.get('total_after_dedup', 0)}",
        f"  Final count: {summary.get('final_count', 0)}",
        "",
        "Quality:",
        f"  Multi-source suppliers: {summary.get('multi_source_count', 0)}",
        f"  Average quality score: {summary.get('avg_quality_score', 0):.1f}/100",
        "",
        "Sources:",
        f"  {', '.join(summary.get('sources_used', []))}",
        "",
        f"Execution time: {summary.get('execution_time_seconds', 0):.2f} seconds",
        "="*70
    ]

    return '\n'.join(lines)
