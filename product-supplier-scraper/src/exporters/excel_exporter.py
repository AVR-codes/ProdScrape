"""
ExcelExporter for exporting supplier data to Excel format with formatting.

This module provides functionality to export scraped supplier data to Excel files
using pandas and openpyxl for data manipulation and formatting. The exporter creates
multiple sheets (data and summary), applies professional formatting, and includes
comprehensive error handling and logging.

Features:
- Multiple Excel sheets (Suppliers + Summary statistics)
- Professional formatting (bold headers, auto-fit columns, filters)
- Frozen header rows for easy navigation
- Summary statistics on separate sheet
- Data deduplication and sorting
- Comprehensive error handling
- Statistics logging

Example usage:
    suppliers = [supplier1, supplier2, ...]
    exporter = ExcelExporter(suppliers)
    filepath = exporter.export('my_suppliers.xlsx')
    print(f"Excel file saved: {filepath}")
"""

import pandas as pd
from typing import List, Optional, Dict, Any
from pathlib import Path
from datetime import datetime

try:
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.utils.dataframe import dataframe_to_rows
    from openpyxl.worksheet.table import Table, TableStyleInfo
    OPENPYXL_AVAILABLE = True
except ImportError:
    OPENPYXL_AVAILABLE = False
    openpyxl = None

from ..models import Supplier
from ..utils import get_logger


