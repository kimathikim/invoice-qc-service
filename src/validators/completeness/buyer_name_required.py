"""Buyer name required validation rule"""

from src.schemas.invoice import Invoice
from src.validators.base import (
    ValidationCategory,
    ValidationResult,
    ValidationRule,
    ValidationSeverity,
)


class BuyerNameRequired(ValidationRule):
    """Buyer name must not be empty"""

    def __init__(self) -> None:
        super().__init__(
            rule_id="COMP-004",
            name="Buyer Name Required",
            category=ValidationCategory.COMPLETENESS,
            severity=ValidationSeverity.ERROR,
            description="Buyer/customer name is essential for identifying the receiving party.",
        )

    def validate(self, invoice: Invoice) -> ValidationResult:
        if not invoice.buyer or not invoice.buyer.name or not invoice.buyer.name.strip():
            return self._fail(
                "Buyer name is missing or empty",
                field="buyer.name",
                expected="Non-empty string",
                actual=repr(invoice.buyer.name if invoice.buyer else None),
            )
        return self._pass("Buyer name is present")
