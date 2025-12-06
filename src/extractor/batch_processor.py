"""
Batch processing module for invoice extraction.

Processes multiple PDFs from a folder and outputs structured JSON.
"""

import json
import logging
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from src.extractor.invoice_extractor import InvoiceExtractor
from src.schemas.result import InvoiceExtractionResult

logger = logging.getLogger(__name__)


class DecimalEncoder(json.JSONEncoder):
    """JSON encoder that handles Decimal types"""

    def default(self, obj: Any) -> Any:
        if isinstance(obj, Decimal):
            return float(obj)
        return super().default(obj)


@dataclass
class BatchResult:
    """Result of batch processing"""

    total_files: int
    successful: int
    failed: int
    results: list[dict[str, Any]]
    errors: dict[str, list[str]]


class BatchProcessor:
    """
    Processes multiple invoice PDFs from a folder.

    Usage:
        processor = BatchProcessor()
        results = processor.process_folder("path/to/pdfs")
        processor.save_results(results, "output.json")
    """

    def __init__(self, extractor: InvoiceExtractor | None = None) -> None:
        """
        Initialize the batch processor.

        Args:
            extractor: Optional custom InvoiceExtractor instance
        """
        self.extractor = extractor or InvoiceExtractor()

    def process_folder(
        self,
        folder_path: str | Path,
        recursive: bool = False,
    ) -> BatchResult:
        """
        Process all PDF files in a folder.

        Args:
            folder_path: Path to folder containing PDF files
            recursive: If True, also process PDFs in subfolders

        Returns:
            BatchResult with all extraction results
        """
        folder_path = Path(folder_path)

        if not folder_path.exists():
            raise FileNotFoundError(f"Folder not found: {folder_path}")

        if not folder_path.is_dir():
            raise ValueError(f"Path is not a directory: {folder_path}")

        # Find all PDF files
        if recursive:
            pdf_files = list(folder_path.rglob("*.pdf"))
        else:
            pdf_files = list(folder_path.glob("*.pdf"))

        pdf_files.sort()

        logger.info(f"Found {len(pdf_files)} PDF files in {folder_path}")

        results: list[dict[str, Any]] = []
        errors: dict[str, list[str]] = {}
        successful = 0
        failed = 0

        for pdf_file in pdf_files:
            logger.info(f"Processing: {pdf_file.name}")

            try:
                extraction_result = self.extractor.extract(pdf_file)
                result_dict = self._result_to_dict(extraction_result, pdf_file)
                results.append(result_dict)

                if extraction_result.is_valid:
                    successful += 1
                else:
                    failed += 1
                    errors[str(pdf_file)] = extraction_result.errors

            except Exception as e:
                logger.error(f"Failed to process {pdf_file}: {e}")
                failed += 1
                errors[str(pdf_file)] = [str(e)]
                results.append(
                    {
                        "source_file": str(pdf_file),
                        "_is_valid": False,
                        "_errors": [str(e)],
                    }
                )

        return BatchResult(
            total_files=len(pdf_files),
            successful=successful,
            failed=failed,
            results=results,
            errors=errors,
        )

    def _result_to_dict(self, result: InvoiceExtractionResult, pdf_file: Path) -> dict[str, Any]:
        """Convert extraction result to a clean dictionary for JSON output"""
        if result.invoice:
            # Use Pydantic's JSON serialization
            invoice_json = result.invoice.model_dump_json()
            invoice_dict = json.loads(invoice_json)

            # Format dates as strings (YYYY-MM-DD)
            invoice_date = None
            if invoice_dict.get("invoice_date"):
                if isinstance(invoice_dict["invoice_date"], str):
                    invoice_date = invoice_dict["invoice_date"]
                else:
                    # Convert date object to YYYY-MM-DD string
                    from datetime import date as date_type

                    if isinstance(invoice_dict["invoice_date"], date_type):
                        invoice_date = invoice_dict["invoice_date"].isoformat()
                    else:
                        invoice_date = str(invoice_dict["invoice_date"])

            due_date = None
            if invoice_dict.get("due_date"):
                if isinstance(invoice_dict["due_date"], str):
                    due_date = invoice_dict["due_date"]
                else:
                    # Convert date object to YYYY-MM-DD string
                    from datetime import date as date_type

                    if isinstance(invoice_dict["due_date"], date_type):
                        due_date = invoice_dict["due_date"].isoformat()
                    else:
                        due_date = str(invoice_dict["due_date"])

            # Format currency as string (e.g., "EUR")
            currency = None
            if invoice_dict.get("currency"):
                currency = (
                    invoice_dict["currency"].value
                    if hasattr(invoice_dict["currency"], "value")
                    else str(invoice_dict["currency"])
                )

            # Build clean output matching validation format
            output = {
                "invoice_number": invoice_dict.get("invoice_number"),
                "invoice_date": invoice_date,
                "due_date": due_date,
                "seller_name": invoice_dict.get("seller", {}).get("name"),
                "buyer_name": invoice_dict.get("buyer", {}).get("name"),
                "currency": currency,
                "net_total": (
                    float(invoice_dict.get("net_total", 0))
                    if invoice_dict.get("net_total") is not None
                    else None
                ),
                "tax_amount": (
                    float(invoice_dict.get("tax_amount", 0))
                    if invoice_dict.get("tax_amount") is not None
                    else None
                ),
                "gross_total": (
                    float(invoice_dict.get("gross_total", 0))
                    if invoice_dict.get("gross_total") is not None
                    else None
                ),
                "line_items": [
                    {
                        "position": (
                            int(item.get("position"))
                            if item.get("position") is not None
                            else (idx + 1)
                        ),
                        "description": item.get("description"),
                        "quantity": (
                            float(item.get("quantity", 0))
                            if item.get("quantity") is not None
                            else None
                        ),
                        "unit_price": (
                            float(item.get("unit_price", 0))
                            if item.get("unit_price") is not None
                            else None
                        ),
                        "line_total": (
                            float(item.get("line_total", 0))
                            if item.get("line_total") is not None
                            else None
                        ),
                    }
                    for idx, item in enumerate(invoice_dict.get("line_items", []))
                ],
                # Metadata (only for internal use, can be filtered out)
                "_source_file": str(pdf_file),
                "_is_valid": result.is_valid,
                "_confidence": result.extraction_metadata.get("confidence_score", 0),
                "_errors": result.errors if result.errors else None,
                "_warnings": result.warnings if result.warnings else None,
            }

            # Remove None values for cleaner output (but keep metadata)
            clean_output = {}
            for k, v in output.items():
                if k.startswith("_"):
                    # Always include metadata fields
                    clean_output[k] = v
                elif v is not None:
                    clean_output[k] = v
            return clean_output

        else:
            return {
                "_source_file": str(pdf_file),
                "_is_valid": False,
                "_errors": result.errors,
                "_warnings": result.warnings,
            }

    def save_results(
        self,
        batch_result: BatchResult,
        output_path: str | Path,
        include_metadata: bool = True,
    ) -> None:
        """
        Save batch results to a JSON file.

        Args:
            batch_result: The batch processing result
            output_path: Path for the output JSON file
            include_metadata: If True, include processing metadata in output
        """
        output_path = Path(output_path)

        output: dict[str, Any] = {
            "invoices": batch_result.results,
        }

        if include_metadata:
            output["_metadata"] = {
                "processed_at": datetime.now().isoformat(),
                "total_files": batch_result.total_files,
                "successful": batch_result.successful,
                "failed": batch_result.failed,
                "success_rate": (
                    f"{batch_result.successful / batch_result.total_files * 100:.1f}%"
                    if batch_result.total_files > 0
                    else "N/A"
                ),
            }

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(output, f, indent=2, ensure_ascii=False, cls=DecimalEncoder)

        logger.info(f"Results saved to {output_path}")

    def save_simple_results(
        self,
        batch_result: BatchResult,
        output_path: str | Path,
    ) -> None:
        """
        Save just the invoice array (without metadata) for cleaner output.

        This matches the format specified in the assignment.
        """
        output_path = Path(output_path)

        # Clean results - remove internal metadata fields
        clean_results = []
        for result in batch_result.results:
            clean = {k: v for k, v in result.items() if not k.startswith("_")}
            clean_results.append(clean)

        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(clean_results, f, indent=2, ensure_ascii=False, cls=DecimalEncoder)

        logger.info(f"Simple results saved to {output_path}")
