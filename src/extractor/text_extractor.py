"""
PDF text extraction module.

Uses pdfplumber for reliable text extraction from PDF documents.
"""

import logging
from dataclasses import dataclass, field
from pathlib import Path

import pdfplumber

logger = logging.getLogger(__name__)


@dataclass
class ExtractedPage:
    """Represents extracted content from a single PDF page"""

    page_number: int
    text: str
    tables: list[list[list[str | None]]] = field(default_factory=list)
    width: float = 0.0
    height: float = 0.0


@dataclass
class ExtractedDocument:
    """Represents all extracted content from a PDF document"""

    file_path: str
    pages: list[ExtractedPage]
    full_text: str
    page_count: int
    metadata: dict[str, str | None] = field(default_factory=dict)

    @property
    def all_tables(self) -> list[list[list[str | None]]]:
        """Get all tables from all pages"""
        tables = []
        for page in self.pages:
            tables.extend(page.tables)
        return tables


class PDFTextExtractor:
    """
    Extracts text and tables from PDF documents using pdfplumber.

    This extractor handles:
    - Plain text extraction with layout preservation
    - Table detection and extraction
    - PDF metadata extraction
    """

    def __init__(self, preserve_layout: bool = True) -> None:
        """
        Initialize the PDF text extractor.

        Args:
            preserve_layout: If True, attempt to preserve text layout/positioning
        """
        self.preserve_layout = preserve_layout

    def extract(self, pdf_path: str | Path) -> ExtractedDocument:
        """
        Extract text and tables from a PDF file.

        Args:
            pdf_path: Path to the PDF file

        Returns:
            ExtractedDocument containing all extracted content

        Raises:
            FileNotFoundError: If the PDF file doesn't exist
            ValueError: If the file is not a valid PDF
        """
        pdf_path = Path(pdf_path)

        if not pdf_path.exists():
            raise FileNotFoundError(f"PDF file not found: {pdf_path}")

        if not pdf_path.suffix.lower() == ".pdf":
            raise ValueError(f"File is not a PDF: {pdf_path}")

        pages: list[ExtractedPage] = []
        full_text_parts: list[str] = []
        metadata: dict[str, str | None] = {}

        try:
            with pdfplumber.open(pdf_path) as pdf:
                # Extract metadata
                if pdf.metadata:
                    metadata = {
                        "title": pdf.metadata.get("Title"),
                        "author": pdf.metadata.get("Author"),
                        "creator": pdf.metadata.get("Creator"),
                        "producer": pdf.metadata.get("Producer"),
                        "creation_date": pdf.metadata.get("CreationDate"),
                    }

                # Process each page
                for page_num, page in enumerate(pdf.pages, start=1):
                    extracted_page = self._extract_page(page, page_num)
                    pages.append(extracted_page)
                    full_text_parts.append(extracted_page.text)

        except Exception as e:
            logger.error(f"Error extracting PDF {pdf_path}: {e}")
            raise ValueError(f"Failed to extract PDF: {e}") from e

        return ExtractedDocument(
            file_path=str(pdf_path),
            pages=pages,
            full_text="\n\n".join(full_text_parts),
            page_count=len(pages),
            metadata=metadata,
        )

    def _extract_page(self, page: pdfplumber.page.Page, page_num: int) -> ExtractedPage:
        """
        Extract content from a single PDF page.

        Args:
            page: pdfplumber page object
            page_num: Page number (1-indexed)

        Returns:
            ExtractedPage with text and tables
        """
        # Extract text
        if self.preserve_layout:
            text = page.extract_text(layout=True) or ""
        else:
            text = page.extract_text() or ""

        # Extract tables
        tables: list[list[list[str | None]]] = []
        try:
            raw_tables = page.extract_tables()
            if raw_tables:
                tables = raw_tables
        except Exception as e:
            logger.warning(f"Failed to extract tables from page {page_num}: {e}")

        return ExtractedPage(
            page_number=page_num,
            text=text,
            tables=tables,
            width=float(page.width),
            height=float(page.height),
        )

    def extract_text_only(self, pdf_path: str | Path) -> str:
        """
        Quick extraction of just the text content.

        Args:
            pdf_path: Path to the PDF file

        Returns:
            Full text content of the PDF
        """
        doc = self.extract(pdf_path)
        return doc.full_text
