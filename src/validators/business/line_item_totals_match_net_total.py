"""Line item totals match net total validation rule"""

from decimal import Decimal

from src.schemas.invoice import Invoice
from src.validators.base import (
    ValidationCategory,
    ValidationResult,
    ValidationRule,
    ValidationSeverity,
)


class LineItemTotalsMatchNetTotal(ValidationRule):
    """Sum of line item totals should approximately equal net total"""

    def __init__(self, tolerance: Decimal = Decimal("0.05")):
        super().__init__(
            rule_id="BIZ-001",
            name="Line Items Sum Matches Net Total",
            category=ValidationCategory.BUSINESS,
            severity=ValidationSeverity.ERROR,
            description="The sum of all line item totals should equal the invoice net total.",
        )
        self.tolerance = tolerance

    def validate(self, invoice: Invoice) -> ValidationResult:
        if not invoice.line_items:
            return self._pass("No line items to validate")

        line_items_sum = sum(item.line_total for item in invoice.line_items)
        net_total = invoice.net_total

        difference = abs(line_items_sum - net_total)
        # Allow for small rounding differences (percentage of the net total)
        allowed_diff = max(self.tolerance, net_total * Decimal("0.01"))

        if difference > allowed_diff:
            return self._fail(
                f"Line items sum ({line_items_sum:.2f}) does not match net total ({net_total:.2f})",
                field="line_items",
                expected=f"Sum ≈ {net_total:.2f}",
                actual=f"Sum = {line_items_sum:.2f} (diff: {difference:.2f})",
            )
        return self._pass(f"Line items sum matches net total (diff: {difference:.2f})")
