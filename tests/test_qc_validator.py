"""
Tests for Part C: Validation Core (qc_validator.py)

Tests the InvoiceQCValidator class that:
1. Consumes a list of invoice objects from the extractor
2. Applies validation rules from Part A
3. Returns per-invoice validation results and aggregated summary
"""

from datetime import date
from decimal import Decimal

import pytest

from src.schemas.address import Address
from src.schemas.invoice import Invoice
from src.schemas.line_item import LineItem
from src.schemas.party import Party
from src.validators.qc_validator import (
    BatchQCResult,
    InvoiceQCResult,
    InvoiceQCValidator,
    ValidationSummary,
)


@pytest.fixture
def valid_invoice() -> Invoice:
    """Create a valid invoice that should pass all validations"""
    return Invoice(
        invoice_number="INV-001",
        invoice_date=date(2024, 1, 15),
        seller=Party(name="Test Seller GmbH", address=Address()),
        buyer=Party(name="Test Buyer AG", address=Address()),
        currency="EUR",
        net_total=Decimal("100.00"),
        tax_rate=Decimal("19.00"),
        tax_amount=Decimal("19.00"),
        gross_total=Decimal("119.00"),
        line_items=[
            LineItem(
                position=1,
                description="Test Product",
                quantity=Decimal("10"),
                unit_price=Decimal("10.00"),
                line_total=Decimal("100.00"),
            )
        ],
    )


@pytest.fixture
def invalid_invoice_missing_buyer() -> Invoice:
    """Create an invoice with missing buyer name - should fail COMP-004"""
    return Invoice(
        invoice_number="INV-002",
        invoice_date=date(2024, 1, 16),
        seller=Party(name="Test Seller GmbH", address=Address()),
        buyer=Party(name="", address=Address()),  # Empty buyer name
        currency="EUR",
        net_total=Decimal("200.00"),
        tax_rate=Decimal("19.00"),
        tax_amount=Decimal("38.00"),
        gross_total=Decimal("238.00"),
    )


@pytest.fixture
def invalid_invoice_tax_mismatch() -> Invoice:
    """Create an invoice with incorrect tax calculation - should fail BIZ-002

    BIZ-002 checks: net_total + tax_amount = gross_total
    This invoice has: 100 + 19 != 130 (should be 119)
    """
    return Invoice(
        invoice_number="INV-003",
        invoice_date=date(2024, 1, 17),
        seller=Party(name="Test Seller GmbH", address=Address()),
        buyer=Party(name="Test Buyer AG", address=Address()),
        currency="EUR",
        net_total=Decimal("100.00"),
        tax_rate=Decimal("19.00"),
        tax_amount=Decimal("19.00"),
        gross_total=Decimal("130.00"),  # Wrong! Should be 119.00 (100 + 19)
    )


@pytest.fixture
def qc_validator() -> InvoiceQCValidator:
    """Create a QC validator instance"""
    return InvoiceQCValidator()


class TestInvoiceQCResult:
    """Tests for InvoiceQCResult dataclass"""

    def test_to_dict_valid(self):
        """Test to_dict for a valid invoice"""
        result = InvoiceQCResult(
            invoice_id="INV-001",
            is_valid=True,
            errors=[],
            warnings=[],
        )
        d = result.to_dict()
        assert d["invoice_id"] == "INV-001"
        assert d["is_valid"] is True
        assert d["errors"] == []
        assert "warnings" not in d  # Empty warnings should be omitted

    def test_to_dict_invalid(self):
        """Test to_dict for an invalid invoice"""
        result = InvoiceQCResult(
            invoice_id="INV-002",
            is_valid=False,
            errors=["missing_field: buyer_name", "business_rule_failed: tax_calculation_incorrect"],
            warnings=["anomaly_detected: suspiciously_high_total"],
        )
        d = result.to_dict()
        assert d["invoice_id"] == "INV-002"
        assert d["is_valid"] is False
        assert len(d["errors"]) == 2
        assert d["warnings"] == ["anomaly_detected: suspiciously_high_total"]

    def test_to_detailed_dict(self):
        """Test to_detailed_dict includes rule results"""
        result = InvoiceQCResult(
            invoice_id="INV-001",
            is_valid=True,
            errors=[],
            warnings=[],
            rule_results=[{"rule_id": "COMP-001", "passed": True}],
        )
        d = result.to_detailed_dict()
        assert "rule_results" in d
        assert len(d["rule_results"]) == 1


class TestValidationSummary:
    """Tests for ValidationSummary dataclass"""

    def test_to_dict(self):
        """Test summary to_dict output"""
        summary = ValidationSummary(
            total_invoices=10,
            valid_invoices=7,
            invalid_invoices=3,
            error_counts={
                "missing_field: buyer_name": 2,
                "business_rule_failed: tax_calculation_incorrect": 1,
            },
            warning_counts={"anomaly_detected: suspiciously_high_total": 1},
        )
        d = summary.to_dict()
        assert d["total_invoices"] == 10
        assert d["valid_invoices"] == 7
        assert d["invalid_invoices"] == 3
        assert d["validity_rate"] == "70.0%"
        assert "validation_timestamp" in d

    def test_validity_rate_zero_invoices(self):
        """Test validity rate when no invoices"""
        summary = ValidationSummary(
            total_invoices=0,
            valid_invoices=0,
            invalid_invoices=0,
        )
        d = summary.to_dict()
        assert d["validity_rate"] == "N/A"


