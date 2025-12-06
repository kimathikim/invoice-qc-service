"""Suspiciously high total validation rule"""

from decimal import Decimal

from src.schemas.invoice import Invoice
from src.validators.base import (
    ValidationCategory,
    ValidationResult,
    ValidationRule,
    ValidationSeverity,
)


class SuspiciouslyHighTotal(ValidationRule):
    """Flag invoices with unusually high totals"""

    def __init__(self, threshold: Decimal = Decimal("1000000")):
        super().__init__(
            rule_id="ANOM-003",
            name="Suspiciously High Total",
            category=ValidationCategory.ANOMALY,
            severity=ValidationSeverity.WARNING,
            description="Very high invoice totals may need additional review.",
        )
        self.threshold = threshold

    def validate(self, invoice: Invoice) -> ValidationResult:
        if invoice.gross_total > self.threshold:
            return self._fail(
                f"Invoice total ({invoice.gross_total:.2f}) exceeds review threshold ({self.threshold:.2f})",
                field="gross_total",
                expected=f"<= {self.threshold:.2f}",
                actual=f"{invoice.gross_total:.2f}",
            )
        return self._pass("Invoice total is within normal range")
