"""
CSVExporter for exporting supplier data to CSV format.

This module provides functionality to export scraped supplier data to CSV files
using pandas for data manipulation and formatting. The exporter handles empty
datasets, provides proper column formatting, and includes comprehensive error
handling and logging.

Features:
- Automatic filename generation with timestamps
- Configurable column ordering and naming
- Data deduplication and sorting
- Comprehensive error handling
- Statistics logging
- UTF-8 encoding support

Example usage:
    suppliers = [supplier1, supplier2, ...]
    exporter = CSVExporter(suppliers)
    filepath = exporter.export('my_suppliers.csv')
    print(f"Saved to: {filepath}")
"""

import pandas as pd
from typing import List, Optional
from pathlib import Path
from datetime import datetime

from ..models import Supplier
from ..utils import get_logger


class CSVExporter:
    """
    Exporter class for converting supplier data to CSV format.

    This class handles the conversion of Supplier objects to CSV files with
    proper formatting, error handling, and statistics reporting. It uses
    pandas for data manipulation and provides options for custom filenames
    and column ordering.

    Attributes:
        suppliers: List of Supplier objects to export
        logger: Logger instance for operation tracking

    Example:
        suppliers = [supplier1, supplier2, supplier3]
        exporter = CSVExporter(suppliers)

        # Export with auto-generated filename
        filepath = exporter.export()

        # Export with custom filename
        filepath = exporter.export('custom_suppliers.csv')
    """

    def __init__(self, suppliers: List[Supplier]):
        """
        Initialize the CSV exporter with supplier data.

        Args:
            suppliers: List of Supplier objects to export
        """
        self.suppliers = suppliers
        self.logger = get_logger(f"{__name__}.CSVExporter")

        # Log initialization
        supplier_count = len(self.suppliers)
        self.logger.info(
            f"CSVExporter initialized with {supplier_count} suppliers")

        if supplier_count == 0:
            self.logger.warning("No suppliers provided for export")
        else:
            # Log source statistics
            sources = {}
            for supplier in self.suppliers:
                source = supplier.source
                sources[source] = sources.get(source, 0) + 1

            source_summary = ", ".join(
                [f"{source}: {count}" for source, count in sources.items()])
            self.logger.debug(f"Supplier sources: {source_summary}")

    def export(self, filename: Optional[str] = None) -> str:
        """
        Export suppliers to CSV file.

        Creates a CSV file with properly formatted supplier data. If no filename
        is provided, generates one with timestamp. Creates the exports directory
        if it doesn't exist.

        Args:
            filename: Optional custom filename. If None, auto-generates with timestamp

        Returns:
            str: Full path to the exported CSV file

        Raises:
            PermissionError: If unable to write to the target directory
            OSError: If there are file system related errors
        """
        try:
            # Generate filename if not provided
            if filename is None:
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                filename = f"suppliers_{timestamp}.csv"

            # Ensure filename has .csv extension
            if not filename.lower().endswith('.csv'):
                filename += '.csv'

            # Create full path
            exports_dir = Path('data/exports')
            filepath = exports_dir / filename

            self.logger.info(
                f"Exporting {len(self.suppliers)} suppliers to: {filepath}")

            # Create exports directory if it doesn't exist
            try:
                exports_dir.mkdir(parents=True, exist_ok=True)
                self.logger.debug(
                    f"Created/verified exports directory: {exports_dir}")
            except OSError as e:
                self.logger.error(f"Failed to create exports directory: {e}")
                raise

            # Prepare DataFrame
            df = self._prepare_dataframe()

            # Export to CSV
            try:
                df.to_csv(filepath, index=False, encoding='utf-8')
                self.logger.info(
                    f"Successfully exported {len(df)} suppliers to {filepath}")

                # Log statistics
                self._log_export_statistics(df)

                return str(filepath)

            except PermissionError as e:
                self.logger.error(
                    f"Permission denied writing to {filepath}: {e}")
                raise
            except OSError as e:
                self.logger.error(
                    f"File system error writing to {filepath}: {e}")
                raise

        except Exception as e:
            self.logger.error(f"Unexpected error during CSV export: {e}")
            raise

    def _prepare_dataframe(self) -> pd.DataFrame:
        """
        Convert suppliers list to properly formatted pandas DataFrame.

        This method handles data conversion, column renaming, ordering,
        deduplication, and sorting.

        Returns:
            pd.DataFrame: Formatted DataFrame ready for export
        """
        self.logger.debug("Preparing DataFrame from supplier data")

        # Define column mapping for readability
        columns = {
            'company_name': 'Company Name',
            'product': 'Product',
            'city': 'City',
            'state': 'State',
            'website': 'Website',
            'email': 'Email',
            'phone': 'Phone',
            'source': 'Source',
            'scraped_date': 'Scraped Date'
        }

        if not self.suppliers:
            # Create empty DataFrame with correct columns
            self.logger.info("Creating empty DataFrame with column headers")
            df = pd.DataFrame(columns=list(columns.values()))
            return df

        # Convert suppliers to list of dictionaries
        try:
            data = []
            for supplier in self.suppliers:
                supplier_dict = supplier.to_dict()
                data.append(supplier_dict)

            self.logger.debug(
                f"Converted {len(data)} suppliers to dictionary format")

            # Create DataFrame
            df = pd.DataFrame(data)

            # Handle missing columns (add them with None values)
            for col in columns.keys():
                if col not in df.columns:
                    df[col] = None
                    self.logger.debug(f"Added missing column: {col}")

            # Rename columns for readability
            df = df.rename(columns=columns)

            # Reorder columns
            column_order = list(columns.values())
            df = df[column_order]

            # Remove duplicates (same company + product combination)
            initial_count = len(df)
            df = df.drop_duplicates(
                subset=['Company Name', 'Product'], keep='first')
            duplicate_count = initial_count - len(df)

            if duplicate_count > 0:
                self.logger.info(
                    f"Removed {duplicate_count} duplicate entries")

            # Sort by company name
            df = df.sort_values('Company Name', ascending=True)
            self.logger.debug("Sorted suppliers by company name")

            # Format scraped_date column for better readability
            if 'Scraped Date' in df.columns and not df['Scraped Date'].isna().all():
                try:
                    # Convert to datetime and format
                    df['Scraped Date'] = pd.to_datetime(
                        df['Scraped Date']).dt.strftime('%Y-%m-%d %H:%M:%S')
                    self.logger.debug("Formatted scraped date column")
                except Exception as e:
                    self.logger.warning(f"Could not format scraped date: {e}")

            return df

        except Exception as e:
            self.logger.error(f"Error preparing DataFrame: {e}")
            # Return empty DataFrame on error
            return pd.DataFrame(columns=list(columns.values()))

    def _log_export_statistics(self, df: pd.DataFrame) -> None:
        """
        Log detailed statistics about the exported data.

        Args:
            df: The DataFrame that was exported
        """
        try:
            total_rows = len(df)

            if total_rows == 0:
                self.logger.info("Export statistics: Empty dataset")
                return

            # Count unique companies
            unique_companies = df['Company Name'].nunique()

            # Count by source
            sources = df['Source'].value_counts().to_dict()

            # Count entries with contact information
            with_email = df['Email'].notna().sum()
            with_phone = df['Phone'].notna().sum()
            with_website = df['Website'].notna().sum()

            # Count entries with location information
            with_city = df['City'].notna().sum()
            with_state = df['State'].notna().sum()

            # Log statistics
            self.logger.info("=== Export Statistics ===")
            self.logger.info(f"Total suppliers exported: {total_rows}")
            self.logger.info(f"Unique companies: {unique_companies}")

            # Source breakdown
            source_details = []
            for source, count in sources.items():
                percentage = (count / total_rows) * 100
                source_details.append(f"{source}: {count} ({percentage:.1f}%)")
            self.logger.info(f"Sources: {', '.join(source_details)}")

            # Contact information completeness
            self.logger.info("Contact Info Completeness:")
            self.logger.info(
                f"  - Email: {with_email}/{total_rows} ({(with_email/total_rows)*100:.1f}%)")
            self.logger.info(
                f"  - Phone: {with_phone}/{total_rows} ({(with_phone/total_rows)*100:.1f}%)")
            self.logger.info(
                f"  - Website: {with_website}/{total_rows} ({(with_website/total_rows)*100:.1f}%)")

            # Location information completeness
            self.logger.info("Location Info Completeness:")
            self.logger.info(
                f"  - City: {with_city}/{total_rows} ({(with_city/total_rows)*100:.1f}%)")
            self.logger.info(
                f"  - State: {with_state}/{total_rows} ({(with_state/total_rows)*100:.1f}%)")

        except Exception as e:
            self.logger.error(f"Error generating export statistics: {e}")


# Convenience function for quick exports
def export_to_csv(suppliers: List[Supplier], filename: Optional[str] = None) -> str:
    """
    Convenience function to quickly export suppliers to CSV.

    Args:
        suppliers: List of Supplier objects to export
        filename: Optional filename. If None, auto-generates with timestamp

    Returns:
        str: Full path to the exported CSV file
    """
    exporter = CSVExporter(suppliers)
    return exporter.export(filename)
