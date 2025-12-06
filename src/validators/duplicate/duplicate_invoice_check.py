"""Duplicate invoice check validation rule"""

from src.schemas.invoice import Invoice
from src.validators.base import (
    ValidationCategory,
    ValidationResult,
    ValidationRule,
    ValidationSeverity,
)


class DuplicateInvoiceCheck(ValidationRule):
    """
    Check for potential duplicate invoices.
    Note: This rule requires a list of existing invoices for comparison.
    """

    def __init__(self) -> None:
        super().__init__(
            rule_id="DUP-001",
            name="Duplicate Invoice Detection",
            category=ValidationCategory.DUPLICATE,
            severity=ValidationSeverity.ERROR,
            description="Same invoice number + seller + date combination should not exist multiple times.",
        )
        self._existing_invoices: list[Invoice] = []

    def set_existing_invoices(self, invoices: list[Invoice]) -> None:
        """Set the list of existing invoices to check against"""
        self._existing_invoices = invoices

    def validate(self, invoice: Invoice) -> ValidationResult:
        for existing in self._existing_invoices:
            if (
                existing.invoice_number == invoice.invoice_number
                and existing.seller.name == invoice.seller.name
                and existing.invoice_date == invoice.invoice_date
            ):
                return self._fail(
                    f"Duplicate invoice found: {invoice.invoice_number} from {invoice.seller.name} on {invoice.invoice_date}",
                    field="invoice_number",
                    expected="Unique combination",
                    actual="Duplicate of existing invoice",
                )
        return self._pass("No duplicate found")
