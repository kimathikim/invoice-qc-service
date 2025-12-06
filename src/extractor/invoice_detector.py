"""
Fast invoice detection module.

Quickly identifies if a PDF is likely an invoice before running full extraction.
This prevents wasting time on non-invoice documents.
"""

import logging
import re
from pathlib import Path

import pdfplumber

logger = logging.getLogger(__name__)

# Invoice-related keywords (multilingual)
INVOICE_KEYWORDS = [
    # English
    "invoice",
    "bill",
    "billing",
    "payment",
    "amount due",
    "total due",
    "net total",
    "gross total",
    "tax",
    "vat",
    "subtotal",
    # German
    "rechnung",
    "rechnungsnummer",
    "rechnungsdatum",
    "betrag",
    "gesamtbetrag",
    "nettobetrag",
    "mwst",
    "steuer",
    "zahlungsziel",
    # French
    "facture",
    "montant",
    "total",
    # Spanish
    "factura",
    "importe",
    "total",
]

# Invoice number patterns
INVOICE_NUMBER_PATTERNS = [
    r"invoice\s*#?\s*:?\s*([A-Z0-9\-]+)",
    r"rechnung\s*#?\s*:?\s*([A-Z0-9\-]+)",
    r"invoice\s*number\s*:?\s*([A-Z0-9\-]+)",
    r"rechnungsnummer\s*:?\s*([A-Z0-9\-]+)",
    r"inv\s*#?\s*:?\s*([A-Z0-9\-]+)",
    r"bill\s*#?\s*:?\s*([A-Z0-9\-]+)",
]

# Monetary amount patterns (EUR, USD, etc.)
MONETARY_PATTERNS = [
    r"€\s*[\d,]+\.?\d*",
    r"\$\s*[\d,]+\.?\d*",
    r"£\s*[\d,]+\.?\d*",
    r"[\d,]+\.?\d*\s*€",
    r"[\d,]+\.?\d*\s*EUR",
    r"[\d,]+\.?\d*\s*USD",
    r"total\s*:?\s*€?\s*[\d,]+\.?\d*",
    r"gesamt\s*:?\s*€?\s*[\d,]+\.?\d*",
]


class InvoiceDetector:
    """
    Fast invoice detection using keyword and pattern matching.

    Checks only the first page to quickly determine if a PDF is likely an invoice.
    """

    def __init__(self, min_confidence: float = 0.3) -> None:
        """
        Initialize the invoice detector.

        Args:
            min_confidence: Minimum confidence score (0.0-1.0) to consider it an invoice.
                          Lower values = more permissive (may accept non-invoices)
                          Higher values = more strict (may reject valid invoices)
        """
        self.min_confidence = min_confidence

    def is_likely_invoice(
        self, pdf_path: str | Path, max_pages: int = 1
    ) -> tuple[bool, float, str]:
        """
        Quickly check if a PDF is likely an invoice.

        Only extracts the first page(s) for speed.

        Args:
            pdf_path: Path to the PDF file
            max_pages: Maximum number of pages to check (default: 1 for speed)

        Returns:
            Tuple of (is_invoice, confidence_score, reason)
            - is_invoice: True if likely an invoice
            - confidence_score: 0.0-1.0 confidence that it's an invoice
            - reason: Explanation of the decision
        """
        pdf_path = Path(pdf_path)

        if not pdf_path.exists():
            return False, 0.0, "File not found"

        if not pdf_path.suffix.lower() == ".pdf":
            return False, 0.0, "Not a PDF file"

        try:
            with pdfplumber.open(pdf_path) as pdf:
                # Extract text from first page(s) only
                text_samples: list[str] = []
                for _page_num, page in enumerate(pdf.pages[:max_pages], start=1):
                    page_text = page.extract_text() or ""
                    text_samples.append(page_text.lower())

                combined_text = " ".join(text_samples)

                if not combined_text or len(combined_text.strip()) < 50:
                    return False, 0.0, "Document appears empty or unreadable"

                # Calculate confidence score
                confidence = self._calculate_confidence(combined_text)
                is_invoice = confidence >= self.min_confidence

                if is_invoice:
                    reason = f"Detected invoice indicators (confidence: {confidence:.2f})"
                else:
                    reason = f"Not detected as invoice (confidence: {confidence:.2f} < {self.min_confidence})"

                logger.debug(f"Invoice detection for {pdf_path.name}: {reason}")
                return is_invoice, confidence, reason

        except Exception as e:
            logger.warning(f"Error during invoice detection for {pdf_path}: {e}")
            # If detection fails, assume it might be an invoice (don't reject)
            return False, 0.5, f"Detection error: {e}"

    def _calculate_confidence(self, text: str) -> float:
        """
        Calculate confidence score that the text is from an invoice.

        Args:
            text: Lowercase text from the PDF

        Returns:
            Confidence score between 0.0 and 1.0
        """
        score = 0.0
        max_score = 0.0

        # Check for invoice keywords (weight: 0.4)
        keyword_matches = sum(1 for keyword in INVOICE_KEYWORDS if keyword in text)
        keyword_score = min(keyword_matches / 5.0, 1.0) * 0.4  # Max 0.4 points
        score += keyword_score
        max_score += 0.4

        # Check for invoice number patterns (weight: 0.3)
        invoice_number_found = any(
            re.search(pattern, text, re.IGNORECASE) for pattern in INVOICE_NUMBER_PATTERNS
        )
        invoice_number_score = 0.3 if invoice_number_found else 0.0
        score += invoice_number_score
        max_score += 0.3

        # Check for monetary amounts (weight: 0.2)
        monetary_matches = sum(
            1 for pattern in MONETARY_PATTERNS if re.search(pattern, text, re.IGNORECASE)
        )
        monetary_score = min(monetary_matches / 2.0, 1.0) * 0.2  # Max 0.2 points
        score += monetary_score
        max_score += 0.2

        # Check for date patterns (weight: 0.1)
        date_patterns = [
            r"\d{1,2}[./-]\d{1,2}[./-]\d{2,4}",  # DD/MM/YYYY or similar
            r"\d{4}[./-]\d{1,2}[./-]\d{1,2}",  # YYYY-MM-DD
        ]
        date_found = any(re.search(pattern, text) for pattern in date_patterns)
        date_score = 0.1 if date_found else 0.0
        score += date_score
        max_score += 0.1

        # Normalize to 0.0-1.0 range
        if max_score > 0:
            confidence = score / max_score
        else:
            confidence = 0.0

        return min(confidence, 1.0)
