"""Tax calculation correct validation rule"""

from decimal import Decimal

from src.schemas.invoice import Invoice
from src.validators.base import (
    ValidationCategory,
    ValidationResult,
    ValidationRule,
    ValidationSeverity,
)


class TaxCalculationCorrect(ValidationRule):
    """net_total + tax_amount should approximately equal gross_total"""

    def __init__(self, tolerance: Decimal = Decimal("0.05")):
        super().__init__(
            rule_id="BIZ-002",
            name="Tax Calculation Correct",
            category=ValidationCategory.BUSINESS,
            severity=ValidationSeverity.ERROR,
            description="Net total plus tax amount should equal gross total.",
        )
        self.tolerance = tolerance

    def validate(self, invoice: Invoice) -> ValidationResult:
        expected_gross = invoice.net_total + invoice.tax_amount
        actual_gross = invoice.gross_total

        difference = abs(expected_gross - actual_gross)
        allowed_diff = max(self.tolerance, actual_gross * Decimal("0.01"))

        if difference > allowed_diff:
            return self._fail(
                f"Tax calculation mismatch: {invoice.net_total:.2f} + {invoice.tax_amount:.2f} ≠ {actual_gross:.2f}",
                field="gross_total",
                expected=f"{expected_gross:.2f}",
                actual=f"{actual_gross:.2f} (diff: {difference:.2f})",
            )
        return self._pass("Tax calculation is correct")