class TestInvoiceQCValidator:
    """Tests for InvoiceQCValidator class"""

    def test_validate_single_valid_invoice(self, qc_validator, valid_invoice):
        """Test validating a single valid invoice"""
        result = qc_validator.validate_invoice(valid_invoice)
        assert result.invoice_id == "INV-001"
        assert result.is_valid is True
        assert len(result.errors) == 0

    def test_validate_single_invalid_invoice(self, qc_validator, invalid_invoice_missing_buyer):
        """Test validating an invoice with missing buyer name"""
        result = qc_validator.validate_invoice(invalid_invoice_missing_buyer)
        assert result.invoice_id == "INV-002"
        assert result.is_valid is False
        assert "missing_field: buyer_name" in result.errors

    def test_validate_batch(self, qc_validator, valid_invoice, invalid_invoice_missing_buyer):
        """Test batch validation of multiple invoices"""
        batch_result = qc_validator.validate_batch([valid_invoice, invalid_invoice_missing_buyer])

        assert isinstance(batch_result, BatchQCResult)
        assert len(batch_result.results) == 2

        # Check summary
        summary = batch_result.summary
        assert summary.total_invoices == 2
        assert summary.valid_invoices == 1
        assert summary.invalid_invoices == 1

    def test_validate_batch_empty(self, qc_validator):
        """Test batch validation with empty list"""
        batch_result = qc_validator.validate_batch([])

        assert batch_result.summary.total_invoices == 0
        assert batch_result.summary.valid_invoices == 0
        assert batch_result.summary.invalid_invoices == 0

    def test_error_counts_aggregation(self, qc_validator, invalid_invoice_missing_buyer):
        """Test that error counts are properly aggregated"""
        # Create two invoices with the same error
        invoice2 = Invoice(
            invoice_number="INV-004",
            invoice_date=date(2024, 1, 18),
            seller=Party(name="Test Seller GmbH", address=Address()),
            buyer=Party(name="", address=Address()),  # Also missing buyer
            currency="EUR",
            net_total=Decimal("300.00"),
            tax_rate=Decimal("19.00"),
            tax_amount=Decimal("57.00"),
            gross_total=Decimal("357.00"),
        )

        batch_result = qc_validator.validate_batch([invalid_invoice_missing_buyer, invoice2])

        # Both should have the same error
        assert batch_result.summary.error_counts.get("missing_field: buyer_name", 0) == 2

    def test_tax_calculation_error(self, qc_validator, invalid_invoice_tax_mismatch):
        """Test detection of tax calculation errors"""
        result = qc_validator.validate_invoice(invalid_invoice_tax_mismatch)
        assert result.is_valid is False
        # Should have business rule failure for tax calculation
        tax_errors = [e for e in result.errors if "tax" in e.lower()]
        assert len(tax_errors) > 0

    def test_batch_to_dict(self, qc_validator, valid_invoice, invalid_invoice_missing_buyer):
        """Test that batch result can be serialized to dict"""
        batch_result = qc_validator.validate_batch([valid_invoice, invalid_invoice_missing_buyer])
        d = batch_result.to_dict()

        assert "results" in d
        assert "summary" in d
        assert len(d["results"]) == 2
        assert d["summary"]["total_invoices"] == 2

    def test_batch_to_dict_with_details(self, qc_validator, valid_invoice):
        """Test that batch result includes details when requested"""
        batch_result = qc_validator.validate_batch([valid_invoice])
        d = batch_result.to_dict(include_details=True)

        assert "rule_results" in d["results"][0]


class TestValidateFromDicts:
    """Tests for validate_from_dicts convenience method"""

    def test_validate_from_valid_dicts(self, qc_validator):
        """Test validation from dict representation of invoices"""
        invoice_dicts = [
            {
                "invoice_number": "INV-100",
                "invoice_date": "2024-01-20",
                "seller": {"name": "Dict Seller", "address": None},
                "buyer": {"name": "Dict Buyer", "address": None},
                "currency": "EUR",
                "net_total": 500.0,
                "tax_rate": 19.0,
                "tax_amount": 95.0,
                "gross_total": 595.0,
            }
        ]

        result = qc_validator.validate_from_dicts(invoice_dicts)
        assert result.summary.total_invoices == 1

    def test_validate_from_invalid_dicts(self, qc_validator):
        """Test validation handles invalid dict structure"""
        invoice_dicts = [
            {
                # Missing required fields
                "invoice_number": "INV-BAD",
            }
        ]

        result = qc_validator.validate_from_dicts(invoice_dicts)
        assert result.summary.total_invoices == 1
        assert result.summary.invalid_invoices == 1
        # Should have missing field errors (not parse_error since we extract individual field errors)
        assert len(result.results[0].errors) > 0
        assert any("missing_field" in str(e) for e in result.results[0].errors)


class TestErrorMessageFormat:
    """Tests for error message formatting (tied to README documentation)"""

    def test_completeness_error_format(self, qc_validator, invalid_invoice_missing_buyer):
        """Test that completeness errors use 'missing_field:' prefix"""
        result = qc_validator.validate_invoice(invalid_invoice_missing_buyer)
        completeness_errors = [e for e in result.errors if e.startswith("missing_field:")]
        assert len(completeness_errors) > 0
        assert "missing_field: buyer_name" in result.errors

    def test_business_rule_error_format(self, qc_validator, invalid_invoice_tax_mismatch):
        """Test that business rule errors use 'business_rule_failed:' prefix"""
        result = qc_validator.validate_invoice(invalid_invoice_tax_mismatch)
        business_errors = [e for e in result.errors if e.startswith("business_rule_failed:")]
        assert len(business_errors) > 0
