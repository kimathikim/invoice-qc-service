"""Line item position sequential validation rule"""

from src.schemas.invoice import Invoice
from src.validators.base import (
    ValidationCategory,
    ValidationResult,
    ValidationRule,
    ValidationSeverity,
)


class LineItemPositionSequential(ValidationRule):
    """Line item positions should be sequential starting from 1"""

    def __init__(self) -> None:
        super().__init__(
            rule_id="ANOM-002",
            name="Line Item Positions Sequential",
            category=ValidationCategory.ANOMALY,
            severity=ValidationSeverity.INFO,
            description="Line item position numbers should be sequential (1, 2, 3...).",
        )

    def validate(self, invoice: Invoice) -> ValidationResult:
        if not invoice.line_items:
            return self._pass("No line items to validate")

        positions = [item.position for item in invoice.line_items]
        expected_positions = list(range(1, len(positions) + 1))

        if sorted(positions) != expected_positions:
            return self._fail(
                f"Non-sequential line item positions: {positions}",
                field="line_items.position",
                expected=str(expected_positions),
                actual=str(positions),
            )
        return self._pass("Line item positions are sequential")
