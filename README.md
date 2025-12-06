# Invoice Extraction & Quality Control Service

A Python-based service for extracting structured data from B2B invoice PDFs and validating them against configurable business rules. Built as a demonstration of data engineering, backend development, and product thinking skills.

## Project Overview

This service provides:
- **PDF Invoice Extraction**: Read and parse B2B invoice PDFs to extract structured data
- **Data Validation**: Comprehensive QC rules to ensure data quality
- **CLI Tool**: Command-line interface for processing invoices
- **HTTP API**: FastAPI-based REST API for integration
- **Web Frontend**: React-based UI for invoice validation (optional bonus)
- **Extensible Architecture**: Easy to add new extraction methods and validation rules

### Completed Parts

✅ **Part A**: Schema & Validation Design
- Invoice schema with all required fields
- 19 validation rules across 4 categories (Completeness, Format, Business, Anomaly/Duplicate)

✅ **Part B**: Extraction Module
- PDF text extraction using pdfplumber
- Field extraction with regex patterns
- Line item extraction from tables and text
- Fast invoice detection to skip non-invoices

✅ **Part C**: Validation Core
- Per-invoice validation results
- Aggregated summary statistics
- Standardized error message format

✅ **Part D**: CLI & API
- CLI with extract, validate, and full-run commands
- FastAPI REST API with /health, /validate-json, and /extract-and-validate-pdfs endpoints

✅ **Part E**: Frontend (Bonus)
- React + TypeScript web application
- PDF upload and JSON paste support
- Invoice validation results display
- Filtering, search, and pagination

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
# Extract data from PDFs in a directory
python -m src.extractor.cli extract --pdf-dir pdfs --output extracted_invoices.json

# Validate extracted JSON invoices
python -m src.extractor.cli validate --input extracted_invoices.json --report validation_report.json

# Full run: Extract + Validate end-to-end
python -m src.extractor.cli full-run --pdf-dir pdfs --report validation_report.json

# Get information about a PDF without extraction
python -m src.extractor.cli info path/to/invoice.pdf -v
```

#### HTTP API

Start the API server:
```bash
uvicorn src.api:app --reload --port 8000
```

Or with custom host/port:
```bash
uvicorn src.api:app --host 0.0.0.0 --port 8000
```

Example API calls:
```bash
# Health check
curl http://localhost:8000/health

# Validate JSON payload
curl -X POST http://localhost:8000/validate-json \
  -H "Content-Type: application/json" \
  -d '{
    "invoices": [
      {
        "invoice_number": "INV-001",
        "invoice_date": "2024-01-15",
        "seller_name": "Vendor Corp",
        "buyer_name": "Buyer Inc",
        "currency": "EUR",
        "net_total": 1000.00,
        "tax_amount": 190.00,
        "gross_total": 1190.00
      }
    ]
  }'

# Extract and validate PDFs
curl -X POST http://localhost:8000/extract-and-validate-pdfs \
  -F "files=@invoice1.pdf" \
  -F "files=@invoice2.pdf"
```

#### Frontend

Install dependencies:
```bash
cd frontend
npm install
```

Start development server:
```bash
npm run dev
```

The frontend will be available at `http://localhost:5173` (or the port shown in terminal).

**How to use the frontend:**
1. **Upload PDFs**: Click "Upload PDFs" and select one or more invoice PDF files
2. **Paste JSON**: Paste extracted invoice JSON into the textarea and it will be validated
3. **View Results**: See validation results in the table with status badges
4. **Filter**: Use filter buttons to show All/Valid/Invalid invoices
5. **Search**: Use the search box to filter by invoice ID, vendor name, or filename
6. **Pagination**: Navigate through pages (6 invoices per page)
7. **Expand Errors**: Click on an invoice row to see detailed error messages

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

## Architecture

