"""
Field extraction module for invoice data.

This module contains functions to extract specific fields from invoice text
using regex patterns and label-based searching.
"""

import logging
import re
from datetime import date
from decimal import Decimal, InvalidOperation

from src.extractor.patterns import (
    AMOUNT_PATTERN,
    BUYER_LABELS,
    CURRENCY_INDICATORS,
    DATE_PATTERN,
    DUE_DATE_LABELS,
    GERMAN_DATE_PATTERN,
    GROSS_TOTAL_LABELS,
    IBAN_PATTERN,
    INVOICE_DATE_LABELS,
    INVOICE_NUMBER_LABELS,
    INVOICE_NUMBER_PATTERN,
    NET_TOTAL_LABELS,
    PERCENTAGE_PATTERN,
    SELLER_LABELS,
    TAX_AMOUNT_LABELS,
    TAX_RATE_LABELS,
    VAT_ID_PATTERN,
)

logger = logging.getLogger(__name__)


# UTILITY FUNCTIONS


def normalize_text(text: str) -> str:
    """Normalize text for consistent matching"""
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def find_value_after_label(
    text: str,
    labels: list[str],
    value_pattern: re.Pattern[str] | None = None,
    max_chars: int = 100,
) -> str | None:
    """
    Find a value that appears after any of the given labels.

    Args:
        text: The text to search in
        labels: List of label strings to search for
        value_pattern: Optional regex pattern to match the value
        max_chars: Maximum characters to search after the label

    Returns:
        The extracted value or None if not found
    """
    text_lower = text.lower()

    for label in labels:
        label_lower = label.lower()

        # Find the label in text
        idx = text_lower.find(label_lower)
        if idx == -1:
            continue

        # Get text after the label
        start_idx = idx + len(label)
        end_idx = min(start_idx + max_chars, len(text))
        after_label = text[start_idx:end_idx]

        # Remove common separators at the start
        after_label = re.sub(r"^[\s:;\-–—]+", "", after_label)

        if value_pattern:
            match = value_pattern.search(after_label)
            if match:
                return match.group(0).strip()
        else:
            # Return first "word" or line
            match = re.match(r"([^\n\r]+)", after_label)
            if match:
                return match.group(1).strip()

    return None


def parse_german_number(value: str) -> Decimal:
    """
    Parse a number in German format (comma as decimal separator).

    Examples:
        "1.234,56" -> 1234.56
        "1234,56" -> 1234.56
        "1,234.56" -> 1234.56 (US format)
    """
    value = value.strip()

    # Remove currency symbols
    value = re.sub(r"[€$£]", "", value).strip()

    # Determine format by looking at last separator
    if "," in value and "." in value:
        last_comma = value.rfind(",")
        last_dot = value.rfind(".")

        if last_comma > last_dot:
            # German format: 1.234,56
            value = value.replace(".", "").replace(",", ".")
        else:
            # US format: 1,234.56
            value = value.replace(",", "")
    elif "," in value:
        parts = value.split(",")
        if len(parts) == 2 and len(parts[1]) in (2, 4):
            # German decimal: 1234,56 or 16,0000 (4 decimal places for unit prices)
            value = value.replace(",", ".")
        else:
            # US thousands: 1,234
            value = value.replace(",", "")

    return Decimal(value)


# FIELD EXTRACTION FUNCTIONS
def extract_invoice_number(text: str) -> str | None:
    """
    Extract invoice number from text.

    Searches for common invoice number labels and patterns.
    """
    # First, try to find value after known labels
    value = find_value_after_label(text, INVOICE_NUMBER_LABELS, INVOICE_NUMBER_PATTERN)

    if value:
        # Clean up the value
        value = re.sub(r"[:\s]+$", "", value)
        return value

    # Fallback: search for invoice number pattern anywhere
    match = INVOICE_NUMBER_PATTERN.search(text)
    if match:
        return match.group(0)

    return None


