"""Tax rate reasonable validation rule"""

from decimal import Decimal

from src.schemas.invoice import Invoice
from src.validators.base import (
    ValidationCategory,
    ValidationResult,
    ValidationRule,
    ValidationSeverity,
)


class TaxRateReasonable(ValidationRule):
    """Verify tax rate matches expected rate based on tax_amount / net_total"""

    def __init__(self, tolerance: Decimal = Decimal("0.5")):
        super().__init__(
            rule_id="BIZ-003",
            name="Tax Rate Reasonable",
            category=ValidationCategory.BUSINESS,
            severity=ValidationSeverity.WARNING,
            description="Calculated tax rate should match the stated tax rate.",
        )
        self.tolerance = tolerance  # percentage points

    def validate(self, invoice: Invoice) -> ValidationResult:
        if invoice.net_total == 0:
            return self._pass("Cannot verify tax rate with zero net total")

        calculated_rate = (invoice.tax_amount / invoice.net_total) * 100
        stated_rate = invoice.tax_rate

        difference = abs(calculated_rate - stated_rate)

        if difference > self.tolerance:
            return self._fail(
                f"Tax rate mismatch: stated {stated_rate:.2f}% vs calculated {calculated_rate:.2f}%",
                field="tax_rate",
                expected=f"{stated_rate:.2f}%",
                actual=f"{calculated_rate:.2f}% (diff: {difference:.2f}pp)",
            )
        return self._pass(f"Tax rate is consistent ({stated_rate:.2f}%)")