### Project Structure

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
│   │   ├── qc_validator.py    # QC validator for batch processing
│   │   ├── completeness/      # COMP-* rules
│   │   ├── format/            # FMT-* rules
│   │   ├── business/          # BIZ-* rules
│   │   ├── anomaly/           # ANOM-* rules
│   │   └── duplicate/         # DUP-* rules
│   │
│   ├── extractor/             # PDF extraction (Part B)
│   │   ├── __init__.py
│   │   ├── patterns.py        # Regex patterns and label configs
│   │   ├── text_extractor.py  # PDF text extraction (pdfplumber)
│   │   ├── field_extractor.py # Field extraction functions
│   │   ├── line_item_extractor.py # Line item table parsing
│   │   ├── invoice_extractor.py   # Main extraction orchestrator
│   │   ├── invoice_detector.py    # Fast invoice detection
│   │   ├── batch_processor.py # Batch folder processing
│   │   └── cli.py             # CLI application
│   │
│   └── api.py                 # FastAPI HTTP API (Part D)
│
├── frontend/                  # React frontend (Part E - Bonus)
│   ├── App.tsx
│   ├── components/
│   ├── services/
│   └── package.json
│
├── tests/
│   ├── __init__.py
│   ├── test_schemas.py        # Schema tests
│   ├── test_validators.py     # Validator tests
│   ├── test_extractor.py      # Extractor tests
│   └── test_qc_validator.py   # QC validator tests
│
├── ai-notes/                  # AI usage documentation
├── requirements.txt
├── pyproject.toml
├── Dockerfile
├── docker-compose.yml
└── README.md
```

### System Flow

```
┌─────────────┐
│   PDFs      │
│ (Invoice    │
│  Documents) │
└──────┬──────┘
       │
       ▼
┌─────────────────────────────────────┐
│   Extraction Module (Part B)        │
│  ┌───────────────────────────────┐ │
│  │ 1. Fast Invoice Detection      │ │
│  │    (Skip non-invoices)         │ │
│  └───────────────────────────────┘ │
│  ┌───────────────────────────────┐ │
│  │ 2. PDF Text Extraction        │ │
│  │    (pdfplumber)                │ │
│  └───────────────────────────────┘ │
│  ┌───────────────────────────────┐ │
│  │ 3. Field Extraction           │ │
│  │    (Regex patterns, labels)    │ │
│  └───────────────────────────────┘ │
│  ┌───────────────────────────────┐ │
│  │ 4. Line Item Extraction       │ │
│  │    (Tables + text parsing)    │ │
│  └───────────────────────────────┘ │
│  ┌───────────────────────────────┐ │
│  │ 5. Invoice Assembly           │ │
│  │    (Pydantic schema)          │ │
│  └───────────────────────────────┘ │
└──────┬──────────────────────────────┘
       │
       ▼
┌─────────────┐
│    JSON     │
│ (Structured │
│  Invoice    │
│   Data)     │
└──────┬──────┘
       │
       ▼
┌─────────────────────────────────────┐
│   Validation Core (Part C)          │
│  ┌───────────────────────────────┐ │
│  │ Completeness Rules (6)        │ │
│  │ Format Rules (3)              │ │
│  │ Business Rules (5)             │ │
│  │ Anomaly/Duplicate Rules (5)    │ │
│  └───────────────────────────────┘ │
└──────┬──────────────────────────────┘
       │
       ▼
┌─────────────────────────────────────┐
│      Validation Results             │
│  ┌───────────────────────────────┐ │
│  │ • Per-invoice results          │ │
│  │ • Aggregated summary           │ │
│  │ • Error counts                 │ │
│  └───────────────────────────────┘ │
└──────┬──────────────────────────────┘
       │
       ├──────────────────┬──────────────────┐
       ▼                  ▼                  ▼
