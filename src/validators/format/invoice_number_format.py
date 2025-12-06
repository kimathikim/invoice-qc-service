"""Invoice number format validation rule"""

import re

from src.schemas.invoice import Invoice
from src.validators.base import (
    ValidationCategory,
    ValidationResult,
    ValidationRule,
    ValidationSeverity,
)


class InvoiceNumberFormat(ValidationRule):
    """Invoice number should follow expected patterns"""

    def __init__(self) -> None:
        super().__init__(
            rule_id="FMT-003",
            name="Invoice Number Format",
            category=ValidationCategory.FORMAT,
            severity=ValidationSeverity.INFO,
            description="Invoice numbers typically follow alphanumeric patterns.",
        )

    def validate(self, invoice: Invoice) -> ValidationResult:
        if not invoice.invoice_number:
            return self._pass("No invoice number to validate")

        # Check for reasonable length and characters
        number = invoice.invoice_number.strip()
        if len(number) < 3:
            return self._fail(
                "Invoice number is suspiciously short",
                field="invoice_number",
                expected="At least 3 characters",
                actual=f"{len(number)} characters",
            )
        if len(number) > 50:
            return self._fail(
                "Invoice number is suspiciously long",
                field="invoice_number",
                expected="At most 50 characters",
                actual=f"{len(number)} characters",
            )
        # Should be primarily alphanumeric with some special chars allowed
        if not re.match(r"^[A-Za-z0-9\-_/\.]+$", number):
            return self._fail(
                "Invoice number contains unusual characters",
                field="invoice_number",
                expected="Alphanumeric with hyphens, underscores, slashes, dots",
                actual=repr(number),
            )
        return self._pass("Invoice number format is valid")
