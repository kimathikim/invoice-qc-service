"""
Main invoice extraction module.

Orchestrates text extraction, field extraction, and line item parsing
to produce structured invoice data.
"""

import json
import logging
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

from src.extractor.field_extractor import (
    extract_buyer_name,
    extract_currency,
    extract_due_date,
    extract_gross_total,
    extract_iban,
    extract_invoice_date,
    extract_invoice_number,
    extract_net_total,
    extract_seller_name,
    extract_tax_amount,
    extract_tax_rate,
    extract_vat_id,
)
from src.extractor.line_item_extractor import LineItemExtractor, RawLineItem
from src.extractor.text_extractor import ExtractedDocument, PDFTextExtractor
from src.schemas.address import Address
from src.schemas.currency import Currency
from src.schemas.invoice import Invoice
from src.schemas.line_item import LineItem
from src.schemas.party import Party
from src.schemas.result import InvoiceExtractionResult

logger = logging.getLogger(__name__)


@dataclass
class ExtractionMetadata:
    """Metadata about the extraction process"""

    source_file: str
    page_count: int
    text_length: int
    tables_found: int
    fields_extracted: list[str] = dataclass_field(default_factory=list)
    fields_missing: list[str] = dataclass_field(default_factory=list)
    confidence_score: float = 0.0
    warnings: list[str] = dataclass_field(default_factory=list)