┌─────────────┐   ┌─────────────┐   ┌─────────────┐
│   Reports   │   │     API     │   │  Frontend   │
│   (JSON)    │   │  (FastAPI)  │   │   (React)   │
└─────────────┘   └─────────────┘   └─────────────┘
```

### Component Explanations

#### Extraction Pipeline
1. **Fast Invoice Detection**: Quick pre-check to identify non-invoices (keyword-based)
2. **PDF Text Extraction**: Uses `pdfplumber` to extract text and tables while preserving layout
3. **Field Extraction**: Label-based search with regex patterns for dates, amounts, identifiers
4. **Line Item Extraction**: Parses tables and text for line items (quantity, price, totals)
5. **Invoice Assembly**: Combines extracted data into Pydantic `Invoice` schema with validation

#### Validation Core
- **Rule Categories**: 19 rules across 4 categories (Completeness, Format, Business, Anomaly/Duplicate)
- **Per-Invoice Results**: Each invoice gets `is_valid`, `errors`, and `warnings`
- **Aggregated Summary**: Batch statistics with error counts and validity rate
- **Standardized Errors**: Consistent error message format (`missing_field:`, `format_invalid:`, etc.)

#### CLI
- **Commands**: `extract`, `validate`, `full-run`, `info`
- **Input**: PDF directories or JSON files
- **Output**: JSON files with extraction/validation results
- **Error Reporting**: Displays extraction errors and validation failures

#### API
- **Framework**: FastAPI with async support
- **Endpoints**: 
  - `GET /health` - Health check
  - `POST /validate-json` - Validate invoice JSON
  - `POST /extract-and-validate-pdfs` - Extract and validate PDFs
- **Response Format**: JSON with validation results and summary

#### Frontend
- **Framework**: React + TypeScript + Vite
- **Features**: 
  - PDF upload (single or bulk)
  - JSON paste for validation
  - Invoice table with filtering and search
  - Pagination (6 rows per page)
  - Status badges and error display
- **Integration**: Calls backend API endpoints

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

## How This Could Integrate Into a Larger System

This section outlines integration patterns for enterprise document processing workflows.

### 6.1 API Integration Patterns

#### Post-Document Processing Integration

After a document processing pipeline (OCR, classification, file upload) has handled incoming invoices, call the service to extract and validate:

```python
import requests

# After document processing
response = requests.post(
    "http://invoice-qc-service:8000/extract-and-validate-pdfs",
    files=[("files", open("invoice.pdf", "rb"))]
)

result = response.json()

# Route based on validation results
if result["summary"]["valid_invoices"] > 0:
    send_to_erp(result["results"])
else:
    send_to_review_queue(result["results"])
```

#### Microservice Architecture

The service is designed as a stateless microservice:
- **Horizontally scalable**: Multiple instances behind a load balancer
- **Containerized**: Deployed in Kubernetes, Docker Swarm, or similar
- **Monitored**: Health check endpoint (`GET /health`) for service discovery
- **Resilient**: Stateless design allows easy restart/replacement

#### RESTful API Usage

```bash
# Validate JSON payload
curl -X POST http://invoice-qc-service:8000/validate-json \
  -H "Content-Type: application/json" \
  -d '{"invoices": [...]}'

# Extract and validate PDFs
curl -X POST http://invoice-qc-service:8000/extract-and-validate-pdfs \
  -F "files=@invoice1.pdf" -F "files=@invoice2.pdf"
```

### 6.2 Queue-Based Processing

#### Message Queue Integration

For high-volume processing, integrate with message queues (RabbitMQ, Kafka, SQS):

```python
# Consumer worker
import pika
import requests

def process_invoice(ch, method, properties, body):
    message = json.loads(body)
    pdf_content = download_from_storage(message["pdf_url"])
    
    # Extract and validate
    response = requests.post(
        "http://invoice-qc-service:8000/extract-and-validate-pdfs",
        files=[("files", ("invoice.pdf", pdf_content, "application/pdf"))]
    )
    
    # Publish results to next queue
    channel.basic_publish(
        exchange='',
        routing_key='invoice_validated',
        body=json.dumps(response.json())
    )
    ch.basic_ack(delivery_tag=method.delivery_tag)

