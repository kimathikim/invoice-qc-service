"""
Line item extraction module.

Extracts line items from invoice tables and text.
"""

import logging
import re
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation

from src.extractor.field_extractor import parse_german_number

logger = logging.getLogger(__name__)


@dataclass
class RawLineItem:
    """Raw extracted line item before validation"""

    position: int | None
    description: str
    quantity: Decimal | None
    unit_price: Decimal | None
    line_total: Decimal | None
    article_number: str | None = None
    material_number: str | None = None
    cost_center: str | None = None


class LineItemExtractor:
    """
    Extracts line items from invoice text and tables.

    Supports:
    - German B2B purchase order format (multi-line items)
    - Table-based extraction (structured tables in PDF)
    - Text-based extraction (line-by-line parsing)
    """

    # Common column header patterns
    HEADER_PATTERNS = {
        "position": re.compile(r"^(pos|position|#|nr|no\.?|nummer)$", re.IGNORECASE),
        "article": re.compile(r"^(art|article|artikel|sku|item\s*no|part\s*no)\.?$", re.IGNORECASE),
        "description": re.compile(
            r"^(description|desc|bezeichnung|artikel|item|product|service|leistung|text)\.?$",
            re.IGNORECASE,
        ),
        "quantity": re.compile(r"^(qty|quantity|menge|anzahl|anz)\.?$", re.IGNORECASE),
        "unit_price": re.compile(
            r"^(unit\s*price|price|einzelpreis|ep|preis|rate|unit\s*cost)\.?$", re.IGNORECASE
        ),
        "total": re.compile(
            r"^(total|amount|betrag|summe|line\s*total|gesamt|netto|bestellwert)\.?$", re.IGNORECASE
        ),
    }

    def __init__(self) -> None:
        self.column_mapping: dict[str, int] = {}

    def extract_from_tables(self, tables: list[list[list[str | None]]]) -> list[RawLineItem]:
        """
        Extract line items from PDF tables.

        Args:
            tables: List of tables, each table is a list of rows,
                   each row is a list of cell values

        Returns:
            List of extracted line items
        """
        line_items: list[RawLineItem] = []

        for table in tables:
            if not table or len(table) < 2:
                continue

            # Try to identify the header row
            header_row_idx = self._find_header_row(table)
            if header_row_idx == -1:
                continue

            # Map columns
            self.column_mapping = self._map_columns(table[header_row_idx])
            if not self.column_mapping:
                continue

            # Extract data rows
            for row_idx in range(header_row_idx + 1, len(table)):
                row = table[row_idx]
                item = self._extract_row(row, row_idx - header_row_idx)
                if item and item.description:
                    line_items.append(item)

        return line_items

    def extract_from_text(self, text: str) -> list[RawLineItem]:
        """
        Extract line items from plain text using pattern matching.

        Handles German B2B invoice format where items span multiple lines:
        - Main line: "1  Description  4 VE  1 VE=20 Stück  64,00"
        - Sub-line: "Lief.Art.Nr: 000253655G"
        - Sub-line: "Interne Mat.Nr: 49115  16,0000  pro 1 VE"
        - Sub-line: "Kostenstelle: 20457"
        """
        line_items: list[RawLineItem] = []
        lines = text.split("\n")

        # Pattern for German B2B main line:
        # Position  Description  Qty VE  Conversion  LineTotal
        german_main_pattern = re.compile(
            r"^\s*(\d{1,3})\s+"  # Position
            r"(.+?)\s+"  # Description
            r"(\d+)\s*VE\s+"  # Quantity + VE
            r".*?"  # Conversion info (optional)
            r"([\d.,]+)\s*$",  # Line total at end
            re.IGNORECASE,
        )

        # Pattern for unit price in sub-line: "16,0000    pro 1 VE"
        price_pattern = re.compile(r"(\d+[.,]\d{4})\s+pro\s+1\s*VE", re.IGNORECASE)

        # Pattern for article number: "Lief.Art.Nr: 000253655G"
        article_pattern = re.compile(r"Lief\.?Art\.?Nr[.:]\s*(\S+)", re.IGNORECASE)

        # Pattern for material number: "Interne Mat.Nr: 49115"
        material_pattern = re.compile(r"Interne?\s*Mat\.?Nr[.:]\s*(\d+)", re.IGNORECASE)

        # Pattern for cost center: "Kostenstelle: 20457"
        cost_center_pattern = re.compile(r"Kostenstelle[.:]\s*(\d+)", re.IGNORECASE)

        i = 0
        while i < len(lines):
            line = lines[i]
            main_match = german_main_pattern.match(line)

            if main_match:
                position = int(main_match.group(1))
                description = main_match.group(2).strip()
                quantity = Decimal(main_match.group(3))
                line_total = parse_german_number(main_match.group(4))

                # Look ahead in next few lines for additional info
                unit_price = None
                article_number = None
                material_number = None
                cost_center = None

                # Check next 4 lines for sub-item details
                for j in range(1, 5):
                    if i + j >= len(lines):
                        break
                    sub_line = lines[i + j]

                    # Stop if we hit another main line
                    if german_main_pattern.match(sub_line):
                        break

                    # Look for unit price
                    price_match = price_pattern.search(sub_line)
                    if price_match and unit_price is None:
                        unit_price = parse_german_number(price_match.group(1))

                    # Look for article number
                    article_match = article_pattern.search(sub_line)
                    if article_match and article_number is None:
                        article_number = article_match.group(1)

                    # Look for material number
                    material_match = material_pattern.search(sub_line)
                    if material_match and material_number is None:
                        material_number = material_match.group(1)

                    # Look for cost center
                    cost_center_match = cost_center_pattern.search(sub_line)
                    if cost_center_match and cost_center is None:
                        cost_center = cost_center_match.group(1)

                # If we couldn't find unit price, calculate it from line_total / quantity
                if unit_price is None and quantity and quantity > 0:
                    unit_price = line_total / quantity

                # Clean up description (remove extra whitespace)
                description = re.sub(r"\s+", " ", description).strip()

                line_items.append(
                    RawLineItem(
                        position=position,
                        description=description,
                        quantity=quantity,
                        unit_price=unit_price,
                        line_total=line_total,
                        article_number=article_number,
                        material_number=material_number,
                        cost_center=cost_center,
                    )
                )

            i += 1

        # If no items found with German pattern, try simpler patterns
        if not line_items:
            line_items = self._extract_simple_format(text)

        return line_items

    def _extract_simple_format(self, text: str) -> list[RawLineItem]:
        """Fallback extraction for simpler line item formats"""
        line_items: list[RawLineItem] = []

        # Pattern for typical line item format:
        # [Position] Description Quantity UnitPrice Total
        line_pattern = re.compile(
            r"""
            ^\s*
            (?:(\d{1,3})[\.\s]+)?                    # Position (optional)
            (.+?)\s{2,}                              # Description (followed by multiple spaces)
            (\d+(?:[.,]\d+)?)\s*                     # Quantity
            (\d+(?:[.,]\d{2})?)\s+                   # Unit price
            (\d+(?:[.,]\d{2})?)                      # Line total
            \s*$
            """,
            re.VERBOSE | re.MULTILINE,
        )

        for match in line_pattern.finditer(text):
            try:
                position = int(match.group(1)) if match.group(1) else None
                description = match.group(2).strip()
                quantity = parse_german_number(match.group(3))
                unit_price = parse_german_number(match.group(4))
                line_total = parse_german_number(match.group(5))

                if description and len(description) > 2:
                    line_items.append(
                        RawLineItem(
                            position=position,
                            description=description,
                            quantity=quantity,
                            unit_price=unit_price,
                            line_total=line_total,
                        )
                    )
            except (InvalidOperation, ValueError) as e:
                logger.debug(f"Failed to parse line item: {e}")
                continue

        return line_items

    def _find_header_row(self, table: list[list[str | None]]) -> int:
        """Find the row index that contains column headers"""
        for idx, row in enumerate(table):
            # Count how many cells match header patterns
            header_matches = 0
            for cell in row:
                if cell:
                    cell_clean = cell.strip()
                    for pattern in self.HEADER_PATTERNS.values():
                        if pattern.match(cell_clean):
                            header_matches += 1
                            break

            # If at least 2 header matches, this is likely the header row
            if header_matches >= 2:
                return idx

        return -1

    def _map_columns(self, header_row: list[str | None]) -> dict[str, int]:
        """Map column names to their indices"""
        mapping: dict[str, int] = {}

        for idx, cell in enumerate(header_row):
            if not cell:
                continue

            cell_clean = cell.strip()
            for field_name, pattern in self.HEADER_PATTERNS.items():
                if pattern.match(cell_clean):
                    mapping[field_name] = idx
                    break

        return mapping

    def _extract_row(self, row: list[str | None], position_fallback: int) -> RawLineItem | None:
        """Extract a line item from a table row"""
        if not row:
            return None

        def get_cell(field: str) -> str | None:
            idx = self.column_mapping.get(field)
            if idx is not None and idx < len(row):
                return row[idx]
            return None

        def get_decimal(field: str) -> Decimal | None:
            value = get_cell(field)
            if value:
                try:
                    return parse_german_number(value)
                except (InvalidOperation, ValueError):
                    pass
            return None

        description = get_cell("description")
        if not description or not description.strip():
            return None

        # Get position, fallback to row number
        position: int | None = None
        pos_str = get_cell("position")
        if pos_str:
            try:
                position = int(re.sub(r"[^\d]", "", pos_str))
            except ValueError:
                position = position_fallback
        else:
            position = position_fallback

        return RawLineItem(
            position=position,
            description=description.strip(),
            quantity=get_decimal("quantity"),
            unit_price=get_decimal("unit_price"),
            line_total=get_decimal("total"),
            article_number=get_cell("article"),
        )
