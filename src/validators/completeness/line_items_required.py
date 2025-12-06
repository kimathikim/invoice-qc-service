"""Line items required validation rule"""

from src.schemas.invoice import Invoice
from src.validators.base import (
    ValidationCategory,
    ValidationResult,
    ValidationRule,
    ValidationSeverity,
)


class LineItemsRequired(ValidationRule):
    """Invoice should have at least one line item"""

    def __init__(self) -> None:
        super().__init__(
            rule_id="COMP-006",
            name="Line Items Required",
            category=ValidationCategory.COMPLETENESS,
            severity=ValidationSeverity.WARNING,
            description="Invoices typically should have at least one line item detailing the purchase.",
        )

    def validate(self, invoice: Invoice) -> ValidationResult:
        if not invoice.line_items or len(invoice.line_items) == 0:
            return self._fail(
                "Invoice has no line items",
                field="line_items",
                expected="At least 1 line item",
                actual="0 line items",
            )
        return self._pass(f"Invoice has {len(invoice.line_items)} line item(s)")
