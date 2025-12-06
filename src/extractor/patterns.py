"""
Extraction patterns and label configurations for invoice field extraction.

This module defines regex patterns and label variations for finding
invoice fields in extracted PDF text.
"""

import re
from dataclasses import dataclass
from re import Pattern


@dataclass
class FieldPattern:
    """Configuration for extracting a specific field"""

    name: str
    labels: list[str]  # Text labels to search for (e.g., "Invoice No", "Invoice Number")
    pattern: Pattern[str]  # Regex pattern to capture the value
    required: bool = False


# =============================================================================
# DATE PATTERNS
# =============================================================================

# Common date formats: DD.MM.YYYY, DD/MM/YYYY, YYYY-MM-DD, DD-MM-YYYY, Month DD, YYYY
DATE_PATTERN = re.compile(
    r"""
    (?:
        (\d{1,2})[./\-](\d{1,2})[./\-](\d{4})  |  # DD.MM.YYYY or DD/MM/YYYY or DD-MM-YYYY
        (\d{4})[./\-](\d{1,2})[./\-](\d{1,2})  |  # YYYY-MM-DD or YYYY.MM.DD
        (Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|
         Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)
        \s+(\d{1,2}),?\s+(\d{4})                  # Month DD, YYYY
    )
    """,
    re.VERBOSE | re.IGNORECASE,
)

# German date format: 10. Januar 2024
GERMAN_DATE_PATTERN = re.compile(
    r"(\d{1,2})\.\s*(Januar|Februar|März|April|Mai|Juni|Juli|August|"
    r"September|Oktober|November|Dezember)\s+(\d{4})",
    re.IGNORECASE,
)

# =============================================================================
# MONETARY PATTERNS
# =============================================================================

# Amount patterns: 1,234.56 or 1.234,56 (German) or 1234.56
AMOUNT_PATTERN = re.compile(
    r"""
    (?:€|EUR|USD|\$|CHF)?\s*             # Optional currency symbol
    (
        -?[\d]{1,3}(?:[.,]\d{3})*[.,]\d{2}  |  # With thousands separator: 1,234.56 or 1.234,56
        -?[\d]+[.,]\d{2}                       # Simple decimal: 1234.56 or 1234,56
    )
    \s*(?:€|EUR|USD|\$|CHF)?              # Optional trailing currency
    """,
    re.VERBOSE,
)

# Percentage pattern: 19%, 19.00%, 7,5%
PERCENTAGE_PATTERN = re.compile(r"(\d+(?:[.,]\d+)?)\s*%")

# =============================================================================
# IDENTIFIER PATTERNS
# =============================================================================

# Invoice number patterns (various formats)
INVOICE_NUMBER_PATTERN = re.compile(
    r"""
    (?:
        [A-Z]{2,4}[-/]?\d{4,}[-/]?\d*  |  # INV-12345, RE-2024-001
        \d{4,}[-/]\d+[-/]?\d*          |  # 2024-001, 12345-67
        [A-Z]{1,3}\d{6,}               |  # R123456789
        \d{6,}                             # 123456789
    )
    """,
    re.VERBOSE,
)

# VAT/Tax ID patterns
VAT_ID_PATTERN = re.compile(
    r"""
    (?:
        DE\s?\d{9}                      |  # German VAT: DE123456789
        ATU\s?\d{8}                     |  # Austrian VAT: ATU12345678
        CHE[-.]?\d{3}[-.]?\d{3}[-.]?\d{3}  |  # Swiss UID: CHE-123.456.789
        [A-Z]{2}\d{8,12}                   # Generic EU VAT
    )
    """,
    re.VERBOSE,
)

# IBAN pattern
IBAN_PATTERN = re.compile(r"[A-Z]{2}\d{2}\s?(?:\d{4}\s?){4,7}\d{0,2}")

# =============================================================================
# FIELD LABEL CONFIGURATIONS
# =============================================================================

INVOICE_NUMBER_LABELS = [
    "Invoice No",
    "Invoice Number",
    "Invoice #",
    "Invoice-No",
    "Inv No",
    "Inv.",
    "Rechnungsnummer",
    "Rechnung Nr",
    "Rechnung-Nr",
    "Re-Nr",
    "Beleg-Nr",
    "Belegnummer",
    "Document No",
    "Doc No",
    "Reference",
    "Ref No",
    "Order No",
    "Bestellnummer",
]