class InvoiceExtractor:
    """
    Main invoice extraction class.

    Coordinates the extraction pipeline:
    1. PDF text extraction
    2. Field extraction (invoice number, dates, amounts, etc.)
    3. Line item extraction (from tables or text)
    4. Schema construction and validation
    """

    REQUIRED_FIELDS = [
        "invoice_number",
        "invoice_date",
        "seller_name",
        "buyer_name",
        "net_total",
        "gross_total",
    ]

    def __init__(self, enable_fast_detection: bool = True) -> None:
        """
        Initialize the invoice extractor

        Args:
            enable_fast_detection: If True, quickly check if PDF is an invoice before full extraction
        """
        self.text_extractor = PDFTextExtractor(preserve_layout=True)
        self.enable_fast_detection = enable_fast_detection
        if enable_fast_detection:
            from src.extractor.invoice_detector import InvoiceDetector

            self.invoice_detector = InvoiceDetector(min_confidence=0.3)
        else:
            self.invoice_detector = None
        self.line_item_extractor = LineItemExtractor()

    def extract(self, pdf_path: str | Path) -> InvoiceExtractionResult:
        """
        Extract invoice data from a PDF file.

        Args:
            pdf_path: Path to the PDF file

        Returns:
            InvoiceExtractionResult with extracted data and validation status
        """
        pdf_path = Path(pdf_path)
        errors: list[str] = []
        warnings: list[str] = []

        try:
            # Step 0: Fast invoice detection (skip if not an invoice)
            if self.enable_fast_detection and self.invoice_detector:
                logger.info(f"Quick invoice detection for {pdf_path.name}")
                is_invoice, confidence, reason = self.invoice_detector.is_likely_invoice(
                    pdf_path, max_pages=1
                )
                if not is_invoice:
                    logger.warning(f"PDF does not appear to be an invoice: {reason}")
                    return InvoiceExtractionResult(
                        invoice=None,
                        is_valid=False,
                        errors=[f"Not an invoice: {reason}"],
                        warnings=[],
                        extraction_metadata={
                            "source_file": str(pdf_path),
                            "invoice_detection_confidence": confidence,
                        },
                    )
                logger.info(
                    f"Invoice detection passed (confidence: {confidence:.2f}), proceeding with extraction"
                )

            # Step 1: Extract text from PDF
            document = self.text_extractor.extract(pdf_path)
            logger.info(f"Extracted {document.page_count} pages from {pdf_path.name}")

            # Step 2: Extract all fields
            extracted_data, metadata = self._extract_fields(document)

            # Step 3: Extract line items
            line_items = self._extract_line_items(document)
            extracted_data["line_items"] = line_items

            # Step 4: Calculate confidence score
            metadata.confidence_score = self._calculate_confidence(metadata)

            # Step 5: Build the Invoice object
            invoice = self._build_invoice(extracted_data, metadata, errors, warnings)

            return InvoiceExtractionResult(
                invoice=invoice,
                is_valid=len(errors) == 0 and invoice is not None,
                errors=errors,
                warnings=warnings + metadata.warnings,
                extraction_metadata={
                    "source_file": str(pdf_path),
                    "page_count": metadata.page_count,
                    "confidence_score": metadata.confidence_score,
                    "fields_extracted": metadata.fields_extracted,
                    "fields_missing": metadata.fields_missing,
                },
            )

        except FileNotFoundError:
            logger.error(f"File not found: {pdf_path}")
            return InvoiceExtractionResult(
                invoice=None,
                is_valid=False,
                errors=[f"File not found: {pdf_path}"],
                warnings=[],
                extraction_metadata={"source_file": str(pdf_path)},
            )

        except Exception as e:
            logger.error(f"Extraction failed for {pdf_path}: {e}")
            return InvoiceExtractionResult(
                invoice=None,
                is_valid=False,
                errors=[f"Extraction failed: {str(e)}"],
                warnings=[],
                extraction_metadata={"source_file": str(pdf_path)},
            )

    def _extract_fields(
        self, document: ExtractedDocument
    ) -> tuple[dict[str, Any], ExtractionMetadata]:
        """
        Extract all invoice fields from the document.

        Returns:
            Tuple of (extracted_data dict, extraction metadata)
        """
        text = document.full_text
        extracted: dict[str, Any] = {}
        fields_extracted: list[str] = []
        fields_missing: list[str] = []
        warnings: list[str] = []

        # Invoice Number
        invoice_number = extract_invoice_number(text)
        if invoice_number:
            extracted["invoice_number"] = invoice_number
            fields_extracted.append("invoice_number")
        else:
            fields_missing.append("invoice_number")

        # Invoice Date
        invoice_date = extract_invoice_date(text)
        if invoice_date:
            extracted["invoice_date"] = invoice_date
            fields_extracted.append("invoice_date")
        else:
            fields_missing.append("invoice_date")

        # Due Date
        due_date = extract_due_date(text)
        if due_date:
            extracted["due_date"] = due_date
            fields_extracted.append("due_date")
        else:
            fields_missing.append("due_date")

        # Seller Name
        seller_name = extract_seller_name(text)
        if seller_name:
            extracted["seller_name"] = seller_name
            fields_extracted.append("seller_name")
        else:
            fields_missing.append("seller_name")

        # Buyer Name
        buyer_name = extract_buyer_name(text)
        if buyer_name:
            extracted["buyer_name"] = buyer_name
            fields_extracted.append("buyer_name")
        else:
            fields_missing.append("buyer_name")

        # Currency
        currency = extract_currency(text)
        extracted["currency"] = currency
        fields_extracted.append("currency")

        # Net Total
        net_total = extract_net_total(text)
        if net_total is not None:
            extracted["net_total"] = net_total
            fields_extracted.append("net_total")
        else:
            fields_missing.append("net_total")

        # Tax Amount
        tax_amount = extract_tax_amount(text)
        if tax_amount is not None:
            extracted["tax_amount"] = tax_amount
            fields_extracted.append("tax_amount")
        else:
            fields_missing.append("tax_amount")

        # Gross Total
        gross_total = extract_gross_total(text)
        if gross_total is not None:
            extracted["gross_total"] = gross_total
            fields_extracted.append("gross_total")
        else:
            fields_missing.append("gross_total")

        # Tax Rate
        tax_rate = extract_tax_rate(text)
        if tax_rate is not None:
            extracted["tax_rate"] = tax_rate
            fields_extracted.append("tax_rate")
        else:
            # Default to German standard rate
            extracted["tax_rate"] = Decimal("19.00")
            warnings.append("Tax rate not found, defaulting to 19%")

        # VAT ID
        vat_id = extract_vat_id(text)
        if vat_id:
            extracted["vat_id"] = vat_id
            fields_extracted.append("vat_id")

        # IBAN
        iban = extract_iban(text)
        if iban:
            extracted["iban"] = iban
            fields_extracted.append("iban")

        # Store source file
        extracted["source_file"] = document.file_path

        metadata = ExtractionMetadata(
            source_file=document.file_path,
            page_count=document.page_count,
            text_length=len(text),
            tables_found=len(document.all_tables),
            fields_extracted=fields_extracted,
            fields_missing=fields_missing,
            warnings=warnings,
        )

        return extracted, metadata

    def _extract_line_items(self, document: ExtractedDocument) -> list[dict[str, Any]]:
        """
        Extract line items from the document.

        Tries table extraction first, then falls back to text extraction.
        """
        raw_items: list[RawLineItem] = []

        # Try table extraction first
        if document.all_tables:
            raw_items = self.line_item_extractor.extract_from_tables(document.all_tables)
            logger.info(f"Extracted {len(raw_items)} line items from tables")

        # Fall back to text extraction if no items found
        if not raw_items:
            raw_items = self.line_item_extractor.extract_from_text(document.full_text)
            logger.info(f"Extracted {len(raw_items)} line items from text")

        # Convert to dict format (without unit field as per requirement)
        return [
            {
                "position": item.position,
                "description": item.description,
                "quantity": item.quantity,
                "unit_price": item.unit_price,
                "line_total": item.line_total,
                "article_number": item.article_number,
                "material_number": getattr(item, "material_number", None),
                "cost_center": getattr(item, "cost_center", None),
            }
            for item in raw_items
        ]

    def _calculate_confidence(self, metadata: ExtractionMetadata) -> float:
        """
        Calculate a confidence score for the extraction.

        Based on how many required fields were extracted.
        """
        required_found = sum(1 for f in self.REQUIRED_FIELDS if f in metadata.fields_extracted)
        base_score = required_found / len(self.REQUIRED_FIELDS)

        # Bonus for additional fields
        optional_fields = len(metadata.fields_extracted) - required_found
        bonus = min(optional_fields * 0.05, 0.2)

        return min(base_score + bonus, 1.0)

    def _build_invoice(
        self,
        data: dict[str, Any],
        metadata: ExtractionMetadata,
        errors: list[str],
        warnings: list[str],
    ) -> Invoice | None:
        """
        Build an Invoice object from extracted data.

        Returns None if required fields are missing.
        """
        # Check required fields
        missing_required = []
        for field_name in self.REQUIRED_FIELDS:
            if field_name not in data or data[field_name] is None:
                missing_required.append(field_name)

        if missing_required:
            errors.append(f"Missing required fields: {', '.join(missing_required)}")
            # Still try to build a partial invoice for debugging

        try:
            # Build seller party
            seller = Party(
                name=data.get("seller_name", "Unknown Seller"),
                address=Address(country="Unknown"),
                vat_id=data.get("vat_id"),
            )

            # Build buyer party
            buyer = Party(
                name=data.get("buyer_name", "Unknown Buyer"),
                address=Address(country="Unknown"),
            )

            # Build line items
            line_items: list[LineItem] = []
            for idx, item_data in enumerate(data.get("line_items", []), start=1):
                try:
                    # Handle quantity: check for None explicitly, not falsy values
                    quantity = item_data.get("quantity")
                    if quantity is None:
                        quantity = Decimal("1")
                        warnings.append(f"Line item {idx}: quantity missing, defaulting to 1")
                    elif quantity == Decimal("0"):
                        warnings.append(f"Line item {idx}: quantity is 0, validation will fail")

                    # Handle unit_price and line_total: check for None explicitly
                    unit_price = item_data.get("unit_price")
                    if unit_price is None:
                        unit_price = Decimal("0")

                    line_total = item_data.get("line_total")
                    if line_total is None:
                        line_total = Decimal("0")

                    line_item = LineItem(
                        position=item_data.get("position") or idx,
                        description=item_data.get("description", ""),
                        quantity=quantity,
                        unit_price=unit_price,
                        line_total=line_total,
                        supplier_article_number=item_data.get("article_number"),
                        internal_material_number=item_data.get("material_number"),
                        cost_center=item_data.get("cost_center"),
                    )
                    line_items.append(line_item)
                except Exception as e:
                    warnings.append(f"Failed to parse line item {idx}: {e}")

            # Map currency string to enum
            currency_str = data.get("currency", "EUR")
            try:
                currency = Currency(currency_str)
            except ValueError:
                currency = Currency.EUR
                warnings.append(f"Unknown currency '{currency_str}', defaulting to EUR")

            # Build the invoice
            invoice = Invoice(
                invoice_number=data.get("invoice_number", "UNKNOWN"),
                invoice_date=data.get("invoice_date") or date.today(),
                due_date=data.get("due_date"),
                seller=seller,
                buyer=buyer,
                currency=currency,
                net_total=data.get("net_total") or Decimal("0"),
                tax_rate=data.get("tax_rate") or Decimal("19"),
                tax_amount=data.get("tax_amount") or Decimal("0"),
                gross_total=data.get("gross_total") or Decimal("0"),
                line_items=line_items,
                source_file=data.get("source_file"),
                extraction_confidence=metadata.confidence_score,
            )

            return invoice

        except Exception as e:
            errors.append(f"Failed to build invoice: {str(e)}")
            logger.exception("Failed to build invoice")
            return None

    def extract_to_dict(self, pdf_path: str | Path) -> dict[str, Any]:
        """
        Extract invoice and return as a dictionary.

        Useful for JSON serialization.
        """
        result = self.extract(pdf_path)

        if result.invoice:
            # Convert to dict with JSON-serializable types
            invoice_dict = json.loads(result.invoice.model_dump_json())
            invoice_dict["_extraction_metadata"] = result.extraction_metadata
            invoice_dict["_is_valid"] = result.is_valid
            invoice_dict["_errors"] = result.errors
            invoice_dict["_warnings"] = result.warnings
            return invoice_dict
        else:
            return {
                "_is_valid": False,
                "_errors": result.errors,
                "_warnings": result.warnings,
                "_extraction_metadata": result.extraction_metadata,
            }
