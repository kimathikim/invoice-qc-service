"""Date in reasonable range validation rule"""

from datetime import date

from src.schemas.invoice import Invoice
from src.validators.base import (
    ValidationCategory,
    ValidationResult,
    ValidationRule,
    ValidationSeverity,
)


class DateInReasonableRange(ValidationRule):
    """Invoice date should be within a reasonable range"""

    def __init__(self, years_past: int = 5, years_future: int = 1):
        super().__init__(
            rule_id="FMT-001",
            name="Date in Reasonable Range",
            category=ValidationCategory.FORMAT,
            severity=ValidationSeverity.WARNING,
            description="Invoice dates should not be too far in the past or future.",
        )
        self.years_past = years_past
        self.years_future = years_future

    def validate(self, invoice: Invoice) -> ValidationResult:
        if not invoice.invoice_date:
            return self._pass("No date to validate")

        today = date.today()
        min_date = date(today.year - self.years_past, 1, 1)
        max_date = date(today.year + self.years_future, 12, 31)

        if invoice.invoice_date < min_date:
            return self._fail(
                f"Invoice date is more than {self.years_past} years in the past",
                field="invoice_date",
                expected=f"Date after {min_date}",
                actual=str(invoice.invoice_date),
            )
        if invoice.invoice_date > max_date:
            return self._fail(
                f"Invoice date is more than {self.years_future} year(s) in the future",
                field="invoice_date",
                expected=f"Date before {max_date}",
                actual=str(invoice.invoice_date),
            )
        return self._pass("Invoice date is within reasonable range")
