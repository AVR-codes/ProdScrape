"""
Data Export Utilities

This module provides exporters for saving scraped supplier data to various formats.

Classes:
    CSVExporter: Export supplier data to CSV format
    ExcelExporter: Export supplier data to Excel format with formatting

Usage:
    from src.exporters import CSVExporter, ExcelExporter
    from src.models import Supplier
    
    # Prepare data
    suppliers = [supplier1, supplier2, ...]
    
    # Export to CSV
    csv_exporter = CSVExporter(suppliers)
    csv_path = csv_exporter.export('results.csv')
    
    # Export to Excel
    excel_exporter = ExcelExporter(suppliers)
    excel_path = excel_exporter.export('results.xlsx')
    
Both exporters:
- Create output directory if needed
- Handle empty data gracefully
- Remove duplicates
- Sort by company name
- Log all operations
- Return full file path

Excel exporter additionally provides:
- Multiple sheets (data + summary)
- Formatted headers
- Auto-fit columns
- Filters and frozen panes
- Summary statistics
"""

from .csv_exporter import CSVExporter
from .excel_exporter import ExcelExporter

__all__ = ['CSVExporter', 'ExcelExporter']