channel.basic_consume(queue='invoice_processing', on_message_callback=process_invoice)
channel.start_consuming()
```

#### Workflow Orchestration

For complex workflows, integrate with Airflow, Prefect, or Temporal:

```python
# Airflow DAG example
from airflow import DAG
from airflow.operators.python import PythonOperator

def extract_and_validate(**context):
    response = requests.post(
        "http://invoice-qc-service:8000/extract-and-validate-pdfs",
        files=[("files", open(f"/data/invoices/{context['ds']}/*.pdf", "rb"))]
    )
    return response.json()

dag = DAG('invoice_processing', schedule_interval='@daily')
extract_task = PythonOperator(task_id='extract_and_validate', python_callable=extract_and_validate, dag=dag)
```

### 6.3 Scheduled Processing

Use cron jobs for batch processing:

```bash
# Cron: Process invoices every hour
0 * * * * python /app/scripts/batch_process.py
```

```python
# batch_process.py
import requests
from pathlib import Path

pdf_files = list(Path("/data/incoming_invoices").glob("*.pdf"))
if pdf_files:
    files = [("files", open(f, "rb")) for f in pdf_files]
    response = requests.post(
        "http://invoice-qc-service:8000/extract-and-validate-pdfs",
        files=files
    )
    # Archive and send metrics
    archive_files(pdf_files)
    send_metrics(response.json()["summary"])
```

### 6.4 Dashboard Integration

#### Monitoring & Metrics

Export metrics to Prometheus, Datadog, or CloudWatch:

```python
from prometheus_client import Counter, Gauge

validation_total = Counter('invoice_validations_total', 'Total validations')
validation_valid = Gauge('invoice_validations_valid', 'Valid invoices')

@app.post("/validate-json")
async def validate_json(request: InvoiceValidationRequest):
    qc_result = qc_validator.validate_from_dicts(request.invoices)
    validation_total.inc(len(request.invoices))
    validation_valid.set(qc_result.summary.valid_invoices)
    return qc_result
```

#### Webhook Notifications

Send validation results to external systems:

```python
@app.post("/validate-json")
async def validate_json(request: InvoiceValidationRequest):
    qc_result = qc_validator.validate_from_dicts(request.invoices)
    
    # Send webhook if configured
    webhook_url = os.getenv("WEBHOOK_URL")
    if webhook_url:
        requests.post(webhook_url, json=qc_result.to_dict())
    
    return qc_result
```

### 6.5 Containerization

#### Dockerfile

The project includes a `Dockerfile` for containerized deployment:

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY src/ ./src/
EXPOSE 8000
HEALTHCHECK --interval=30s --timeout=10s CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"
CMD ["uvicorn", "src.api:app", "--host", "0.0.0.0", "--port", "8000"]
```

#### Docker Compose

Use `docker-compose.yml` for local development:

```bash
docker-compose up
```

#### Kubernetes Deployment

