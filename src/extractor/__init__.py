"""
Invoice Extraction Module

This module provides functionality to extract structured data from invoice PDFs.

Main components:
- InvoiceExtractor: Main class for extracting invoice data from PDFs
- BatchProcessor: Process multiple PDFs from a folder
- PDFTextExtractor: Low-level PDF text extraction

Usage:
    from src.extractor import InvoiceExtractor, BatchProcessor

    # Single file extraction
    extractor = InvoiceExtractor()
    result = extractor.extract("invoice.pdf")

    # Batch processing
    processor = BatchProcessor()
    results = processor.process_folder("./invoices/")
    processor.save_results(results, "output.json")
"""

from src.extractor.batch_processor import BatchProcessor, BatchResult
from src.extractor.invoice_extractor import InvoiceExtractor
from src.extractor.text_extractor import ExtractedDocument, PDFTextExtractor

__all__ = [
    "InvoiceExtractor",
    "BatchProcessor",
    "BatchResult",
    "PDFTextExtractor",
    "ExtractedDocument",
]
