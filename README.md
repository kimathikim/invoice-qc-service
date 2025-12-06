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

#### 2.1.6 Line Items (10 fields per item)

| Field | Type | Required | Description | Rationale |
|-------|------|----------|-------------|-----------|
| `position` | int | ✅ | Line number (1-indexed) | Order and reference; matches printed invoice. |
| `description` | string | ✅ | Article/product description | What was purchased; essential for verification. |
| `supplier_article_number` | string | ❌ | Supplier's SKU | Cross-reference with supplier's catalog. |
| `internal_material_number` | string | ❌ | Buyer's internal code | Integration with buyer's inventory/ERP system. |
| `cost_center` | string | ❌ | Cost center code | For internal accounting allocation. |
| `quantity` | decimal | ✅ | Quantity ordered | Core calculation component. |
| `unit` | string | ✅ | Unit of measure (VE, Stück, kg) | Context for quantity interpretation. |
| `unit_price` | decimal | ✅ | Price per unit | Core calculation component. |
| `unit_conversion` | string | ❌ | Conversion info (e.g., "1 VE=20 Stück") | Understanding what "VE" means in pieces. |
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
# Extract and validate a single invoice
invoice-qc extract path/to/invoice.pdf

# Batch process multiple invoices
invoice-qc batch path/to/invoices/ --output results.json

# Validate an already extracted invoice
invoice-qc validate path/to/extracted_data.json
```

#### HTTP API
```bash
# Start the API server
uvicorn src.api.main:app --reload

# API endpoints:
# POST /api/v1/extract     - Extract invoice from PDF
# POST /api/v1/validate    - Validate extracted data
# GET  /api/v1/rules       - List all validation rules
```

---

## Project Structure

```
invoice-qc-service/
├── src/
│   ├── __init__.py
│   ├── schemas/           # Pydantic models
│   │   ├── __init__.py
│   │   └── invoice.py     # Invoice schema definition
│   ├── validators/        # Validation rules
│   │   ├── __init__.py
│   │   └── rules.py       # QC validation rules
│   ├── extractors/        # PDF extraction logic
│   │   ├── __init__.py
│   │   └── pdf_extractor.py
│   ├── api/               # FastAPI application
│   │   ├── __init__.py
│   │   └── main.py
│   └── cli.py             # Typer CLI application
├── tests/
│   ├── __init__.py
│   ├── test_schema.py
│   ├── test_validators.py
│   └── test_extractor.py
├── data/
│   └── sample_invoices/   # Sample PDF files
├── docs/                  # Additional documentation
├── requirements.txt
├── pyproject.toml
└── README.md
```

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



