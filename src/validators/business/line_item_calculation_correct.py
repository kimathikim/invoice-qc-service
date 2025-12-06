"""Line item calculation correct validation rule"""

from decimal import Decimal

from src.schemas.invoice import Invoice
from src.validators.base import (
    ValidationCategory,
    ValidationResult,
    ValidationRule,
    ValidationSeverity,
)


class LineItemQuantityTimesUnitPriceEqualsTotal(ValidationRule):
    """For each line item, quantity * unit_price should equal line_total"""

    def __init__(self, tolerance: Decimal = Decimal("0.02")):
        super().__init__(
            rule_id="BIZ-005",
            name="Line Item Calculation Correct",
            category=ValidationCategory.BUSINESS,
            severity=ValidationSeverity.WARNING,
            description="Each line item's quantity × unit price should equal line total.",
        )
        self.tolerance = tolerance

    def validate(self, invoice: Invoice) -> ValidationResult:
        if not invoice.line_items:
            return self._pass("No line items to validate")

        errors = []
        for item in invoice.line_items:
            expected = item.quantity * item.unit_price
            difference = abs(expected - item.line_total)

            if difference > self.tolerance:
                errors.append(
                    f"Position {item.position}: {item.quantity} × {item.unit_price:.2f} = {expected:.2f} ≠ {item.line_total:.2f}"
                )

        if errors:
            return self._fail(
                f"Line item calculations incorrect: {'; '.join(errors)}",
                field="line_items",
            )
        return self._pass("All line item calculations are correct")