INVOICE_DATE_LABELS = [
    "Invoice Date",
    "Date",
    "Inv Date",
    "Rechnungsdatum",
    "Datum",
    "Belegdatum",
    "Document Date",
    "Issue Date",
    "Issued",
    "Ausstellungsdatum",
    "vom",  # German "Bestellung ... vom 22.05.2024"
    "Bestelldatum",
]

DUE_DATE_LABELS = [
    "Due Date",
    "Payment Due",
    "Due",
    "Fällig",
    "Fälligkeitsdatum",
    "Zahlbar bis",
    "Zahlungsziel",
    "Pay by",
    "Payment Date",
]

SELLER_LABELS = [
    "From",
    "Seller",
    "Vendor",
    "Supplier",
    "Absender",
    "Lieferant",
    "Verkäufer",
    "Von",
    "Rechnungssteller",
    "Ihre Faxnummer",  # Seller contact info
]

BUYER_LABELS = [
    "To",
    "Buyer",
    "Customer",
    "Bill To",
    "Ship To",
    "Empfänger",
    "Kunde",
    "Käufer",
    "An",
    "Rechnungsempfänger",
    "Kundenanschrift", 
    "Bitte liefern Sie an", 
]

NET_TOTAL_LABELS = [
    "Net Total",
    "Net Amount",
    "Subtotal",
    "Sub Total",
    "Sub-Total",
    "Netto",
    "Nettobetrag",
    "Zwischensumme",
    "Amount",
    "Total excl",
    "Total (excl",
    "Warenwert",
    "Gesamtwert", 
    "Bestellwert", 
]

TAX_AMOUNT_LABELS = [
    "Tax",
    "VAT",
    "VAT Amount",
    "Tax Amount",
    "MwSt",
    "Mehrwertsteuer",
    "USt",
    "Umsatzsteuer",
    "Sales Tax",
    "GST",
]

GROSS_TOTAL_LABELS = [
    "Total",
    "Grand Total",
    "Gross Total",
    "Amount Due",
    "Invoice Total",
    "Balance Due",
    "Gesamtbetrag",
    "Brutto",
    "Endbetrag",
    "Rechnungsbetrag",
    "Total incl",
    "Total (incl",
    "Summe",
    "Gesamt",
    "Gesamtwert inkl", 
    "inkl. MwSt",
]

TAX_RATE_LABELS = [
    "Tax Rate",
    "VAT Rate",
    "VAT %",
    "MwSt %",
    "MwSt.-Satz",
    "Steuersatz",
    "Tax %",
]

CURRENCY_LABELS = [
    "Currency",
    "Währung",
]

# Currency detection from text
CURRENCY_INDICATORS = {
    "EUR": ["EUR", "€", "Euro", "EURO"],
    "USD": ["USD", "$", "US Dollar", "US$"],
    "GBP": ["GBP", "£", "British Pound", "Pound Sterling"],
    "CHF": ["CHF", "Swiss Franc", "Schweizer Franken"],
}

# LINE ITEM PATTERNS

# Common line item table headers
LINE_ITEM_HEADERS = [
    "Description",
    "Item",
    "Product",
    "Service",
    "Artikel",
    "Bezeichnung",
    "Beschreibung",
    "Pos",
    "Position",
    "Qty",
    "Quantity",
    "Menge",
    "Anzahl",
    "Unit",
    "Unit Price",
    "Price",
    "Einzelpreis",
    "Preis",
    "Amount",
    "Total",
    "Betrag",
    "Summe",
]

# Pattern to match a line item row (position, description, quantity, unit, price, total)
LINE_ITEM_ROW_PATTERN = re.compile(
    r"""
    ^\s*
    (\d+)?\s*                              # Position number (optional)
    (.+?)\s+                               # Description
    (\d+(?:[.,]\d+)?)\s*                   # Quantity
    ([A-Za-z]+)?\s*                        # Unit (optional, e.g., Stk, pcs, kg)
    (\d+(?:[.,]\d{2})?)\s*                 # Unit price
    (\d+(?:[.,]\d{2})?)                    # Line total
    \s*$
    """,
    re.VERBOSE | re.MULTILINE,
)
