"""Invoice number required validation rule"""

from src.schemas.invoice import Invoice
from src.validators.base import (
    ValidationCategory,
    ValidationResult,
    ValidationRule,
    ValidationSeverity,
)


class InvoiceNumberRequired(ValidationRule):
    """Invoice must have a non-empty invoice number"""

    def __init__(self) -> None:
        super().__init__(
            rule_id="COMP-001",
            name="Invoice Number Required",
            category=ValidationCategory.COMPLETENESS,
            severity=ValidationSeverity.ERROR,
            description="Every invoice must have a unique, non-empty invoice number for identification and tracking.",
        )

    def validate(self, invoice: Invoice) -> ValidationResult:
        if not invoice.invoice_number or not invoice.invoice_number.strip():
            return self._fail(
                "Invoice number is missing or empty",
                field="invoice_number",
                expected="Non-empty string",
                actual=repr(invoice.invoice_number),
            )
        return self._pass("Invoice number is present")
