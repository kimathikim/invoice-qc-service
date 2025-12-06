"""Due date after invoice date validation rule"""

from src.schemas.invoice import Invoice
from src.validators.base import (
    ValidationCategory,
    ValidationResult,
    ValidationRule,
    ValidationSeverity,
)


class DueDateAfterInvoiceDate(ValidationRule):
    """Due date must be on or after invoice date"""

    def __init__(self) -> None:
        super().__init__(
            rule_id="BIZ-004",
            name="Due Date After Invoice Date",
            category=ValidationCategory.BUSINESS,
            severity=ValidationSeverity.ERROR,
            description="Payment due date cannot be before the invoice issue date.",
        )

    def validate(self, invoice: Invoice) -> ValidationResult:
        if not invoice.due_date:
            return self._pass("No due date specified")

        if invoice.due_date < invoice.invoice_date:
            return self._fail(
                f"Due date ({invoice.due_date}) is before invoice date ({invoice.invoice_date})",
                field="due_date",
                expected=f"Date >= {invoice.invoice_date}",
                actual=str(invoice.due_date),
            )
        return self._pass("Due date is valid")
