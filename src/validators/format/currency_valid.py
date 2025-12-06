"""Currency valid validation rule"""

from src.schemas.currency import Currency
from src.schemas.invoice import Invoice
from src.validators.base import (
    ValidationCategory,
    ValidationResult,
    ValidationRule,
    ValidationSeverity,
)


class CurrencyValid(ValidationRule):
    """Currency must be a known/supported currency code"""

    def __init__(self) -> None:
        super().__init__(
            rule_id="FMT-002",
            name="Valid Currency Code",
            category=ValidationCategory.FORMAT,
            severity=ValidationSeverity.ERROR,
            description="Currency must be a valid ISO 4217 currency code from supported list.",
        )

    def validate(self, invoice: Invoice) -> ValidationResult:
        if invoice.currency not in Currency:
            return self._fail(
                f"Invalid currency code: {invoice.currency}",
                field="currency",
                expected=f"One of {[c.value for c in Currency]}",
                actual=str(invoice.currency),
            )
        return self._pass(f"Currency {invoice.currency.value} is valid")
