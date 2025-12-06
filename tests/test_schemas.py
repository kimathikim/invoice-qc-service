"""Tests for invoice schemas"""

from datetime import date
from decimal import Decimal

import pytest

from src.schemas.address import Address
from src.schemas.currency import Currency
from src.schemas.invoice import Invoice
from src.schemas.line_item import LineItem
from src.schemas.party import Party


def test_address_creation():
    """Test Address schema creation"""
    addr = Address(
        street="123 Main St",
        city="Berlin",
        postal_code="10115",
        country="Deutschland",
    )
    assert addr.street == "123 Main St"
    assert addr.city == "Berlin"
    assert addr.country == "Deutschland"


def test_party_creation():
    """Test Party schema creation"""
    address = Address(city="Berlin", country="Deutschland")
    party = Party(name="Test Company", address=address)
    assert party.name == "Test Company"
    assert party.address.city == "Berlin"


def test_line_item_creation():
    """Test LineItem schema creation"""
    item = LineItem(
        position=1,
        description="Test Item",
        quantity=Decimal("10.00"),
        unit_price=Decimal("5.00"),
        line_total=Decimal("50.00"),
    )
    assert item.position == 1
    assert item.quantity == Decimal("10.00")
    assert item.unit_price == Decimal("5.00")
    assert item.line_total == Decimal("50.00")


def test_invoice_creation():
    """Test Invoice schema creation"""
    seller_address = Address(city="Berlin", country="Deutschland")
    buyer_address = Address(city="Munich", country="Deutschland")
    seller = Party(name="Seller Corp", address=seller_address)
    buyer = Party(name="Buyer Corp", address=buyer_address)

    invoice = Invoice(
        invoice_number="INV-001",
        invoice_date=date(2024, 1, 1),
        seller=seller,
        buyer=buyer,
        currency=Currency.EUR,
        net_total=Decimal("100.00"),
        tax_amount=Decimal("19.00"),
        gross_total=Decimal("119.00"),
    )

    assert invoice.invoice_number == "INV-001"
    assert invoice.net_total == Decimal("100.00")
    assert invoice.gross_total == Decimal("119.00")


def test_invoice_date_validation():
    """Test that invoice validates due_date >= invoice_date"""
    seller_address = Address(city="Berlin", country="Deutschland")
    buyer_address = Address(city="Munich", country="Deutschland")
    seller = Party(name="Seller Corp", address=seller_address)
    buyer = Party(name="Buyer Corp", address=buyer_address)

    # Valid: due_date after invoice_date
    invoice = Invoice(
        invoice_number="INV-001",
        invoice_date=date(2024, 1, 1),
        due_date=date(2024, 1, 31),
        seller=seller,
        buyer=buyer,
        currency=Currency.EUR,
        net_total=Decimal("100.00"),
        tax_amount=Decimal("19.00"),
        gross_total=Decimal("119.00"),
    )
    assert invoice.due_date == date(2024, 1, 31)

    # Invalid: due_date before invoice_date should raise error
    with pytest.raises(ValueError, match="due_date cannot be before invoice_date"):
        Invoice(
            invoice_number="INV-002",
            invoice_date=date(2024, 1, 31),
            due_date=date(2024, 1, 1),
            seller=seller,
            buyer=buyer,
            currency=Currency.EUR,
            net_total=Decimal("100.00"),
            tax_amount=Decimal("19.00"),
            gross_total=Decimal("119.00"),
        )