Deploy to Kubernetes with health checks and horizontal scaling:

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: invoice-qc-service
spec:
  replicas: 3
  template:
    spec:
      containers:
      - name: api
        image: invoice-qc-service:latest
        ports:
        - containerPort: 8000
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
```

### 6.6 Integration Architecture Examples

#### ETL Pipeline Integration
```
[File Upload] → [Document Classifier] → [Invoice QC Service] → [ERP Integration] → [Accounting System]
```

#### Event-Driven Architecture
```
[Invoice Email] → [Email Parser] → [S3 Storage] → [SQS Queue] → 
[Invoice QC Service] → [SNS Topic] → [ERP Consumer] / [Review Queue]
```

#### API Gateway Pattern
```
[Client Apps] → [API Gateway] → [Invoice QC Service] → [Database] → [Notification Service]
```

### 6.7 Production Considerations

- **Rate Limiting**: Implement rate limiting (e.g., `slowapi`) to prevent abuse
- **Authentication**: Add API keys or OAuth2 for secure access
- **Logging**: Structured logging (JSON format) for log aggregation
- **Monitoring**: Export metrics to Prometheus, Datadog, or CloudWatch
- **Error Handling**: Graceful degradation and retry logic
- **Configuration**: Environment-based configuration for different environments
- **Database**: Optional persistence layer for audit trails
- **Caching**: Cache validation results for duplicate detection

---

## AI Usage Notes

This section documents the use of AI tools in developing this project, including what worked well, what didn't, and lessons learned.

### Tools Used

- **Cursor AI / Claude (Anthropic)**: Primary coding assistant for implementation
- **GitHub Copilot**: Inline code suggestions and autocomplete
- **ChatGPT**: Initial design discussions and regex pattern help

### Parts Where AI Was Helpful

1. **FastAPI Scaffolding** (Part D)
   - Generated initial FastAPI structure with endpoints
   - Created Pydantic request/response models
   - Set up CORS middleware configuration

2. **Regex Patterns** (Part B - Extraction)
   - German date format patterns (DD.MM.YYYY, "15. März 2024")
   - German number format parsing (comma as decimal separator)
   - Invoice number pattern matching
   - VAT ID validation patterns

3. **Pydantic Schema Design** (Part A)
   - Initial schema structure suggestions
   - Field validation patterns
   - Nested model relationships (Party → Address)

4. **Frontend React Components** (Part E)
   - Initial component structure
   - Tailwind CSS styling patterns
   - TypeScript type definitions

5. **Docker Configuration**
   - Dockerfile structure
   - Health check implementation
   - Docker Compose setup

6. **Documentation**
   - README structure and formatting
   - Code example formatting
   - Integration pattern examples

### AI Limitations & Corrections

#### Example 1: CLI Implementation - Typer vs argparse

**AI Suggestion**: Initially suggested using `typer` for the CLI, which seemed modern and type-safe.

**Problem**: 
- Encountered compatibility issues with parameter defaults (`B008` linting error)
- `Parameter.make_metavar()` missing required argument error
- More complex than needed for this use case

**Solution**: Reverted to `argparse`, which is:
- More stable and battle-tested
- Better error messages
- Simpler for straightforward CLI needs
- No dependency on additional libraries

**Lesson**: Modern doesn't always mean better. Sometimes the standard library solution is the right choice.

#### Example 2: Error Message Formatting

**AI Suggestion**: Initially suggested collapsing Pydantic validation errors into a single "parse_error" message.

**Problem**: 
- Lost granularity of which specific fields were missing or invalid
- Made debugging difficult
- Didn't match the required error format specification

**Solution**: Implemented custom error parsing that:
- Extracts individual field errors from Pydantic `ValidationError`
- Formats each error with appropriate prefix (`missing_field:`, `format_invalid:`)
- Provides actionable error messages per field

**Code Example**:
```python
# AI's initial suggestion (too generic)
errors = [f"parse_error: {str(e)}"]

# Actual implementation (granular)
for error in e.errors():
    field_path = ".".join(str(loc) for loc in error.get("loc", []))
    if error_type == "missing":
        field_errors.append(f"missing_field: {field_path}")
    elif field_path:
        field_errors.append(f"format_invalid: {field_path} - {error_msg}")
