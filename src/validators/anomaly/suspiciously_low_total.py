"""Suspiciously low total validation rule"""

from decimal import Decimal

from src.schemas.invoice import Invoice
from src.validators.base import (
    ValidationCategory,
    ValidationResult,
    ValidationRule,
    ValidationSeverity,
)


class SuspiciouslyLowTotal(ValidationRule):
    """Flag invoices with zero or very low totals"""

    def __init__(self, threshold: Decimal = Decimal("0.01")):
        super().__init__(
            rule_id="ANOM-004",
            name="Suspiciously Low Total",
            category=ValidationCategory.ANOMALY,
            severity=ValidationSeverity.WARNING,
            description="Very low or zero invoice totals may indicate extraction errors.",
        )
        self.threshold = threshold

    def validate(self, invoice: Invoice) -> ValidationResult:
        if invoice.gross_total <= self.threshold:
            return self._fail(
                f"Invoice total ({invoice.gross_total:.2f}) is suspiciously low",
                field="gross_total",
                expected=f"> {self.threshold:.2f}",
                actual=f"{invoice.gross_total:.2f}",
            )
        return self._pass("Invoice total is reasonable")
