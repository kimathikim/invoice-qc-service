# Invoice Extraction & Quality Control Service

A Python-based service for extracting structured data from B2B invoice PDFs and validating them against configurable business rules. Built as a demonstration of data engineering, backend development, and product thinking skills.

## Project Overview

This service provides:
- **PDF Invoice Extraction**: Read and parse B2B invoice PDFs to extract structured data
- **Data Validation**: Comprehensive QC rules to ensure data quality
- **CLI Tool**: Command-line interface for processing invoices
- **HTTP API**: FastAPI-based REST API for integration
- **Extensible Architecture**: Easy to add new extraction methods and validation rules

---

## Schema & Validation Design

This section documents the design decisions behind the invoice schema and validation rules, demonstrating product and data thinking.

### 2.1 Invoice Schema Design

The schema was designed after careful analysis of 5 sample German B2B purchase order invoices. All samples followed a consistent SUPEDIO platform format, which helped identify common fields and patterns.

#### 2.1.1 Core Invoice-Level Fields (13 fields)

| Field | Type | Required | Description | Rationale |
|-------|------|----------|-------------|-----------|
| `invoice_number` | string | ✅ | Unique invoice/order identifier (e.g., "AUFNR34343") | Primary identifier for tracking, reconciliation, and duplicate detection. Every invoice system needs this. |
| `external_reference` | string | ❌ | External reference number (e.g., customer's PO number) | B2B invoices often reference the buyer's internal order number for cross-system reconciliation. |
| `customer_number` | string | ❌ | Customer account number with seller | Important for CRM integration and customer-specific pricing/terms lookup. |
| `order_number` | string | ❌ | Internal order/requisition number | Buyers often have separate requisition systems; needed for their internal tracking. |
| `invoice_date` | date | ✅ | Date the invoice was issued | Legal requirement; determines payment terms, reporting periods, and aging. |
| `due_date` | date | ❌ | Payment due date | Critical for cash flow management and accounts payable processing. |
| `currency` | enum | ✅ | Currency code (EUR, USD, GBP, CHF, INR) | B2B invoices can be multi-currency; essential for correct financial processing. |
| `net_total` | decimal | ✅ | Total amount before tax | Base amount for tax calculation and line item reconciliation. |
| `tax_rate` | decimal | ✅ | Tax/VAT percentage (default: 19%) | German standard VAT is 19%; needed to verify tax calculations. |
| `tax_amount` | decimal | ✅ | Total tax amount | Required for tax reporting and accounting. |
| `gross_total` | decimal | ✅ | Total amount including tax | The actual amount to be paid; most important for AP/AR. |
| `source_file` | string | ❌ | Original PDF filename | Traceability back to source document for auditing. |
| `extraction_confidence` | float | ❌ | Extraction confidence score (0-1) | Helps downstream systems decide if manual review is needed. |

#### 2.1.2 Party Information (Seller/Buyer)

Each party (seller and buyer) contains:

| Field | Type | Required | Description | Rationale |
|-------|------|----------|-------------|-----------|
| `name` | string | ✅ | Company/organization name | Primary identification of the trading partner. |
| `trading_name` | string | ❌ | Operating name if different | Some companies operate under trade names different from legal names. |
| `address.street` | string | ❌ | Street address | Required for delivery, correspondence, and legal purposes. |
| `address.city` | string | ❌ | City | Part of complete address. |
| `address.postal_code` | string | ❌ | Postal/ZIP code | Part of complete address; important for logistics. |
| `address.state` | string | ❌ | State/region code | Some countries have state-level tax implications. |
| `address.country` | string | ✅ | Country name | Critical for international trade, tax, and compliance. |
| `tax_id` | string | ❌ | VAT/Tax identification number | Required for B2B tax compliance (reverse charge, VAT deduction). |
| `fax` | string | ❌ | Fax number | Still used in German business contexts. |
| `phone` | string | ❌ | Phone number | Contact information for queries. |
| `email` | string | ❌ | Email address | Modern contact method. |

#### 2.1.3 Contact Person Information

| Field | Type | Description | Rationale |
|-------|------|-------------|-----------|
| `name` | string | Contact person's name | For purchase order inquiries and communication. |
| `phone` | string | Direct phone line | Quick resolution of order issues. |
| `fax` | string | Direct fax number | Common in German B2B contexts. |
| `email` | string | Direct email | Modern communication channel. |

#### 2.1.4 Delivery Information

| Field | Type | Description | Rationale |
|-------|------|-------------|-----------|
| `address` | Address | Delivery address (if different from buyer) | Goods often ship to different locations than buyer's HQ. |
| `department` | string | Department name (e.g., "Zentraleinkauf") | Large organizations have centralized purchasing but distributed delivery. |
| `desired_date` | date | Requested delivery date | For logistics planning and service level tracking. |
| `terms` | string | Delivery terms/conditions | Incoterms, special handling requirements. |

#### 2.1.5 Payment Terms

| Field | Type | Description | Rationale |
|-------|------|-------------|-----------|
| `description` | string | Full terms description | Human-readable payment conditions. |
| `discount_days` | int | Days for early payment discount | Common B2B incentive (e.g., "2% if paid in 10 days"). |
| `discount_percentage` | decimal | Early payment discount % | The sample invoices showed "0 Tage 2,0% Skonto". |
| `due_days` | int | Days until payment due | Standard payment terms (Net 30, Net 60, etc.). |
| `due_date` | date | Explicit due date | Sometimes specified instead of days. |

#### 2.1.6 Line Items (8 fields per item)

| Field | Type | Required | Description | Rationale |
|-------|------|----------|-------------|-----------|
| `position` | int | ✅ | Line number (1-indexed) | Order and reference; matches printed invoice. |
| `description` | string | ✅ | Article/product description | What was purchased; essential for verification. |
| `supplier_article_number` | string | ❌ | Supplier's SKU | Cross-reference with supplier's catalog. |
| `internal_material_number` | string | ❌ | Buyer's internal code | Integration with buyer's inventory/ERP system. |
| `cost_center` | string | ❌ | Cost center code | For internal accounting allocation. |
| `quantity` | decimal | ✅ | Quantity ordered | Core calculation component. |
| `unit_price` | decimal | ✅ | Price per unit | Core calculation component. |
| `line_total` | decimal | ✅ | Total for this line | quantity × unit_price; for verification. |

**Why include line items?**
- Line items are essential for proper goods receipt matching
- Enable partial invoice processing and dispute resolution  
- Support cost center allocation and departmental budgeting
- Allow verification of individual item pricing against contracts
- Critical for 3-way matching (PO → Receipt → Invoice)

---

### 2.2 Validation Rules Design

Validation rules are organized into four categories, each serving a specific QC purpose.

#### 2.2.1 Completeness Rules (6 rules)

These ensure all required information is present.

| Rule ID | Rule Name | Severity | Description | Rationale |
|---------|-----------|----------|-------------|-----------|
| COMP-001 | Invoice Number Required | ERROR | Invoice must have non-empty invoice_number | Without an invoice number, the document cannot be tracked, referenced, or matched to payments. This is the primary key for the document. |
| COMP-002 | Invoice Date Required | ERROR | Invoice must have a valid invoice_date | Legal requirement for tax purposes; determines when the obligation was created and affects payment terms. |
| COMP-003 | Seller Name Required | ERROR | Seller name must not be empty | Must know who issued the invoice for payment routing, vendor management, and legal purposes. |
| COMP-004 | Buyer Name Required | ERROR | Buyer name must not be empty | Must confirm the invoice is for the correct legal entity; critical for multi-entity organizations. |
| COMP-005 | Totals Required | ERROR | net_total, tax_amount, gross_total must exist | Core financial values needed for any accounting process; cannot process without amounts. |
| COMP-006 | Line Items Required | WARNING | At least one line item should exist | Warning (not error) because some invoices (services, subscriptions) may legitimately have no line items, but this is unusual and worth flagging. |

#### 2.2.2 Format/Type Rules (3 rules)

These ensure data matches expected patterns and types.

| Rule ID | Rule Name | Severity | Description | Rationale |
|---------|-----------|----------|-------------|-----------|
| FMT-001 | Date in Reasonable Range | WARNING | Date should be within ±5 years | Dates outside this range likely indicate extraction errors (misread year) or data entry mistakes. Prevents processing very old or future-dated invoices. |
| FMT-002 | Valid Currency Code | ERROR | Currency must be in allowed set | Must use recognized ISO 4217 codes (EUR, USD, etc.) for proper multi-currency handling and exchange rate lookups. |
| FMT-003 | Invoice Number Format | INFO | Alphanumeric pattern check | Invoice numbers should be reasonable length (3-50 chars) and contain only expected characters. Catches extraction garbage. |

#### 2.2.3 Business Rules (5 rules)

These enforce logical business constraints and mathematical correctness.

| Rule ID | Rule Name | Severity | Description | Rationale |
|---------|-----------|----------|-------------|-----------|
| BIZ-001 | Line Items Sum Matches Net Total | ERROR | Σ(line_totals) ≈ net_total | Core integrity check. If line items don't sum to the total, either extraction failed or the invoice itself is incorrect. Allows small tolerance for rounding. |
| BIZ-002 | Tax Calculation Correct | ERROR | net_total + tax_amount ≈ gross_total | Fundamental accounting equation. Mismatches indicate extraction errors or invoice errors that would cause payment/tax issues. |
| BIZ-003 | Tax Rate Reasonable | WARNING | tax_amount / net_total ≈ stated tax_rate | Verifies internal consistency. If stated rate is 19% but calculated is 7%, something is wrong (maybe reduced VAT or extraction error). |
| BIZ-004 | Due Date After Invoice Date | ERROR | due_date >= invoice_date | Logical impossibility for payment to be due before invoice creation. Indicates date extraction error or document error. |
| BIZ-005 | Line Item Calculation Correct | WARNING | quantity × unit_price ≈ line_total | Verifies each line item's math is correct. Catches extraction errors where one value was misread. Warning level because small rounding differences may exist. |

#### 2.2.4 Anomaly/Duplicate Rules (5 rules)

These detect suspicious patterns and prevent duplicates.

| Rule ID | Rule Name | Severity | Description | Rationale |
|---------|-----------|----------|-------------|-----------|
| ANOM-001 | Totals Not Negative | ERROR | All totals >= 0 | Negative amounts on regular invoices indicate errors. Credit notes should be handled separately with different document types. |
| ANOM-002 | Line Item Positions Sequential | INFO | Positions should be 1, 2, 3... | Non-sequential positions might indicate missing lines from extraction. Informational since some invoices legitimately skip numbers. |
| ANOM-003 | Suspiciously High Total | WARNING | Flag totals > €1,000,000 | Very high amounts should trigger additional review. Configurable threshold prevents processing of obvious errors (e.g., extracting "1000000" instead of "1000.00"). |
| ANOM-004 | Suspiciously Low Total | WARNING | Flag totals ≤ €0.01 | Near-zero invoices are unusual and often indicate extraction failures. Worth manual review. |
| DUP-001 | Duplicate Invoice Detection | ERROR | Same invoice_number + seller + date = duplicate | Prevents double-payment fraud. If we've already processed an invoice with the same number from the same vendor on the same date, it's likely a duplicate submission. |

---

### 2.3 Design Principles & Trade-offs

#### Why These Specific Choices?

1. **German B2B Focus**: The schema includes German-specific elements (MwSt/VAT at 19%, "VE" units, Skonto terms) because the sample invoices were German. The design is extensible for other locales.

2. **Optional vs Required Fields**: Only fields absolutely necessary for processing are required. This avoids rejecting valid invoices that simply don't have optional information (like fax numbers).

3. **Decimal for Money**: Using Decimal instead of float avoids floating-point precision issues critical in financial calculations.

4. **Severity Levels**: 
   - ERROR = Cannot process, must fix
   - WARNING = Can process, should review
   - INFO = Informational, may indicate issues

5. **Tolerance in Calculations**: Business rules allow small tolerances (typically 1% or €0.05) to accommodate legitimate rounding differences in source systems.

#### Future Enhancements

- **Multi-language Support**: Add language detection and multi-lingual field extraction
- **ML-based Confidence**: Use confidence scores from ML extraction models
- **Custom Rule Engine**: Allow users to define custom validation rules via configuration
- **Historical Analytics**: Track validation failure patterns over time

---

## Quick Start

### Prerequisites

- Python 3.10+
- pip or poetry

### Installation

```bash
# Clone the repository
git clone <repository-url>
cd invoice-qc-service

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### Usage

#### CLI Tool
```bash
# Extract data from a single invoice PDF
python -m src.extractor.cli extract path/to/invoice.pdf -o output.json

# Batch process all PDFs in a folder
python -m src.extractor.cli batch path/to/invoices/ -o results.json

# Get information about a PDF without extraction
python -m src.extractor.cli info path/to/invoice.pdf -v
```

#### Python API
```python
from src.extractor import InvoiceExtractor, BatchProcessor
from src.validators import InvoiceValidator

# Extract from a single PDF
extractor = InvoiceExtractor()
result = extractor.extract("invoice.pdf")

if result.is_valid:
    invoice = result.invoice
    print(f"Invoice {invoice.invoice_number}: €{invoice.gross_total}")

# Batch process a folder
processor = BatchProcessor()
batch_result = processor.process_folder("./invoices/")
processor.save_results(batch_result, "output.json")

# Validate an extracted invoice
validator = InvoiceValidator()
is_valid, errors, warnings = validator.validate_all(invoice)
```

---

## Project Structure

```
invoice-qc-service/
├── src/
│   ├── __init__.py
│   ├── schemas/               # Pydantic models (Part A)
│   │   ├── __init__.py
│   │   ├── invoice.py         # Main invoice schema
│   │   ├── address.py         # Address schema
│   │   ├── party.py           # Party (seller/buyer) schema
│   │   ├── line_item.py       # Line item schema
│   │   ├── currency.py        # Currency enum
│   │   ├── payment.py         # Payment terms schema
│   │   ├── delivery.py        # Delivery info schema
│   │   ├── contact.py         # Contact person schema
│   │   └── result.py          # Extraction result schema
│   │
│   ├── validators/            # Validation rules (Part A)
│   │   ├── __init__.py
│   │   ├── base.py            # Base validation classes
│   │   ├── validator.py       # Main validator orchestrator
│   │   ├── completeness/      # COMP-* rules
│   │   ├── format/            # FMT-* rules
│   │   ├── business/          # BIZ-* rules
│   │   ├── anomaly/           # ANOM-* rules
│   │   └── duplicate/         # DUP-* rules
│   │
│   └── extractor/             # PDF extraction (Part B)
│       ├── __init__.py
│       ├── patterns.py        # Regex patterns and label configs
│       ├── text_extractor.py  # PDF text extraction (pdfplumber)
│       ├── field_extractor.py # Field extraction functions
│       ├── line_item_extractor.py # Line item table parsing
│       ├── invoice_extractor.py   # Main extraction orchestrator
│       ├── batch_processor.py # Batch folder processing
│       └── cli.py             # Typer CLI application
│
├── tests/
│   ├── __init__.py
│   ├── test_schemas.py        # Schema tests
│   ├── test_validators.py     # Validator tests
│   └── test_extractor.py      # Extractor tests
│
├── samples/                   # Sample PDF invoices for testing
├── requirements.txt
├── pyproject.toml
└── README.md
```

---

## Part B: Extraction Module

The extraction module (`src/extractor/`) implements PDF invoice extraction with:

### Extraction Pipeline

1. **PDF Text Extraction** (`text_extractor.py`)
   - Uses `pdfplumber` for reliable text extraction
   - Preserves layout for better field identification
   - Extracts tables for line item parsing

2. **Field Extraction** (`field_extractor.py`)
   - Label-based search for invoice fields
   - Regex patterns for dates, amounts, identifiers
   - Handles German number format (comma as decimal separator)
   - Supports multiple date formats

3. **Line Item Extraction** (`line_item_extractor.py`)
   - Multi-line German B2B format parsing (main line + sub-lines)
   - Extracts quantity, unit price, and line total from split layouts
   - Table-based extraction for structured PDFs
   - Text-based fallback for unstructured content

4. **Invoice Assembly** (`invoice_extractor.py`)
   - Combines extracted fields into Invoice schema
   - Calculates confidence score based on fields found
   - Reports missing/extracted fields

### Supported Patterns

| Field Type | Supported Formats |
|------------|-------------------|
| **Dates** | DD.MM.YYYY, DD/MM/YYYY, YYYY-MM-DD, "15. März 2024", "vom 22.05.2024" |
| **Amounts** | 1.234,56 (German), 1,234.56 (US), €1234.56, 16,0000 (4 decimal places) |
| **Invoice No** | INV-12345, RE-2024-001, R123456789, AUFNR34343 |
| **VAT ID** | DE123456789, ATU12345678, CHE-123.456.789 |
| **IBAN** | DE89370400440532013000 |
| **Line Items** | German B2B format with "X VE" quantity and "X,XXXX pro 1 VE" unit price |

### Output Format

```json
[
  {
    "invoice_number": "UFNR234953",
    "invoice_date": "2022-05-02",
    "seller_name": "JKL Corporation",
    "buyer_name": "Softwareunternehmen",
    "currency": "EUR",
    "net_total": 216.0,
    "tax_rate": 19.0,
    "tax_amount": 41.04,
    "gross_total": 257.04,
    "line_items": [
      {
        "position": 1,
        "description": "LED-Monitore 12'",
        "quantity": 4,
        "unit_price": 16.0,
        "line_total": 64.0
      },
      {
        "position": 2,
        "description": "USB-Maus",
        "quantity": 2,
        "unit_price": 16.0,
        "line_total": 32.0
      },
      {
        "position": 3,
        "description": "mechanische Tastatur",
        "quantity": 5,
        "unit_price": 24.0,
        "line_total": 120.0
      }
    ]
  }
]
```

---

## Part C: Validation Core (JSON → QC Results)

The validation core module (`src/validators/qc_validator.py`) consumes invoice objects from the extractor and applies all rules from Part A.

### Per-Invoice Validation Result

Each invoice returns a structured result:

```json
{
  "invoice_id": "INV-001",
  "is_valid": false,
  "errors": [
    "missing_field: buyer_name",
    "business_rule_failed: tax_calculation_incorrect"
  ],
  "warnings": [
    "anomaly_detected: suspiciously_high_total"
  ]
}
```

### Error Message Format

Error messages follow a standardized format tied to the validation rules documented above:

| Category | Prefix | Example |
|----------|--------|---------|
| Completeness (COMP-*) | `missing_field:` | `missing_field: buyer_name` |
| Format (FMT-*) | `format_invalid:` | `format_invalid: date_out_of_range` |
| Business (BIZ-*) | `business_rule_failed:` | `business_rule_failed: tax_calculation_incorrect` |
| Anomaly (ANOM-*) | `anomaly_detected:` | `anomaly_detected: suspiciously_high_total` |
| Duplicate (DUP-*) | `duplicate_detected:` | `duplicate_detected: duplicate_invoice` |

### Validation Summary

The batch validator also computes an aggregated summary:

```json
{
  "total_invoices": 10,
  "valid_invoices": 7,
  "invalid_invoices": 3,
  "error_counts": {
    "missing_field: buyer_name": 2,
    "business_rule_failed: tax_calculation_incorrect": 1
  },
  "warning_counts": {
    "anomaly_detected: suspiciously_high_total": 1
  },
  "validation_timestamp": "2024-01-15T10:30:00",
  "validity_rate": "70.0%"
}
```

### Python API Usage

```python
from src.validators import InvoiceQCValidator, BatchQCResult
from src.extractor import BatchProcessor

# Extract invoices from PDFs
processor = BatchProcessor()
batch = processor.process_folder("./invoices/")

# Get Invoice objects from extraction results
invoices = []
for result in batch.results:
    if hasattr(result, 'invoice') and result.invoice:
        invoices.append(result.invoice)

# Validate the batch
qc_validator = InvoiceQCValidator()
qc_result: BatchQCResult = qc_validator.validate_batch(invoices)

# Access per-invoice results
for result in qc_result.results:
    print(f"Invoice {result.invoice_id}: {'✓' if result.is_valid else '✗'}")
    if not result.is_valid:
        for error in result.errors:
            print(f"  - {error}")

# Access summary
summary = qc_result.summary
print(f"\nSummary: {summary.valid_invoices}/{summary.total_invoices} valid ({summary.to_dict()['validity_rate']})")

# Export to JSON
import json
print(json.dumps(qc_result.to_dict(), indent=2))
```

### Validating from JSON/Dicts

If you have invoice data as dictionaries (e.g., parsed from JSON):

```python
import json
from src.validators import InvoiceQCValidator

# Load invoice data from JSON
with open("extracted_invoices.json") as f:
    invoice_data = json.load(f)

# Validate using convenience method
qc_validator = InvoiceQCValidator()
qc_result = qc_validator.validate_from_dicts(invoice_data["invoices"])

# Results
print(json.dumps(qc_result.to_dict(), indent=2))
```

### Rule Mapping Reference

The validation core applies rules from Part A and maps them to error messages:

| Rule ID | Rule Name | Error Message |
|---------|-----------|---------------|
| COMP-001 | Invoice Number Required | `missing_field: invoice_number` |
| COMP-002 | Invoice Date Required | `missing_field: invoice_date` |
| COMP-003 | Seller Name Required | `missing_field: seller_name` |
| COMP-004 | Buyer Name Required | `missing_field: buyer_name` |
| COMP-005 | Totals Required | `missing_field: totals` |
| COMP-006 | Line Items Required | `missing_field: line_items` |
| FMT-001 | Date in Reasonable Range | `format_invalid: date_out_of_range` |
| FMT-002 | Valid Currency Code | `format_invalid: invalid_currency` |
| FMT-003 | Invoice Number Format | `format_invalid: invalid_invoice_number_format` |
| BIZ-001 | Line Items Sum Matches Net Total | `business_rule_failed: line_items_net_total_mismatch` |
| BIZ-002 | Tax Calculation Correct | `business_rule_failed: tax_calculation_incorrect` |
| BIZ-003 | Tax Rate Reasonable | `business_rule_failed: tax_rate_unreasonable` |
| BIZ-004 | Due Date After Invoice Date | `business_rule_failed: due_date_before_invoice_date` |
| BIZ-005 | Line Item Calculation Correct | `business_rule_failed: line_item_calculation_incorrect` |
| ANOM-001 | Totals Not Negative | `anomaly_detected: negative_totals` |
| ANOM-002 | Line Item Positions Sequential | `anomaly_detected: non_sequential_positions` |
| ANOM-003 | Suspiciously High Total | `anomaly_detected: suspiciously_high_total` |
| ANOM-004 | Suspiciously Low Total | `anomaly_detected: suspiciously_low_total` |
| DUP-001 | Duplicate Invoice Detection | `duplicate_detected: duplicate_invoice` |

---

## Testing

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific test file
pytest tests/test_validators.py -v
```

---

## License

MIT License - see LICENSE file for details.