```

**Lesson**: Always validate AI suggestions against actual requirements and user needs.

#### Example 3: Invoice Detection Logic

**AI Suggestion**: Use complex ML-based detection or heavy NLP processing.

**Problem**:
- Over-engineered for the use case
- Would add significant dependencies
- Too slow for fast pre-check requirement

**Solution**: Implemented simple keyword-based detection:
- Fast pre-check (first page only)
- Lightweight keyword matching
- Confidence scoring based on keyword density
- Sufficient for filtering non-invoices quickly

**Lesson**: Start simple, optimize only when needed. Fast and simple often beats complex.

#### Example 4: Frontend State Management

**AI Suggestion**: Use Redux or complex state management library.

**Problem**:
- Overkill for this simple application
- Added unnecessary complexity
- Larger bundle size

**Solution**: Used React's built-in `useState` and `useMemo`:
- Simple and sufficient
- No additional dependencies
- Easier to understand and maintain

**Lesson**: Don't add complexity until you have a clear need for it.

### Best Practices Learned

1. **Always Review AI Code**: AI suggestions are starting points, not final solutions
2. **Test Thoroughly**: AI-generated code often needs debugging and refinement
3. **Understand the Why**: Don't blindly accept AI suggestions - understand the reasoning
4. **Iterate Based on Requirements**: AI doesn't always understand context perfectly
5. **Use AI for Boilerplate**: AI excels at scaffolding, less so at business logic
6. **Validate Against Specs**: Always check AI output against actual requirements

### AI Chat Logs

Relevant AI conversation logs, screenshots, and notes are stored in the `/ai-notes/` directory:

- `cli-typer-to-argparse.md` - Discussion about CLI framework choice
- `error-formatting-iteration.md` - Error message format refinement
- `invoice-detection-approach.md` - Simple vs complex detection discussion
- `frontend-state-management.md` - State management decision

*Note: Sensitive information has been redacted from these logs.*

---

## Assumptions & Limitations

### Intentional Simplifications

Due to time constraints and scope, the following were intentionally simplified:

1. **PDF Format Assumptions**
   - Optimized for German B2B invoices (SUPEDIO format)
   - Assumes invoices have recognizable labels (Rechnung, Invoice Number, etc.)
   - May not handle highly unstructured or image-based PDFs well
   - No OCR for scanned documents (assumes text-based PDFs)

2. **Extraction Limitations**
   - Line item extraction works best with table-based layouts
   - Text-based extraction is a fallback and may miss some items
   - Multi-page invoices: Only first page used for fast detection
   - Complex nested tables may not parse correctly

3. **Validation Rules**
   - Fixed set of 19 rules (not configurable via config file)
   - Duplicate detection is in-memory only (no persistent storage)
   - Tax rate assumptions: Defaults to 19% for German VAT
   - Currency support limited to: EUR, USD, GBP, CHF, INR

4. **API & Frontend**
   - No authentication/authorization implemented
   - No rate limiting (mentioned in production considerations but not implemented)
   - No persistent storage (results are returned, not saved)
   - Frontend is a simple demo UI (not production-ready with error boundaries, etc.)

5. **Error Handling**
   - Basic error messages (could be more user-friendly)
   - No retry logic for failed extractions
   - No partial results for batch processing (all-or-nothing per file)

### Known Edge Cases That May Break

1. **PDF Parsing**
   - PDFs with embedded images instead of text (no OCR)
   - PDFs with unusual encodings or corrupted structure
   - Very large PDFs (>100MB) may cause memory issues
   - PDFs with password protection (not handled)

2. **Date Parsing**
   - Unusual date formats not in the pattern list
   - Dates in languages other than German/English
   - Ambiguous dates (e.g., "01/02/2024" - is it Jan 2 or Feb 1?)

3. **Number Parsing**
   - Mixed number formats in the same document
   - Very large numbers may lose precision
   - Currency symbols in unexpected positions

4. **Line Item Extraction**
   - Line items spanning multiple pages
   - Nested line items (sub-items) may not be captured correctly
   - Line items without clear delimiters

5. **Validation**
   - Duplicate detection only works within a single batch (no cross-batch detection)
   - Rounding errors in calculations may cause false positives
   - Very old invoices (outside ±5 years) flagged as warnings

6. **Frontend**
   - Very large JSON payloads may cause browser performance issues
   - No file size limits on PDF uploads
   - Browser compatibility: Modern browsers only (Chrome, Firefox, Safari, Edge)

### Future Improvements

To make this production-ready, consider:
- Add OCR support for scanned documents
- Implement persistent storage for duplicate detection
- Add authentication and rate limiting
- Make validation rules configurable
- Add retry logic and better error recovery
- Implement proper logging and monitoring
- Add database for audit trails
- Support more invoice formats and languages

---

## License

MIT License - see LICENSE file for details.



