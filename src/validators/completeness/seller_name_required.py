"""Seller name required validation rule"""

from src.schemas.invoice import Invoice
from src.validators.base import (
    ValidationCategory,
    ValidationResult,
    ValidationRule,
    ValidationSeverity,
)


class SellerNameRequired(ValidationRule):
    """Seller name must not be empty"""

    def __init__(self) -> None:
        super().__init__(
            rule_id="COMP-003",
            name="Seller Name Required",
            category=ValidationCategory.COMPLETENESS,
            severity=ValidationSeverity.ERROR,
            description="Seller/vendor name is essential for identifying the issuing party.",
        )

    def validate(self, invoice: Invoice) -> ValidationResult:
        if not invoice.seller or not invoice.seller.name or not invoice.seller.name.strip():
            return self._fail(
                "Seller name is missing or empty",
                field="seller.name",
                expected="Non-empty string",
                actual=repr(invoice.seller.name if invoice.seller else None),
            )
        return self._pass("Seller name is present")
