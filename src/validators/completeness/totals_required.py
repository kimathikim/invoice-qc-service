"""Totals required validation rule"""

from src.schemas.invoice import Invoice
from src.validators.base import (
    ValidationCategory,
    ValidationResult,
    ValidationRule,
    ValidationSeverity,
)


class TotalsRequired(ValidationRule):
    """Invoice must have net, tax, and gross totals"""

    def __init__(self) -> None:
        super().__init__(
            rule_id="COMP-005",
            name="Totals Required",
            category=ValidationCategory.COMPLETENESS,
            severity=ValidationSeverity.ERROR,
            description="All monetary totals (net, tax, gross) are required for accounting.",
        )

    def validate(self, invoice: Invoice) -> ValidationResult:
        missing: list[str] = []
        if invoice.net_total is None:
            missing.append("net_total")
        if invoice.tax_amount is None:
            missing.append("tax_amount")
        if invoice.gross_total is None:
            missing.append("gross_total")

        if missing:
            return self._fail(
                f"Missing required totals: {', '.join(missing)}",
                field=", ".join(missing),
                expected="Decimal values",
                actual="None",
            )
        return self._pass("All totals are present")
