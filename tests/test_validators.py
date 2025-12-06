"""Tests for validation rules"""

from datetime import date
from decimal import Decimal

import pytest

from src.schemas.address import Address
from src.schemas.currency import Currency
from src.schemas.invoice import Invoice
from src.schemas.line_item import LineItem
from src.schemas.party import Party
from src.validators import InvoiceValidator


@pytest.fixture
def sample_invoice():
    """Create a sample valid invoice for testing"""
    seller_address = Address(city="Berlin", country="Deutschland")
    buyer_address = Address(city="Munich", country="Deutschland")
    seller = Party(name="Seller Corp", address=seller_address)
    buyer = Party(name="Buyer Corp", address=buyer_address)

    line_item = LineItem(
        position=1,
        description="Test Item",
        quantity=Decimal("10.00"),
        unit="kg",
        unit_price=Decimal("5.00"),
        line_total=Decimal("50.00"),
    )

    return Invoice(
        invoice_number="INV-001",
        invoice_date=date(2024, 1, 1),
        seller=seller,
        buyer=buyer,
        currency=Currency.EUR,
        net_total=Decimal("50.00"),
        tax_amount=Decimal("9.50"),
        gross_total=Decimal("59.50"),
        line_items=[line_item],
    )


def test_validator_initialization():
    """Test that validator initializes with default rules"""
    validator = InvoiceValidator()
    assert len(validator.rules) > 0
    rules_summary = validator.get_rules_summary()
    assert len(rules_summary) > 0
    assert all("id" in rule for rule in rules_summary)


def test_valid_invoice_passes_validation(sample_invoice):
    """Test that a valid invoice passes all validations"""
    validator = InvoiceValidator()
    is_valid, errors, warnings = validator.validate_all(sample_invoice)

    # Should have no errors for a valid invoice
    assert is_valid is True
    assert len(errors) == 0


def test_missing_invoice_number_fails(sample_invoice):
    """Test that missing invoice number fails validation"""
    sample_invoice.invoice_number = ""
    validator = InvoiceValidator()
    is_valid, errors, warnings = validator.validate_all(sample_invoice)

    assert is_valid is False
    assert len(errors) > 0
    assert any("invoice_number" in str(error) for error in errors)


def test_negative_totals_fail(sample_invoice):
    """Test that negative totals fail validation"""
    sample_invoice.net_total = Decimal("-100.00")
    validator = InvoiceValidator()
    is_valid, errors, warnings = validator.validate_all(sample_invoice)

    assert is_valid is False
    assert any("negative" in str(error).lower() for error in errors)
