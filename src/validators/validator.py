"""Main invoice validator engine"""

from src.schemas.invoice import Invoice
from src.validators.anomaly import (
    LineItemPositionSequential,
    SuspiciouslyHighTotal,
    SuspiciouslyLowTotal,
    TotalsNotNegative,
)
from src.validators.base import ValidationResult, ValidationRule, ValidationSeverity
from src.validators.business import (
    DueDateAfterInvoiceDate,
    LineItemQuantityTimesUnitPriceEqualsTotal,
    LineItemTotalsMatchNetTotal,
    TaxCalculationCorrect,
    TaxRateReasonable,
)
from src.validators.completeness import (
    BuyerNameRequired,
    InvoiceDateRequired,
    InvoiceNumberRequired,
    LineItemsRequired,
    SellerNameRequired,
    TotalsRequired,
)
from src.validators.duplicate import DuplicateInvoiceCheck
from src.validators.format import CurrencyValid, DateInReasonableRange, InvoiceNumberFormat


class InvoiceValidator:
    """
    Main validation engine that runs all configured rules against an invoice.
    """

    def __init__(self) -> None:
        self.rules: list[ValidationRule] = []
        self._initialize_default_rules()

    def _initialize_default_rules(self) -> None:
        """Initialize with all default validation rules"""
        # Completeness rules
        self.rules.extend(
            [
                InvoiceNumberRequired(),
                InvoiceDateRequired(),
                SellerNameRequired(),
                BuyerNameRequired(),
                TotalsRequired(),
                LineItemsRequired(),
            ]
        )

        # Format rules
        self.rules.extend(
            [
                DateInReasonableRange(),
                CurrencyValid(),
                InvoiceNumberFormat(),
            ]
        )

        # Business rules
        self.rules.extend(
            [
                LineItemTotalsMatchNetTotal(),
                TaxCalculationCorrect(),
                TaxRateReasonable(),
                DueDateAfterInvoiceDate(),
                LineItemQuantityTimesUnitPriceEqualsTotal(),
            ]
        )

        # Anomaly rules
        self.rules.extend(
            [
                TotalsNotNegative(),
                LineItemPositionSequential(),
                SuspiciouslyHighTotal(),
                SuspiciouslyLowTotal(),
                DuplicateInvoiceCheck(),
            ]
        )

    def add_rule(self, rule: ValidationRule) -> None:
        """Add a custom validation rule"""
        self.rules.append(rule)

    def validate(self, invoice: Invoice) -> list[ValidationResult]:
        """
        Run all validation rules against the invoice.
        Returns a list of ValidationResult objects.
        """
        results = []
        for rule in self.rules:
            try:
                result = rule.validate(invoice)
                results.append(result)
            except Exception as e:
                # If a rule fails to execute, record it as an error
                from src.validators.base import ValidationCategory

                results.append(
                    ValidationResult(
                        rule_id=rule.rule_id,
                        rule_name=rule.name,
                        category=rule.category,
                        severity=ValidationSeverity.ERROR,
                        passed=False,
                        message=f"Rule execution failed: {str(e)}",
                    )
                )
        return results

    def validate_all(
        self, invoice: Invoice
    ) -> tuple[bool, list[ValidationResult], list[ValidationResult]]:
        """
        Validate invoice and return summary.
        Returns: (is_valid, errors, warnings)
        """
        results = self.validate(invoice)
        errors = [r for r in results if not r.passed and r.severity == ValidationSeverity.ERROR]
        warnings = [
            r for r in results if not r.passed and r.severity == ValidationSeverity.WARNING
        ]

        is_valid = len(errors) == 0
        return is_valid, errors, warnings

    def get_rules_summary(self) -> list[dict[str, str]]:
        """Get a summary of all registered rules"""
        return [
            {
                "id": rule.rule_id,
                "name": rule.name,
                "category": rule.category.value,
                "severity": rule.severity.value,
                "description": rule.description,
            }
            for rule in self.rules
        ]