def extract_date(text: str, labels: list[str]) -> date | None:
    """
    Extract a date from text after given labels.

    Handles multiple date formats including German format.
    """
    # Month name mappings
    month_names = {
        "jan": 1,
        "january": 1,
        "januar": 1,
        "feb": 2,
        "february": 2,
        "februar": 2,
        "mar": 3,
        "march": 3,
        "märz": 3,
        "apr": 4,
        "april": 4,
        "may": 5,
        "mai": 5,
        "jun": 6,
        "june": 6,
        "juni": 6,
        "jul": 7,
        "july": 7,
        "juli": 7,
        "aug": 8,
        "august": 8,
        "sep": 9,
        "september": 9,
        "oct": 10,
        "october": 10,
        "oktober": 10,
        "nov": 11,
        "november": 11,
        "dec": 12,
        "december": 12,
        "dezember": 12,
    }

    # Try to find date after labels
    for label in labels:
        label_lower = label.lower()
        idx = text.lower().find(label_lower)
        if idx == -1:
            continue

        # Get text after label
        search_text = text[idx : idx + 150]

        # Try German date format first
        german_match = GERMAN_DATE_PATTERN.search(search_text)
        if german_match:
            day = int(german_match.group(1))
            month_name = german_match.group(2).lower()
            year = int(german_match.group(3))
            month = month_names.get(month_name, 1)
            try:
                return date(year, month, day)
            except ValueError:
                continue

        # Try standard date patterns
        date_match = DATE_PATTERN.search(search_text)
        if date_match:
            groups = date_match.groups()

            # DD.MM.YYYY or DD/MM/YYYY format
            if groups[0] and groups[1] and groups[2]:
                day, month, year = int(groups[0]), int(groups[1]), int(groups[2])
                try:
                    return date(year, month, day)
                except ValueError:
                    pass

            # YYYY-MM-DD format
            elif groups[3] and groups[4] and groups[5]:
                year, month, day = int(groups[3]), int(groups[4]), int(groups[5])
                try:
                    return date(year, month, day)
                except ValueError:
                    pass

            # Month DD, YYYY format
            elif groups[6] and groups[7] and groups[8]:
                month_name = groups[6].lower()[:3]
                day = int(groups[7])
                year = int(groups[8])
                month = month_names.get(month_name, 1)
                try:
                    return date(year, month, day)
                except ValueError:
                    pass

    return None


def extract_invoice_date(text: str) -> date | None:
    """Extract the invoice date from text"""
    return extract_date(text, INVOICE_DATE_LABELS)


def extract_due_date(text: str) -> date | None:
    """Extract the due date from text"""
    return extract_date(text, DUE_DATE_LABELS)


def extract_amount(
    text: str, labels: list[str], exclude_labels: list[str] | None = None
) -> Decimal | None:
    """
    Extract a monetary amount from text after given labels.

    Handles German and US number formats.

    Args:
        text: The text to search in
        labels: List of labels to search for
        exclude_labels: Labels to exclude (to avoid matching wrong totals)
    """
    exclude_labels = exclude_labels or []

    for label in labels:
        label_lower = label.lower()
        idx = text.lower().find(label_lower)
        if idx == -1:
            continue

        # Check if this is part of an excluded label
        if exclude_labels:
            # Get context around the match
            context_start = max(0, idx - 20)
            context = text[context_start : idx + len(label) + 20].lower()
            skip = False
            for exclude in exclude_labels:
                if exclude.lower() in context:
                    skip = True
                    break
            if skip:
                continue

        # Get text after label (extended for EUR spacing)
        search_text = text[idx : idx + 150]

        # Find amount pattern
        match = AMOUNT_PATTERN.search(search_text)
        if match:
            try:
                return parse_german_number(match.group(1))
            except (InvalidOperation, ValueError):
                continue

    return None


def extract_net_total(text: str) -> Decimal | None:
    """Extract the net total (before tax) from text"""
    # Exclude gross total labels to avoid matching "Gesamtwert inkl. MwSt."
    exclude = ["inkl. MwSt", "inkl MwSt", "incl. VAT", "including"]

    # For German invoices with "Gesamtwert" format, need special handling
    # Look for "Gesamtwert" that's NOT followed by "inkl"
    # Amount can be: 64,00 or 1.080,00 (with thousands separator)
    gesamtwert_pattern = re.compile(r"Gesamtwert\s+(?!inkl).*?EUR\s+([\d.]+,\d{2})", re.IGNORECASE)
    match = gesamtwert_pattern.search(text)
    if match:
        try:
            return parse_german_number(match.group(1))
        except (InvalidOperation, ValueError):
            pass

    return extract_amount(text, NET_TOTAL_LABELS, exclude_labels=exclude)


def extract_tax_amount(text: str) -> Decimal | None:
    """Extract the tax/VAT amount from text"""
    # For German invoices, look for "MwSt. X%" followed by "EUR amount"
    # Pattern: "MwSt. 19,00%          EUR                    12,16" or "205,20"
    # Amount can have thousands separator: 1.234,56
    mwst_pattern = re.compile(r"MwSt\.?\s*\d+[.,]?\d*\s*%\s+EUR\s+([\d.]+,\d{2})", re.IGNORECASE)
    match = mwst_pattern.search(text)
    if match:
        try:
            return parse_german_number(match.group(1))
        except (InvalidOperation, ValueError):
            pass

    return extract_amount(text, TAX_AMOUNT_LABELS)


def extract_gross_total(text: str) -> Decimal | None:
    """Extract the gross total (including tax) from text"""
    # For German invoices, look for "Gesamtwert inkl. MwSt." pattern
    # Amount can have thousands separator: 1.285,20
    inkl_pattern = re.compile(
        r"(?:Gesamtwert\s+)?inkl\.?\s*MwSt\.?\s+EUR\s+([\d.]+,\d{2})", re.IGNORECASE
    )
    match = inkl_pattern.search(text)
    if match:
        try:
            return parse_german_number(match.group(1))
        except (InvalidOperation, ValueError):
            pass

    return extract_amount(text, GROSS_TOTAL_LABELS)


