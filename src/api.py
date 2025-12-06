"""
Invoice QC HTTP API

FastAPI-based REST API for invoice validation.

Endpoints:
    GET  /health                    - Health check
    POST /validate-json             - Validate invoice JSON
    POST /extract-and-validate-pdfs - Extract and validate PDFs (multipart upload)

Usage:
    uvicorn src.api:app --reload --port 8000
"""

import logging
import tempfile
from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from src.extractor.invoice_extractor import InvoiceExtractor
from src.validators.qc_validator import InvoiceQCValidator

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Invoice QC API",
    description="API for validating B2B invoice data against business rules",
    version="0.1.0",
)

# CORS middleware for browser access
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize validators
qc_validator = InvoiceQCValidator()
extractor = InvoiceExtractor()


# ============================================================================
# Request/Response Models
# ============================================================================


class HealthResponse(BaseModel):
    """Health check response"""

    status: str = "ok"
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())
    version: str = "0.1.0"


class InvoiceValidationRequest(BaseModel):
    """Request body for /validate-json endpoint"""

    invoices: list[dict[str, Any]] = Field(..., description="List of invoice JSON objects")


class ValidationResultItem(BaseModel):
    """Per-invoice validation result"""

    invoice_id: str
    is_valid: bool
    errors: list[str]
    warnings: list[str] = []


class ValidationSummaryResponse(BaseModel):
    """Validation summary statistics"""

    total_invoices: int
    valid_invoices: int
    invalid_invoices: int
    error_counts: dict[str, int]
    warning_counts: dict[str, int] | None = None
    validity_rate: str


class ValidationResponse(BaseModel):
    """Response body for /validate-json endpoint"""

    summary: ValidationSummaryResponse
    results: list[ValidationResultItem]


class ExtractAndValidateResponse(BaseModel):
    """Response for /extract-and-validate-pdfs endpoint"""

    extraction: dict[str, Any]
    validation: ValidationResponse
    extracted_invoices: list[dict[str, Any]]


# ============================================================================
# Endpoints
# ============================================================================


@app.get("/health", response_model=HealthResponse, tags=["Health"])
async def health_check() -> HealthResponse:
    """
    Health check endpoint.

    Returns the service status and version information.
    """
    logger.debug("Health check requested")
    return HealthResponse()


@app.post("/validate-json", response_model=ValidationResponse, tags=["Validation"])
async def validate_json(request: InvoiceValidationRequest) -> ValidationResponse:
    """
    Validate a list of invoice JSON objects.

    Accepts a list of invoice objects and validates them against
    the configured business rules (see README Section 2.2).

    **Request Body:**
    ```json
    {
      "invoices": [
        {
          "invoice_number": "INV-001",
          "invoice_date": "2024-01-15",
          "seller": {"name": "Seller GmbH", "address": {"country": "Germany"}},
          "buyer": {"name": "Buyer AG", "address": {"country": "Germany"}},
          "currency": "EUR",
          "net_total": 100.00,
          "tax_rate": 19.0,
          "tax_amount": 19.00,
          "gross_total": 119.00
        }
      ]
    }
    ```

    **Response:**
    - Per-invoice validation results with errors/warnings
    - Aggregated summary statistics
    """
    logger.info(f"Received request to validate {len(request.invoices)} invoice(s)")

    if not request.invoices:
        logger.warning("No invoices provided in request")
        raise HTTPException(status_code=400, detail="No invoices provided")

    # Run validation
    logger.info("Starting validation of invoice JSON objects")
    qc_result = qc_validator.validate_from_dicts(request.invoices)
    logger.info(
        f"Validation complete: {qc_result.summary.valid_invoices} valid, {qc_result.summary.invalid_invoices} invalid"
    )

    # Build response
    summary_dict = qc_result.summary.to_dict()
    logger.info(f"Validation summary: {summary_dict}")

    results = [
        ValidationResultItem(
            invoice_id=r.invoice_id,
            is_valid=r.is_valid,
            errors=r.errors,
            warnings=r.warnings,
        )
        for r in qc_result.results
    ]

    logger.info(f"Returning {len(results)} validation result(s)")
    for i, result in enumerate(results):
        logger.info(
            f"  Result {i+1}: invoice_id={result.invoice_id}, is_valid={result.is_valid}, errors={len(result.errors)}"
        )

    summary = ValidationSummaryResponse(
        total_invoices=summary_dict["total_invoices"],
        valid_invoices=summary_dict["valid_invoices"],
        invalid_invoices=summary_dict["invalid_invoices"],
        error_counts=summary_dict["error_counts"],
        warning_counts=summary_dict.get("warning_counts"),
        validity_rate=summary_dict["validity_rate"],
    )

    return ValidationResponse(summary=summary, results=results)


