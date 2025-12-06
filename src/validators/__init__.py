"""
Invoice Validation Rules

This module exports all validation rule classes and the main validator.

Part C: Validation Core exports:
- InvoiceQCValidator: Batch validation of invoices
- InvoiceQCResult: Per-invoice validation result
- ValidationSummary: Aggregated validation summary
- BatchQCResult: Complete batch validation result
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
from src.validators.qc_validator import (
    BatchQCResult,
    InvoiceQCResult,
    InvoiceQCValidator,
    ValidationSummary,
)
from src.validators.validator import InvoiceValidator

__all__ = [
    # Base classes
    "ValidationRule",
    "ValidationResult",
    "ValidationCategory",
    "ValidationSeverity",
    # Main validator (Part A)
    "InvoiceValidator",
    # QC Validator (Part C)
    "InvoiceQCValidator",
    "InvoiceQCResult",
    "ValidationSummary",
    "BatchQCResult",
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