class ExcelExporter:
    """
    Exporter class for converting supplier data to Excel format with formatting.

    This class handles the conversion of Supplier objects to Excel files with
    professional formatting, multiple sheets, and comprehensive statistics.
    It uses pandas and openpyxl for data manipulation and Excel-specific features.

    Attributes:
        suppliers: List of Supplier objects to export
        logger: Logger instance for operation tracking

    Example:
        suppliers = [supplier1, supplier2, supplier3]
        exporter = ExcelExporter(suppliers)

        # Export with auto-generated filename
        filepath = exporter.export()

        # Export with custom filename
        filepath = exporter.export('quarterly_suppliers.xlsx')

    Raises:
        ImportError: If openpyxl is not installed
        ValueError: If suppliers list is None
        FileNotFoundError: If export directory cannot be created
        PermissionError: If file cannot be written due to permissions
    """

    def __init__(self, suppliers: List[Supplier]):
        """
        Initialize the ExcelExporter with supplier data.

        Args:
            suppliers: List of Supplier objects to export

        Raises:
            ImportError: If openpyxl is not installed
            ValueError: If suppliers is None
        """
        if not OPENPYXL_AVAILABLE:
            raise ImportError(
                "openpyxl is required for Excel export functionality. "
                "Please install it with: pip install openpyxl"
            )

        if suppliers is None:
            raise ValueError("Suppliers list cannot be None")

        self.suppliers = suppliers
        self.logger = get_logger(self.__class__.__name__)

        # Log initialization details
        self.logger.info(
            f"Initialized ExcelExporter with {len(suppliers)} suppliers")
        if suppliers:
            sources = set(supplier.source for supplier in suppliers)
            self.logger.debug(f"Data sources: {', '.join(sorted(sources))}")

    def export(self, filename: Optional[str] = None) -> str:
        """
        Export suppliers to Excel file with formatting.

        Creates an Excel file with multiple sheets:
        - 'Suppliers': Main data with formatted table
        - 'Summary': Statistics and breakdown analysis

        Args:
            filename: Optional custom filename (must end with .xlsx)
                     If None, generates timestamp-based filename

        Returns:
            str: Full path to the exported Excel file

        Raises:
            FileNotFoundError: If export directory cannot be created
            PermissionError: If file cannot be written
            ValueError: If filename doesn't end with .xlsx
        """
        try:
            # Generate filename if not provided
            if filename is None:
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                filename = f"suppliers_{timestamp}.xlsx"
            elif not filename.endswith('.xlsx'):
                filename = f"{filename}.xlsx"

            # Create export directory
            exports_dir = Path("data/exports")
            exports_dir.mkdir(parents=True, exist_ok=True)
            filepath = exports_dir / filename

            self.logger.info(f"Starting Excel export to: {filepath}")

            # Prepare data
            df = self._prepare_dataframe()
            self.logger.debug(f"Prepared DataFrame with {len(df)} rows")

            # Create Excel writer
            with pd.ExcelWriter(str(filepath), engine='openpyxl') as writer:
                # Write main suppliers sheet
                df.to_excel(writer, sheet_name='Suppliers', index=False)
                self.logger.debug("Written Suppliers sheet")

                # Create summary sheet
                self._create_summary_sheet(writer, df)
                self.logger.debug("Created Summary sheet")

                # Apply formatting to both sheets
                self._apply_formatting(writer, 'Suppliers')
                self._apply_formatting(writer, 'Summary')
                self.logger.debug("Applied formatting to all sheets")

            # Log export statistics
            self._log_export_statistics(df)

            self.logger.info(
                f"Successfully exported {len(df)} suppliers to {filepath}")
            return str(filepath.absolute())

        except PermissionError as e:
            error_msg = f"Permission denied writing to {filepath}: {e}"
            self.logger.error(error_msg)
            raise PermissionError(error_msg)
        except Exception as e:
            error_msg = f"Error exporting to Excel: {e}"
            self.logger.error(error_msg)
            raise

    def _prepare_dataframe(self) -> pd.DataFrame:
        """
        Convert suppliers to pandas DataFrame with proper formatting.

        Processes the supplier data by:
        - Converting to DataFrame
        - Mapping to human-readable column names
        - Removing duplicates based on company+product
        - Sorting alphabetically by company name
        - Formatting dates

        Returns:
            pd.DataFrame: Processed supplier data
        """
        if not self.suppliers:
            self.logger.warning(
                "No suppliers to export, creating empty DataFrame")
            # Create empty DataFrame with proper columns for consistency
            columns = ['Company Name', 'Product', 'City', 'State',
                       'Website', 'Email', 'Phone', 'Source', 'Scraped Date']
            return pd.DataFrame(columns=columns)

        # Convert suppliers to dictionaries
        data = []
        for supplier in self.suppliers:
            data.append({
                'company_name': supplier.company_name,
                'product': supplier.product,
                'city': supplier.city,
                'state': supplier.state,
                'website': supplier.website,
                'email': supplier.email,
                'phone': supplier.phone,
                'source': supplier.source,
                'scraped_date': supplier.scraped_date.strftime('%Y-%m-%d %H:%M:%S') if supplier.scraped_date else None
            })

        # Create DataFrame
        df = pd.DataFrame(data)

        # Map to human-readable column names
        column_mapping = {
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
        df = df.rename(columns=column_mapping)

        # Remove duplicates based on company name and product
        initial_count = len(df)
        df = df.drop_duplicates(
            subset=['Company Name', 'Product'], keep='first')
        final_count = len(df)

        if initial_count > final_count:
            duplicates_removed = initial_count - final_count
            self.logger.info(f"Removed {duplicates_removed} duplicate entries")

        # Sort by company name
        df = df.sort_values('Company Name', ignore_index=True)

        # Reorder columns for better presentation
        desired_order = ['Company Name', 'Product', 'City', 'State',
                         'Website', 'Email', 'Phone', 'Source', 'Scraped Date']
        df = df.reindex(columns=desired_order)

        return df

    def _create_summary_sheet(self, writer: pd.ExcelWriter, df: pd.DataFrame) -> None:
        """
        Create summary statistics sheet with key metrics.

        Creates a separate sheet with:
        - Total suppliers count
        - Unique companies count
        - Data source breakdown
        - Export timestamp
        - Top 10 cities by supplier count
        - Top 10 states by supplier count

        Args:
            writer: Excel writer object
            df: Main suppliers DataFrame
        """
        # Calculate summary statistics
        total_suppliers = len(df)
        unique_companies = df['Company Name'].nunique() if not df.empty else 0

        # Create summary data
        summary_data = []

        # Basic statistics
        summary_data.extend([
            ['Metric', 'Value'],
            ['Total Suppliers', total_suppliers],
            ['Unique Companies', unique_companies],
            ['Export Date', datetime.now().strftime('%Y-%m-%d %H:%M:%S')],
            ['', ''],  # Empty row for spacing
        ])

        # Data sources breakdown
        if not df.empty and 'Source' in df.columns:
            summary_data.append(['Data Sources Breakdown', ''])
            source_counts = df['Source'].value_counts()
            for source, count in source_counts.items():
                percentage = (count / total_suppliers *
                              100) if total_suppliers > 0 else 0
                summary_data.append(
                    [f"  {source}", f"{count} ({percentage:.1f}%)"])
            summary_data.append(['', ''])  # Empty row

        # Top 10 cities
        if not df.empty and 'City' in df.columns:
            summary_data.append(['Top 10 Cities', ''])
            city_counts = df['City'].value_counts().head(10)
            for city, count in city_counts.items():
                if pd.notna(city):
                    summary_data.append([f"  {city}", count])
            summary_data.append(['', ''])  # Empty row

        # Top 10 states
        if not df.empty and 'State' in df.columns:
            summary_data.append(['Top 10 States', ''])
            state_counts = df['State'].value_counts().head(10)
            for state, count in state_counts.items():
                if pd.notna(state):
                    summary_data.append([f"  {state}", count])

        # Create summary DataFrame and write to Excel
        summary_df = pd.DataFrame(summary_data)
        summary_df.to_excel(writer, sheet_name='Summary',
                            index=False, header=False)

    def _apply_formatting(self, writer: pd.ExcelWriter, sheet_name: str) -> None:
        """
        Apply professional formatting to Excel sheet.

        Applies the following formatting:
        - Bold headers with background color
        - Auto-fit column widths
        - Add autofilter to data
        - Freeze top row
        - Center alignment for headers

        Args:
            writer: Excel writer object
            sheet_name: Name of the sheet to format
        """
        try:
            workbook = writer.book
            worksheet = writer.sheets[sheet_name]

            if sheet_name == 'Suppliers':
                # Format the suppliers data sheet
                self._format_suppliers_sheet(worksheet)
            elif sheet_name == 'Summary':
                # Format the summary sheet
                self._format_summary_sheet(worksheet)

        except Exception as e:
            self.logger.warning(
                f"Could not apply formatting to {sheet_name}: {e}")

    def _format_suppliers_sheet(self, worksheet) -> None:
        """
        Format the main suppliers data sheet.

        Args:
            worksheet: openpyxl worksheet object
        """
        # Define styles
        header_font = Font(bold=True, color="FFFFFF")
        header_fill = PatternFill(
            start_color="366092", end_color="366092", fill_type="solid")
        header_alignment = Alignment(horizontal="center", vertical="center")

        # Format header row (row 1)
        for cell in worksheet[1]:
            cell.font = header_font
            cell.fill = header_fill
            cell.alignment = header_alignment

        # Auto-fit column widths
        for column_cells in worksheet.columns:
            length = max(len(str(cell.value or "")) for cell in column_cells)
            worksheet.column_dimensions[column_cells[0].column_letter].width = min(
                length + 2, 50)

        # Add autofilter to the data range
        if worksheet.max_row > 1:
            from openpyxl.utils import get_column_letter
            max_col_letter = get_column_letter(worksheet.max_column)
            worksheet.auto_filter.ref = f"A1:{max_col_letter}{worksheet.max_row}"

        # Freeze top row
        worksheet.freeze_panes = "A2"

    def _format_summary_sheet(self, worksheet) -> None:
        """
        Format the summary statistics sheet.

        Args:
            worksheet: openpyxl worksheet object
        """
        # Define styles
        title_font = Font(bold=True, size=12)
        section_font = Font(bold=True, color="366092")

        # Format key cells
        for row in worksheet.iter_rows():
            for cell in row:
                if cell.value and isinstance(cell.value, str):
                    # Format section headers
                    if any(keyword in str(cell.value) for keyword in ['Breakdown', 'Top 10', 'Metric']):
                        cell.font = section_font
                    # Format metric labels
                    elif any(keyword in str(cell.value) for keyword in ['Total', 'Unique', 'Export']):
                        cell.font = title_font

        # Auto-fit column widths
        for column_cells in worksheet.columns:
            length = max(len(str(cell.value or "")) for cell in column_cells)
            worksheet.column_dimensions[column_cells[0].column_letter].width = min(
                length + 2, 40)

    def _log_export_statistics(self, df: pd.DataFrame) -> None:
        """
        Log comprehensive export statistics.

        Args:
            df: Exported DataFrame for statistics calculation
        """
        if df.empty:
            self.logger.info("=== Export Statistics ===")
            self.logger.info("No data to export")
            return

        total_suppliers = len(df)
        unique_companies = df['Company Name'].nunique()

        self.logger.info("=== Export Statistics ===")
        self.logger.info(f"Total suppliers exported: {total_suppliers}")
        self.logger.info(f"Unique companies: {unique_companies}")

        # Source breakdown
        if 'Source' in df.columns:
            source_counts = df['Source'].value_counts()
            sources_str = ", ".join([f"{source}: {count} ({count/total_suppliers*100:.1f}%)"
                                     for source, count in source_counts.items()])
            self.logger.info(f"Sources: {sources_str}")

        # Contact info completeness
        contact_fields = {'Email': 'Email',
                          'Phone': 'Phone', 'Website': 'Website'}
        self.logger.info("Contact Info Completeness:")
        for field_name, col_name in contact_fields.items():
            if col_name in df.columns:
                non_null_count = df[col_name].notna().sum()
                percentage = (non_null_count / total_suppliers *
                              100) if total_suppliers > 0 else 0
                self.logger.info(
                    f"  - {field_name}: {non_null_count}/{total_suppliers} ({percentage:.1f}%)")

        # Location info completeness
        location_fields = {'City': 'City', 'State': 'State'}
        self.logger.info("Location Info Completeness:")
        for field_name, col_name in location_fields.items():
            if col_name in df.columns:
                non_null_count = df[col_name].notna().sum()
                percentage = (non_null_count / total_suppliers *
                              100) if total_suppliers > 0 else 0
                self.logger.info(
                    f"  - {field_name}: {non_null_count}/{total_suppliers} ({percentage:.1f}%)")


def export_to_excel(suppliers: List[Supplier], filename: Optional[str] = None) -> str:
    """
    Convenience function to export suppliers to Excel format.

    Args:
        suppliers: List of Supplier objects to export
        filename: Optional custom filename

    Returns:
        str: Full path to the exported Excel file

    Example:
        suppliers = [supplier1, supplier2, supplier3]
        filepath = export_to_excel(suppliers, 'quarterly_report.xlsx')
        print(f"Excel file saved: {filepath}")
    """
    exporter = ExcelExporter(suppliers)
    return exporter.export(filename)