def extract_tax_rate(text: str) -> Decimal | None:
    """
    Extract the tax rate percentage from text.

    Returns the rate as a decimal (e.g., 19.00 for 19%)
    """
    for label in TAX_RATE_LABELS:
        label_lower = label.lower()
        idx = text.lower().find(label_lower)
        if idx == -1:
            continue

        search_text = text[idx : idx + 50]
        match = PERCENTAGE_PATTERN.search(search_text)
        if match:
            try:
                return parse_german_number(match.group(1))
            except (InvalidOperation, ValueError):
                continue

    # Fallback: look for common tax rates in context
    tax_context_pattern = re.compile(r"(?:MwSt|VAT|USt)[.\s]*(\d+(?:[.,]\d+)?)\s*%", re.IGNORECASE)
    match = tax_context_pattern.search(text)
    if match:
        try:
            return parse_german_number(match.group(1))
        except (InvalidOperation, ValueError):
            pass

    return None


def extract_currency(text: str) -> str:
    """
    Detect the currency from text.

    Returns currency code (EUR, USD, etc.) or EUR as default.
    """
    text_upper = text.upper()

    for currency_code, indicators in CURRENCY_INDICATORS.items():
        for indicator in indicators:
            if indicator.upper() in text_upper:
                return currency_code

    return "EUR"  # Default to EUR for German invoices


def extract_party_name(text: str, labels: list[str], is_header: bool = False) -> str | None:
    """
    Extract a party name (seller or buyer) from text.

    Args:
        text: The text to search
        labels: Labels to look for (e.g., SELLER_LABELS, BUYER_LABELS)
        is_header: If True, the name might be at the top of the document
    """
    for label in labels:
        label_lower = label.lower()
        idx = text.lower().find(label_lower)
        if idx == -1:
            continue

        # Get lines after the label
        start_idx = idx + len(label)
        after_label = text[start_idx : start_idx + 200]

        # Remove separators
        after_label = re.sub(r"^[\s:;\-–—]+", "", after_label)

        # Get the first non-empty line
        lines = after_label.split("\n")
        for line in lines:
            line = line.strip()
            if line and len(line) > 2:
                # Clean up common suffixes
                line = re.sub(r"\s*(GmbH|AG|Ltd|LLC|Inc|Co\.|KG|OHG|e\.K\.)?\s*$", r" \1", line)
                return line.strip()

    return None


def extract_seller_name(text: str) -> str | None:
    """Extract the seller/vendor name from text"""
    # For German B2B documents, look for company with address pattern
    # Pattern: "CompanyName" followed by street/city or common suffixes

    # First try: Company name with legal form suffix
    company_pattern = re.compile(
        r"([A-Z][A-Za-zäöüÄÖÜß\s&\-]+(?:GmbH|AG|Ltd|LLC|Inc|Co\.|KG|OHG|e\.K\.|Corporation))",
        re.MULTILINE,
    )
    matches = company_pattern.findall(text[:1500])  # Search in first part
    if matches:
        # Return first company-like match that's not obviously the buyer
        for match in matches:
            name = match.strip()
            if len(name) > 3 and "Pos." not in name and "Artikelbeschreibung" not in name:
                return name

    # Try label-based search as fallback
    name = extract_party_name(text, SELLER_LABELS)

    return name


def extract_buyer_name(text: str) -> str | None:
    """Extract the buyer/customer name from text"""
    # First try: Look for "Kundenanschrift" label
    kundenanschrift_idx = text.lower().find("kundenanschrift")
    if kundenanschrift_idx != -1:
        # Get text after this label
        after = text[kundenanschrift_idx + 15 : kundenanschrift_idx + 300]
        lines = after.strip().split("\n")
        for line in lines:
            line = line.strip()
            # Skip empty lines and look for company name
            if line and len(line) > 5 and not line.startswith("Pos"):
                # Clean up
                line = re.sub(r"^\s*[·\-:]+\s*", "", line)
                if line:
                    return line

    # Try "Bitte liefern Sie an:" for delivery address (often same as buyer)
    liefern_idx = text.lower().find("bitte liefern sie an")
    if liefern_idx != -1:
        after = text[liefern_idx + 20 : liefern_idx + 300]
        lines = after.strip().split("\n")
        for line in lines:
            line = line.strip()
            if line and len(line) > 3:
                # Skip labels
                if ":" in line:
                    continue
                # Skip "Zentraleinkauf" (department name)
                if line.lower() in ["zentraleinkauf", "einkauf"]:
                    continue
                return line

    return extract_party_name(text, BUYER_LABELS)


def extract_vat_id(text: str) -> str | None:
    """Extract VAT ID from text"""
    match = VAT_ID_PATTERN.search(text)
    if match:
        return match.group(0).replace(" ", "")
    return None


def extract_iban(text: str) -> str | None:
    """Extract IBAN from text"""
    match = IBAN_PATTERN.search(text)
    if match:
        return match.group(0).replace(" ", "")
    return None
