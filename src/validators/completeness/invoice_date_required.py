"""Invoice date required validation rule"""

from src.schemas.invoice import Invoice
from src.validators.base import (
    ValidationCategory,
    ValidationResult,
    ValidationRule,
    ValidationSeverity,
)


class InvoiceDateRequired(ValidationRule):
    """Invoice must have a valid invoice date"""

    def __init__(self) -> None:
        super().__init__(
            rule_id="COMP-002",
            name="Invoice Date Required",
            category=ValidationCategory.COMPLETENESS,
            severity=ValidationSeverity.ERROR,
            description="Every invoice must have an issue date for legal and accounting purposes.",
        )

    def validate(self, invoice: Invoice) -> ValidationResult:
        if not invoice.invoice_date:
            return self._fail(
                "Invoice date is missing",
                field="invoice_date",
                expected="Valid date",
                actual="None",
            )
        return self._pass("Invoice date is present")
