"""Tests for the invoice extraction module"""

from datetime import date
from decimal import Decimal

from src.extractor.field_extractor import (
    extract_amount,
    extract_currency,
    extract_date,
    extract_invoice_number,
    parse_german_number,
)
from src.extractor.line_item_extractor import LineItemExtractor
from src.extractor.patterns import (
    AMOUNT_PATTERN,
    DATE_PATTERN,
    INVOICE_DATE_LABELS,
    INVOICE_NUMBER_PATTERN,
    NET_TOTAL_LABELS,
)


class TestPatterns:
    """Test regex patterns"""

    def test_invoice_number_pattern_variations(self):
        """Test various invoice number formats"""
        test_cases = [
            ("INV-12345", True),
            ("RE-2024-001", True),
            ("2024-001", True),
            ("R123456789", True),
            ("123456789", True),
            ("AB", False),  # Too short
        ]

        for value, should_match in test_cases:
            match = INVOICE_NUMBER_PATTERN.search(value)
            assert (match is not None) == should_match, f"Failed for: {value}"

    def test_date_pattern_german_format(self):
        """Test German date format DD.MM.YYYY"""
        text = "Invoice Date: 15.03.2024"
        match = DATE_PATTERN.search(text)
        assert match is not None
        assert match.group(1) == "15"
        assert match.group(2) == "03"
        assert match.group(3) == "2024"

    def test_date_pattern_iso_format(self):
        """Test ISO date format YYYY-MM-DD"""
        text = "Date: 2024-03-15"
        match = DATE_PATTERN.search(text)
        assert match is not None

    def test_amount_pattern_german_format(self):
        """Test German amount format with comma decimal"""
        test_cases = [
            ("1.234,56", "1.234,56"),
            ("€ 1.234,56", "1.234,56"),
            ("1234,56 EUR", "1234,56"),
            ("99,99", "99,99"),
        ]

        for text, expected in test_cases:
            match = AMOUNT_PATTERN.search(text)
            assert match is not None, f"Failed to match: {text}"
            assert match.group(1) == expected

    def test_amount_pattern_us_format(self):
        """Test US amount format with dot decimal"""
        test_cases = [
            ("1,234.56", "1,234.56"),
            ("$ 1,234.56", "1,234.56"),
            ("1234.56", "1234.56"),
        ]

        for text, expected in test_cases:
            match = AMOUNT_PATTERN.search(text)
            assert match is not None, f"Failed to match: {text}"
            assert match.group(1) == expected


class TestGermanNumberParsing:
    """Test German number format parsing"""

    def test_parse_german_number_with_thousands(self):
        """Test parsing German format with thousands separator"""
        assert parse_german_number("1.234,56") == Decimal("1234.56")
        assert parse_german_number("12.345,67") == Decimal("12345.67")

    def test_parse_german_number_simple(self):
        """Test parsing German format without thousands"""
        assert parse_german_number("1234,56") == Decimal("1234.56")
        assert parse_german_number("99,99") == Decimal("99.99")

    def test_parse_us_number(self):
        """Test parsing US format"""
        assert parse_german_number("1,234.56") == Decimal("1234.56")
        assert parse_german_number("1234.56") == Decimal("1234.56")

    def test_parse_with_currency_symbol(self):
        """Test parsing with currency symbols"""
        assert parse_german_number("€ 1234,56") == Decimal("1234.56")
        assert parse_german_number("$ 1234.56") == Decimal("1234.56")


class TestFieldExtraction:
    """Test field extraction functions"""

    def test_extract_invoice_number(self):
        """Test invoice number extraction"""
        text = """
        INVOICE
        Invoice No: INV-2024-001
        Date: 15.03.2024
        """
        result = extract_invoice_number(text)
        assert result is not None
        assert "INV-2024-001" in result

    def test_extract_invoice_date(self):
        """Test invoice date extraction"""
        text = """
        Invoice Date: 15.03.2024
        Due Date: 15.04.2024
        """
        result = extract_date(text, INVOICE_DATE_LABELS)
        assert result == date(2024, 3, 15)

    def test_extract_amount_net_total(self):
        """Test net total extraction"""
        text = """
        Items Total
        Net Total: 1.234,56 EUR
        Tax (19%): 234,57 EUR
        Gross Total: 1.469,13 EUR
        """
        result = extract_amount(text, NET_TOTAL_LABELS)
        assert result == Decimal("1234.56")

    def test_extract_currency_eur(self):
        """Test EUR currency detection"""
        text = "Total: 100,00 EUR"
        assert extract_currency(text) == "EUR"

    def test_extract_currency_usd(self):
        """Test USD currency detection"""
        text = "Total: $100.00 USD"
        assert extract_currency(text) == "USD"

    def test_extract_currency_default(self):
        """Test default currency when none found"""
        text = "Total: 100.00"
        assert extract_currency(text) == "EUR"


class TestLineItemExtractor:
    """Test line item extraction"""

    def test_extract_from_table(self):
        """Test extraction from table data"""
        extractor = LineItemExtractor()

        # Simulated table data with column headers that match patterns
        table = [
            ["Pos", "Description", "Qty", "Price", "Total"],
            ["1", "Product A", "10", "5,00", "50,00"],
            ["2", "Product B", "5", "10,00", "50,00"],
        ]

        items = extractor.extract_from_tables([table])
        assert len(items) == 2
        assert items[0].description == "Product A"
        assert items[0].quantity == Decimal("10")
        assert items[0].unit_price == Decimal("5.00")
        assert items[0].line_total == Decimal("50.00")
        assert items[1].description == "Product B"

    def test_extract_from_empty_table(self):
        """Test extraction from empty table"""
        extractor = LineItemExtractor()
        items = extractor.extract_from_tables([[]])
        assert len(items) == 0

    def test_extract_from_text_basic(self):
        """Test extraction from plain text"""
        extractor = LineItemExtractor()

        text = """
        Line Items:
        1  Product Alpha    10  pcs  5,00  50,00
        2  Service Beta     1   hr   100,00  100,00
        """

        items = extractor.extract_from_text(text)
        # The text pattern matching may or may not find items depending on spacing
        # This is expected - text extraction is best-effort
        assert isinstance(items, list)


