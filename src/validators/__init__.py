"""
Invoice Validation Rules

This module exports all validation rule classes and the main validator.
"""

from src.validators.anomaly import (
    LineItemPositionSequential,
    SuspiciouslyHighTotal,
    SuspiciouslyLowTotal,
    TotalsNotNegative,
)
from src.validators.base import (
    ValidationCategory,
    ValidationResult,
    ValidationRule,
    ValidationSeverity,
)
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
from src.validators.validator import InvoiceValidator

__all__ = [
    # Base classes
    "ValidationRule",
    "ValidationResult",
    "ValidationCategory",
    "ValidationSeverity",
    # Main validator
    "InvoiceValidator",
    # Completeness rules
    "InvoiceNumberRequired",
    "InvoiceDateRequired",
    "SellerNameRequired",
    "BuyerNameRequired",
    "TotalsRequired",
    "LineItemsRequired",
    # Format rules
    "DateInReasonableRange",
    "CurrencyValid",
    "InvoiceNumberFormat",
    # Business rules
    "LineItemTotalsMatchNetTotal",
    "TaxCalculationCorrect",
    "TaxRateReasonable",
    "DueDateAfterInvoiceDate",
    "LineItemQuantityTimesUnitPriceEqualsTotal",
    # Anomaly rules
    "TotalsNotNegative",
    "LineItemPositionSequential",
    "SuspiciouslyHighTotal",
    "SuspiciouslyLowTotal",
    "DuplicateInvoiceCheck",
]
