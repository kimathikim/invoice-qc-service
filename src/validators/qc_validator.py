"""
Part C: Validation Core (JSON → QC Results)

This module provides the validation core that:
1. Consumes a list of invoice objects (from the extractor)
2. Applies validation rules from Part A
3. Returns per-invoice validation results and an aggregated summary

Rule ID to Error Message Mapping (tied to README documentation):
- COMP-* rules → "missing_field: <field_name>"
- FMT-* rules → "format_invalid: <description>"
- BIZ-* rules → "business_rule_failed: <rule_name>"
- ANOM-* rules → "anomaly_detected: <description>"
- DUP-* rules → "duplicate_detected: <description>"
"""

from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from pydantic import ValidationError

from src.schemas.address import Address
from src.schemas.invoice import Invoice
from src.validators.base import ValidationCategory, ValidationResult, ValidationSeverity
from src.validators.validator import InvoiceValidator


@dataclass
class InvoiceQCResult:
    """
    Per-invoice validation result structure.

    Corresponds to README Section 2.2 Validation Rules Design.

    Attributes:
        invoice_id: Identifier for the invoice (invoice_number or source_file)
        is_valid: True if no ERROR-level validation failures
        errors: List of error messages in format "category: description"
        warnings: List of warning messages (non-blocking issues)
        rule_results: Detailed validation results for each rule
    """

    invoice_id: str
    is_valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    rule_results: list[dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        result = {
            "invoice_id": self.invoice_id,
            "is_valid": self.is_valid,
            "errors": self.errors,
        }
        if self.warnings:
            result["warnings"] = self.warnings
        return result

    def to_detailed_dict(self) -> dict[str, Any]:
        """Convert to dictionary with full rule details"""
        return {
            "invoice_id": self.invoice_id,
            "is_valid": self.is_valid,
            "errors": self.errors,
            "warnings": self.warnings,
            "rule_results": self.rule_results,
        }


@dataclass
class ValidationSummary:
    """
    Aggregated validation summary across all invoices.

    Provides high-level statistics for batch validation results.

    Attributes:
        total_invoices: Total number of invoices validated
        valid_invoices: Number of invoices passing all ERROR-level rules
        invalid_invoices: Number of invoices with at least one ERROR
        error_counts: Count of each unique error message
        warning_counts: Count of each unique warning message
        validation_timestamp: When the validation was performed
    """

    total_invoices: int
    valid_invoices: int
    invalid_invoices: int
    error_counts: dict[str, int] = field(default_factory=dict)
    warning_counts: dict[str, int] = field(default_factory=dict)
    validation_timestamp: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary for JSON serialization"""
        return {
            "total_invoices": self.total_invoices,
            "valid_invoices": self.valid_invoices,
            "invalid_invoices": self.invalid_invoices,
            "error_counts": self.error_counts,
            "warning_counts": self.warning_counts if self.warning_counts else None,
            "validation_timestamp": self.validation_timestamp,
            "validity_rate": (
                f"{self.valid_invoices / self.total_invoices * 100:.1f}%"
                if self.total_invoices > 0
                else "N/A"
            ),
        }


@dataclass
class BatchQCResult:
    """
    Complete result of batch validation.

    Contains both per-invoice results and aggregated summary.
    """

    results: list[InvoiceQCResult]
    summary: ValidationSummary

    def to_dict(self, include_details: bool = False) -> dict[str, Any]:
        """
        Convert to dictionary for JSON serialization.

        Args:
            include_details: If True, include detailed rule results per invoice
        """
        if include_details:
            invoice_results = [r.to_detailed_dict() for r in self.results]
        else:
            invoice_results = [r.to_dict() for r in self.results]

        return {
            "results": invoice_results,
            "summary": self.summary.to_dict(),
        }


class InvoiceQCValidator:
    """
    Validation Core for Invoice QC.

    This class orchestrates batch validation of invoices using the rules
    defined in Part A (see README Section 2.2).

    Rule Categories (from README):
    - Completeness (COMP-*): Ensure required fields are present
    - Format (FMT-*): Validate data formats and types
    - Business (BIZ-*): Enforce business logic and calculations
    - Anomaly (ANOM-*): Detect suspicious patterns
    - Duplicate (DUP-*): Prevent duplicate invoices

    Usage:
        qc_validator = InvoiceQCValidator()
        batch_result = qc_validator.validate_batch(invoices)

        # Access per-invoice results
        for result in batch_result.results:
            print(f"{result.invoice_id}: {'Valid' if result.is_valid else 'Invalid'}")

        # Access summary
        print(f"Valid: {batch_result.summary.valid_invoices}/{batch_result.summary.total_invoices}")
    """

    # Mapping from ValidationCategory to error message prefix
    # Tied to README Section 2.2 rule categories
    CATEGORY_ERROR_PREFIX = {
        ValidationCategory.COMPLETENESS: "missing_field",
        ValidationCategory.FORMAT: "format_invalid",
        ValidationCategory.BUSINESS: "business_rule_failed",
        ValidationCategory.ANOMALY: "anomaly_detected",
        ValidationCategory.DUPLICATE: "duplicate_detected",
    }

    # Rule ID to field name mapping for completeness rules
    # Tied to README Section 2.2.1 Completeness Rules
    COMPLETENESS_FIELD_MAP = {
        "COMP-001": "invoice_number",
        "COMP-002": "invoice_date",
        "COMP-003": "seller_name",
        "COMP-004": "buyer_name",
        "COMP-005": "totals",
        "COMP-006": "line_items",
    }

    # Rule ID to rule name mapping for business/format/anomaly rules
    # Tied to README Sections 2.2.2, 2.2.3, 2.2.4
    RULE_NAME_MAP = {
        # Format rules (FMT-*)
        "FMT-001": "date_out_of_range",
        "FMT-002": "invalid_currency",
        "FMT-003": "invalid_invoice_number_format",
        # Business rules (BIZ-*)
        "BIZ-001": "line_items_net_total_mismatch",
        "BIZ-002": "tax_calculation_incorrect",
        "BIZ-003": "tax_rate_unreasonable",
        "BIZ-004": "due_date_before_invoice_date",
        "BIZ-005": "line_item_calculation_incorrect",
        # Anomaly rules (ANOM-*)
        "ANOM-001": "negative_totals",
        "ANOM-002": "non_sequential_positions",
        "ANOM-003": "suspiciously_high_total",
        "ANOM-004": "suspiciously_low_total",
        # Duplicate rules (DUP-*)
        "DUP-001": "duplicate_invoice",
    }

    def __init__(self, validator: InvoiceValidator | None = None) -> None:
        """
        Initialize the QC validator.

        Args:
            validator: Optional custom InvoiceValidator instance.
                       If not provided, uses default validator with all rules.
        """
        self.validator = validator or InvoiceValidator()

    def _format_error_message(self, result: ValidationResult) -> str:
        """
        Format a validation result into a standardized error message.

        Format: "category_prefix: description"

        Examples:
            - "missing_field: buyer_name"
            - "business_rule_failed: totals_mismatch"
            - "format_invalid: date_out_of_range"

        Args:
            result: ValidationResult from a rule execution

        Returns:
            Formatted error message string
        """
        prefix = self.CATEGORY_ERROR_PREFIX.get(result.category, "validation_error")

        # For completeness rules, use the field name
        if result.category == ValidationCategory.COMPLETENESS:
            field_name = self.COMPLETENESS_FIELD_MAP.get(
                result.rule_id, result.field or result.rule_name
            )
            return f"{prefix}: {field_name}"

        # For other rules, use the mapped rule name or fall back to rule_id
        rule_name = self.RULE_NAME_MAP.get(
            result.rule_id, result.rule_name.lower().replace(" ", "_")
        )
        return f"{prefix}: {rule_name}"

    def _get_invoice_id(self, invoice: Invoice) -> str:
        """
        Get a unique identifier for the invoice.

        Priority: invoice_number > source_file > "unknown"

        Args:
            invoice: The invoice to identify

        Returns:
            String identifier for the invoice
        """
        if invoice.invoice_number:
            return invoice.invoice_number
        if invoice.source_file:
            return invoice.source_file
        return f"unknown_{id(invoice)}"

    def validate_invoice(self, invoice: Invoice) -> InvoiceQCResult:
        """
        Validate a single invoice and return the QC result.

        Applies all rules from Part A (README Section 2.2):
        - Completeness rules (COMP-001 to COMP-006)
        - Format rules (FMT-001 to FMT-003)
        - Business rules (BIZ-001 to BIZ-005)
        - Anomaly rules (ANOM-001 to ANOM-004, DUP-001)

        Args:
            invoice: The Invoice object to validate

        Returns:
            InvoiceQCResult with validation status and errors/warnings
        """
        invoice_id = self._get_invoice_id(invoice)
        validation_results = self.validator.validate(invoice)

        errors: list[str] = []
        warnings: list[str] = []
        rule_details: list[dict[str, Any]] = []

        for result in validation_results:
            # Build detailed rule result
            rule_detail = {
                "rule_id": result.rule_id,
                "rule_name": result.rule_name,
                "category": result.category.value,
                "severity": result.severity.value,
                "passed": result.passed,
                "message": result.message,
            }
            if result.field:
                rule_detail["field"] = result.field
            if result.expected:
                rule_detail["expected"] = result.expected
            if result.actual:
                rule_detail["actual"] = result.actual
            rule_details.append(rule_detail)

            # Categorize failures
            if not result.passed:
                formatted_msg = self._format_error_message(result)

                if result.severity == ValidationSeverity.ERROR:
                    errors.append(formatted_msg)
                elif result.severity == ValidationSeverity.WARNING:
                    warnings.append(formatted_msg)
                # INFO-level issues are captured in rule_details but not in errors/warnings

        is_valid = len(errors) == 0

        return InvoiceQCResult(
            invoice_id=invoice_id,
            is_valid=is_valid,
            errors=errors,
            warnings=warnings,
            rule_results=rule_details,
        )

    def validate_batch(self, invoices: list[Invoice]) -> BatchQCResult:
        """
        Validate a batch of invoices and return aggregated results.

        This is the main entry point for Part C validation.

        Args:
            invoices: List of Invoice objects (from Part B extractor)

        Returns:
            BatchQCResult containing:
            - results: List of InvoiceQCResult for each invoice
            - summary: ValidationSummary with aggregated statistics

        Example:
            >>> from src.extractor import BatchProcessor
            >>> from src.validators.qc_validator import InvoiceQCValidator
            >>>
            >>> # Get invoices from extractor
            >>> processor = BatchProcessor()
            >>> batch = processor.process_folder("invoices/")
            >>> invoices = [r.invoice for r in batch.results if r.invoice]
            >>>
            >>> # Validate
            >>> qc = InvoiceQCValidator()
            >>> result = qc.validate_batch(invoices)
            >>>
            >>> # Access summary
            >>> print(result.summary.to_dict())
        """
        results: list[InvoiceQCResult] = []
        all_errors: list[str] = []
        all_warnings: list[str] = []

        for invoice in invoices:
            qc_result = self.validate_invoice(invoice)
            results.append(qc_result)
            all_errors.extend(qc_result.errors)
            all_warnings.extend(qc_result.warnings)

        # Count valid/invalid
        valid_count = sum(1 for r in results if r.is_valid)
        invalid_count = len(results) - valid_count

        # Aggregate error counts
        error_counts = dict(Counter(all_errors))
        warning_counts = dict(Counter(all_warnings))

        summary = ValidationSummary(
            total_invoices=len(invoices),
            valid_invoices=valid_count,
            invalid_invoices=invalid_count,
            error_counts=error_counts,
            warning_counts=warning_counts,
        )

        return BatchQCResult(results=results, summary=summary)

    def _normalize_invoice_dict(self, inv_dict: dict[str, Any]) -> dict[str, Any]:
        """
        Normalize invoice dictionary to match Invoice schema.

        Handles flattened format from batch processor (seller_name, buyer_name)
        and converts to nested format (seller: {name: ...}, buyer: {name: ...}).
        """
        normalized = inv_dict.copy()

        # Remove metadata fields that start with _
        normalized = {k: v for k, v in normalized.items() if not k.startswith("_")}

        # Convert flattened seller_name/buyer_name to nested seller/buyer objects
        if "seller_name" in normalized and "seller" not in normalized:
            seller_name = normalized.pop("seller_name")
            if seller_name:
                address_dict = Address().model_dump()  # type: ignore[call-arg]
                normalized["seller"] = {"name": seller_name, "address": address_dict}

        if "buyer_name" in normalized and "buyer" not in normalized:
            buyer_name = normalized.pop("buyer_name")
            if buyer_name:
                address_dict = Address().model_dump()  # type: ignore[call-arg]
                normalized["buyer"] = {"name": buyer_name, "address": address_dict}

        # Ensure seller and buyer exist (required fields)
        if "seller" not in normalized:
            address_dict = Address().model_dump()  # type: ignore[call-arg]
            normalized["seller"] = {"name": "", "address": address_dict}

        if "buyer" not in normalized:
            address_dict = Address().model_dump()  # type: ignore[call-arg]
            normalized["buyer"] = {"name": "", "address": address_dict}

        # Convert line_items quantities/prices from strings to numbers if needed
        if "line_items" in normalized:
            for item in normalized["line_items"]:
                for field in ["quantity", "unit_price", "line_total"]:
                    if field in item and isinstance(item[field], str):
                        try:
                            item[field] = float(item[field])
                        except (ValueError, TypeError):
                            pass

        return normalized

    def validate_from_dicts(self, invoice_dicts: list[dict[str, Any]]) -> BatchQCResult:
        """
        Validate invoices from dictionary representations.

        Convenience method for validating JSON-parsed invoice data.
        Handles both full Invoice schema format and flattened format from batch processor.

        Args:
            invoice_dicts: List of invoice data as dictionaries

        Returns:
            BatchQCResult with validation results and summary

        Raises:
            ValueError: If any invoice dict cannot be parsed into Invoice
        """
        invoices: list[Invoice] = []
        parse_errors: list[InvoiceQCResult] = []

        for i, inv_dict in enumerate(invoice_dicts):
            try:
                # Normalize the dictionary to match Invoice schema
                normalized_dict = self._normalize_invoice_dict(inv_dict)
                invoice = Invoice.model_validate(normalized_dict)
                invoices.append(invoice)
            except ValidationError as e:
                # Parse Pydantic validation errors into individual field errors
                invoice_id = (
                    inv_dict.get("invoice_number")
                    or inv_dict.get("_source_file")
                    or inv_dict.get("source_file")
                    or f"invoice_{i}"
                )
                
                # Extract individual field errors from Pydantic ValidationError
                field_errors: list[str] = []
                for error in e.errors():
                    # Get field location (e.g., ("invoice_number",) or ("seller", "name"))
                    loc = error.get("loc", ())
                    error_type = error.get("type", "validation_error")
                    error_msg = error.get("msg", "Validation failed")
                    
                    # Build field path
                    if loc:
                        # Join location tuple into field path (e.g., "invoice_number" or "seller.name")
                        field_path = ".".join(str(loc_item) for loc_item in loc if loc_item != "__root__")
                        
                        # Format based on error type
                        if error_type == "missing":
                            field_errors.append(f"missing_field: {field_path}")
                        elif error_type in ("value_error", "type_error"):
                            field_errors.append(f"format_invalid: {field_path} - {error_msg}")
                        else:
                            field_errors.append(f"parse_error: {field_path} - {error_msg}")
                    else:
                        # No specific field, use general error message
                        field_errors.append(f"parse_error: {error_msg}")
                
                # If no individual errors extracted, use the full error message
                if not field_errors:
                    field_errors = [f"parse_error: {str(e)}"]
                
                parse_errors.append(
                    InvoiceQCResult(
                        invoice_id=str(invoice_id),
                        is_valid=False,
                        errors=field_errors,
                    )
                )
            except Exception as e:
                # Handle non-Pydantic exceptions
                invoice_id = (
                    inv_dict.get("invoice_number")
                    or inv_dict.get("_source_file")
                    or inv_dict.get("source_file")
                    or f"invoice_{i}"
                )
                parse_errors.append(
                    InvoiceQCResult(
                        invoice_id=str(invoice_id),
                        is_valid=False,
                        errors=[f"parse_error: {str(e)}"],
                    )
                )

        # Validate successfully parsed invoices
        if invoices:
            batch_result = self.validate_batch(invoices)
            # Prepend parse errors to results
            all_results = parse_errors + batch_result.results

            # Update summary to include parse errors
            summary = ValidationSummary(
                total_invoices=len(invoice_dicts),
                valid_invoices=batch_result.summary.valid_invoices,
                invalid_invoices=batch_result.summary.invalid_invoices + len(parse_errors),
                error_counts=batch_result.summary.error_counts,
                warning_counts=batch_result.summary.warning_counts,
            )

            # Add parse error counts
            for pe in parse_errors:
                for err in pe.errors:
                    summary.error_counts[err] = summary.error_counts.get(err, 0) + 1

            return BatchQCResult(results=all_results, summary=summary)
        else:
            # All invoices failed to parse
            error_counts: dict[str, int] = {}
            for pe in parse_errors:
                for err in pe.errors:
                    error_counts[err] = error_counts.get(err, 0) + 1

            summary = ValidationSummary(
                total_invoices=len(invoice_dicts),
                valid_invoices=0,
                invalid_invoices=len(parse_errors),
                error_counts=error_counts,
            )
            return BatchQCResult(results=parse_errors, summary=summary)