@app.post(
    "/extract-and-validate-pdfs",
    response_model=ExtractAndValidateResponse,
    tags=["Extraction & Validation"],
)
async def extract_and_validate_pdfs(
    files: list[UploadFile] = File(..., description="PDF files to extract and validate"),
) -> ExtractAndValidateResponse:
    """
    Extract invoice data from PDFs and validate them.

    Accepts multiple PDF files via multipart upload, extracts structured
    data from each, and validates against business rules.

    **Request:**
    - Content-Type: multipart/form-data
    - files: One or more PDF files

    **Response:**
    - Extraction summary (success/failure counts)
    - Validation results per invoice
    - Extracted invoice data
    """
    logger.info(f"Received request to extract and validate {len(files)} file(s)")

    if not files:
        logger.warning("No files provided in request")
        raise HTTPException(status_code=400, detail="No files provided")

    extracted_invoices: list[dict[str, Any]] = []
    invoices_for_validation = []
    extraction_errors: dict[str, list[str]] = {}
    successful = 0
    failed = 0

    # Process each uploaded file
    for upload_file in files:
        logger.info(f"Processing file: {upload_file.filename}")
        if not upload_file.filename:
            logger.warning("Skipping file with no filename")
            continue

        if not upload_file.filename.lower().endswith(".pdf"):
            logger.warning(f"File {upload_file.filename} is not a PDF")
            extraction_errors[upload_file.filename] = ["Not a PDF file"]
            failed += 1
            continue

        try:
            # Save to temp file for processing
            with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tmp:
                content = await upload_file.read()
                tmp.write(content)
                tmp_path = Path(tmp.name)

            logger.info(f"Saved {upload_file.filename} to temp file: {tmp_path}")

            # Extract invoice data
            logger.info(f"Starting extraction for {upload_file.filename}")
            result = extractor.extract(tmp_path)
            logger.info(
                f"Extraction result for {upload_file.filename}: is_valid={result.is_valid}, has_invoice={result.invoice is not None}, errors={len(result.errors) if result.errors else 0}"
            )

            # Only consider extraction successful if invoice exists AND extraction is valid (no errors)
            if result.invoice and result.is_valid:
                logger.info(
                    f"Successfully extracted invoice from {upload_file.filename}: invoice_number={result.invoice.invoice_number}"
                )
                # Build extracted invoice dict
                invoice_dict = {
                    "invoice_number": result.invoice.invoice_number,
                    "invoice_date": (
                        result.invoice.invoice_date.isoformat()
                        if result.invoice.invoice_date
                        else None
                    ),
                    "seller_name": result.invoice.seller.name if result.invoice.seller else None,
                    "buyer_name": result.invoice.buyer.name if result.invoice.buyer else None,
                    "currency": result.invoice.currency.value if result.invoice.currency else None,
                    "net_total": float(result.invoice.net_total),
                    "tax_rate": float(result.invoice.tax_rate),
                    "tax_amount": float(result.invoice.tax_amount),
                    "gross_total": float(result.invoice.gross_total),
                    "source_file": upload_file.filename,
                }
                extracted_invoices.append(invoice_dict)
                invoices_for_validation.append(result.invoice)
                successful += 1
                logger.info(
                    f"Added {upload_file.filename} to validation queue (successful extraction)"
                )
            else:
                # Extraction failed - either no invoice or extraction had errors
                if result.invoice:
                    error_msg = result.errors or ["Extraction completed but has validation errors"]
                    logger.warning(
                        f"Extraction has errors for {upload_file.filename} (invoice created but invalid): {error_msg}"
                    )
                else:
                    error_msg = result.errors or ["Extraction failed - no invoice created"]
                    logger.warning(f"Extraction failed for {upload_file.filename}: {error_msg}")
                extraction_errors[upload_file.filename] = error_msg
                failed += 1

            # Cleanup temp file
            tmp_path.unlink(missing_ok=True)
            logger.debug(f"Cleaned up temp file: {tmp_path}")

        except Exception as e:
            logger.error(f"Exception processing {upload_file.filename}: {str(e)}", exc_info=True)
            extraction_errors[upload_file.filename] = [str(e)]
            failed += 1

    # Validate extracted invoices
    if invoices_for_validation:
        qc_result = qc_validator.validate_batch(invoices_for_validation)
    else:
        # No invoices to validate - return empty result
        qc_result = qc_validator.validate_batch([])

    # Add validation results for failed extractions
    # These should be marked as invalid since extraction failed
    if extraction_errors:
        logger.info(f"Adding {len(extraction_errors)} failed extraction(s) to validation results")
        for filename, errors in extraction_errors.items():
            # Ensure errors is a list
            error_list = errors if isinstance(errors, list) else [str(errors)]
            logger.info(f"Marking {filename} as invalid due to extraction failure: {error_list}")
            # Create a validation result for failed extraction
            from src.validators.qc_validator import InvoiceQCResult

            failed_result = InvoiceQCResult(
                invoice_id=filename,
                is_valid=False,
                errors=[f"extraction_failed: {err}" for err in error_list],
                warnings=[],
            )
            qc_result.results.append(failed_result)
            # Update summary counts
            qc_result.summary.total_invoices += 1
            qc_result.summary.invalid_invoices += 1
            # Update error counts
            for err in error_list:
                error_key = f"extraction_failed: {err}"
                qc_result.summary.error_counts[error_key] = (
                    qc_result.summary.error_counts.get(error_key, 0) + 1
                )

    # Build validation response
    summary_dict = qc_result.summary.to_dict()

    validation_results = [
        ValidationResultItem(
            invoice_id=r.invoice_id,
            is_valid=r.is_valid,
            errors=r.errors,
            warnings=r.warnings,
        )
        for r in qc_result.results
    ]

    validation_summary = ValidationSummaryResponse(
        total_invoices=summary_dict["total_invoices"],
        valid_invoices=summary_dict["valid_invoices"],
        invalid_invoices=summary_dict["invalid_invoices"],
        error_counts=summary_dict["error_counts"],
        warning_counts=summary_dict.get("warning_counts"),
        validity_rate=summary_dict["validity_rate"],
    )

    validation_response = ValidationResponse(summary=validation_summary, results=validation_results)

    # Format extraction errors for response (ensure all are lists)
    formatted_extraction_errors = {}
    if extraction_errors:
        for filename, errors in extraction_errors.items():
            formatted_extraction_errors[filename] = (
                errors if isinstance(errors, list) else [str(errors)]
            )
        logger.info(f"Extraction errors in response: {formatted_extraction_errors}")

    response = ExtractAndValidateResponse(
        extraction={
            "total_files": len(files),
            "successful": successful,
            "failed": failed,
            "errors": formatted_extraction_errors if formatted_extraction_errors else None,
        },
        validation=validation_response,
        extracted_invoices=extracted_invoices,
    )

    logger.info(
        f"Returning response: {successful} successful extractions, {failed} failed, {len(validation_results)} validation results"
    )
    logger.info(f"Extraction errors included: {bool(formatted_extraction_errors)}")
    return response


# ============================================================================
# Additional utility endpoints
# ============================================================================


@app.get("/rules", tags=["Info"])
async def list_rules() -> dict[str, Any]:
    """
    List all validation rules.

    Returns the configured validation rules with their IDs,
    categories, and severity levels.
    """
    return {"rules": qc_validator.validator.get_rules_summary()}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
