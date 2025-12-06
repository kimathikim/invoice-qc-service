"""Totals not negative validation rule"""

from src.schemas.invoice import Invoice
from src.validators.base import (
    ValidationCategory,
    ValidationResult,
    ValidationRule,
    ValidationSeverity,
)


class TotalsNotNegative(ValidationRule):
    """All monetary totals should not be negative"""

    def __init__(self) -> None:
        super().__init__(
            rule_id="ANOM-001",
            name="Totals Not Negative",
            category=ValidationCategory.ANOMALY,
            severity=ValidationSeverity.ERROR,
            description="Invoice totals should not be negative (except for credit notes).",
        )

    def validate(self, invoice: Invoice) -> ValidationResult:
        negatives = []
        if invoice.net_total < 0:
            negatives.append(f"net_total={invoice.net_total}")
        if invoice.tax_amount < 0:
            negatives.append(f"tax_amount={invoice.tax_amount}")
        if invoice.gross_total < 0:
            negatives.append(f"gross_total={invoice.gross_total}")

        if negatives:
            return self._fail(
                f"Negative totals detected: {', '.join(negatives)}",
                field="totals",
                expected="Non-negative values",
                actual=", ".join(negatives),
            )
        return self._pass("All totals are non-negative")