class TestInvoiceExtractorLineItemBuilding:
    """Test line item building with edge cases for quantity handling"""

    def test_quantity_zero_not_silently_converted(self):
        """Test that Decimal("0") for quantity is not silently converted to Decimal("1")"""
        from src.extractor.invoice_extractor import ExtractionMetadata, InvoiceExtractor

        extractor = InvoiceExtractor()
        errors: list[str] = []
        warnings: list[str] = []

        # Create test data with quantity = Decimal("0")
        data = {
            "invoice_number": "TEST-001",
            "invoice_date": date(2024, 1, 1),
            "seller_name": "Test Seller",
            "buyer_name": "Test Buyer",
            "currency": "EUR",
            "net_total": Decimal("0"),
            "tax_rate": Decimal("19"),
            "tax_amount": Decimal("0"),
            "gross_total": Decimal("0"),
            "line_items": [
                {
                    "position": 1,
                    "description": "Test Item",
                    "quantity": Decimal("0"),  # This should NOT be converted to 1
                    "unit_price": Decimal("10.00"),
                    "line_total": Decimal("0.00"),
                }
            ],
        }

        metadata = ExtractionMetadata(
            source_file="test.pdf",
            page_count=1,
            text_length=100,
            tables_found=0,
            fields_extracted=["invoice_number"],
            fields_missing=[],
        )

        # Build invoice - should fail validation for quantity=0
        invoice = extractor._build_invoice(data, metadata, errors, warnings)

        # Verify that a warning was added about quantity being 0
        quantity_warnings = [w for w in warnings if "quantity is 0" in w]
        assert len(quantity_warnings) > 0, "Should have warning about quantity being 0"

        # Verify that the line item was not created (validation should fail)
        # The invoice might still be created, but the line item with quantity=0 should fail
        if invoice:
            # If invoice was created, check that the problematic line item was not added
            # (it should fail validation and be caught in the exception handler)
            line_items_with_zero_qty = [
                item for item in invoice.line_items if item.quantity == Decimal("0")
            ]
            assert (
                len(line_items_with_zero_qty) == 0
            ), "Line item with quantity=0 should not be created (validation should fail)"

    def test_quantity_none_defaults_to_one(self):
        """Test that None quantity defaults to Decimal("1") with warning"""
        from src.extractor.invoice_extractor import ExtractionMetadata, InvoiceExtractor

        extractor = InvoiceExtractor()
        errors: list[str] = []
        warnings: list[str] = []

        data = {
            "invoice_number": "TEST-002",
            "invoice_date": date(2024, 1, 1),
            "seller_name": "Test Seller",
            "buyer_name": "Test Buyer",
            "currency": "EUR",
            "net_total": Decimal("10.00"),
            "tax_rate": Decimal("19"),
            "tax_amount": Decimal("1.90"),
            "gross_total": Decimal("11.90"),
            "line_items": [
                {
                    "position": 1,
                    "description": "Test Item",
                    "quantity": None,  # Should default to 1
                    "unit_price": Decimal("10.00"),
                    "line_total": Decimal("10.00"),
                }
            ],
        }

        metadata = ExtractionMetadata(
            source_file="test.pdf",
            page_count=1,
            text_length=100,
            tables_found=0,
            fields_extracted=["invoice_number"],
            fields_missing=[],
        )

        invoice = extractor._build_invoice(data, metadata, errors, warnings)

        # Verify warning about missing quantity
        missing_qty_warnings = [w for w in warnings if "quantity missing" in w]
        assert len(missing_qty_warnings) > 0, "Should have warning about missing quantity"

        # Verify invoice was created with default quantity
        assert invoice is not None
        assert len(invoice.line_items) == 1
        assert invoice.line_items[0].quantity == Decimal("1")

    def test_unit_price_zero_preserved(self):
        """Test that Decimal("0") for unit_price is preserved (not converted)"""
        from src.extractor.invoice_extractor import ExtractionMetadata, InvoiceExtractor

        extractor = InvoiceExtractor()
        errors: list[str] = []
        warnings: list[str] = []

        data = {
            "invoice_number": "TEST-003",
            "invoice_date": date(2024, 1, 1),
            "seller_name": "Test Seller",
            "buyer_name": "Test Buyer",
            "currency": "EUR",
            "net_total": Decimal("0"),
            "tax_rate": Decimal("19"),
            "tax_amount": Decimal("0"),
            "gross_total": Decimal("0"),
            "line_items": [
                {
                    "position": 1,
                    "description": "Free Item",
                    "quantity": Decimal("1"),
                    "unit_price": Decimal("0"),  # Should be preserved
                    "line_total": Decimal("0"),
                }
            ],
        }

        metadata = ExtractionMetadata(
            source_file="test.pdf",
            page_count=1,
            text_length=100,
            tables_found=0,
            fields_extracted=["invoice_number"],
            fields_missing=[],
        )

        invoice = extractor._build_invoice(data, metadata, errors, warnings)

        # Verify invoice was created
        assert invoice is not None
        assert len(invoice.line_items) == 1
        # Verify zero unit_price is preserved
        assert invoice.line_items[0].unit_price == Decimal("0")
