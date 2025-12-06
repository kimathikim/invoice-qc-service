"""Main invoice schema"""

from datetime import date
from decimal import Decimal
from typing import Any

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_serializer,
    field_validator,
    model_validator,
)

from src.schemas.contact import ContactPerson
from src.schemas.currency import Currency
from src.schemas.delivery import DeliveryInfo
from src.schemas.line_item import LineItem
from src.schemas.party import Party
from src.schemas.payment import PaymentTerms


class Invoice(BaseModel):
    """
    Complete B2B Invoice Schema

    This schema captures all relevant fields from a B2B purchase order/invoice,
    designed to handle German business documents with international compatibility.
    """

    # IDENTIFIERS
    invoice_number: str = Field(..., min_length=1, description="Unique invoice/order number")
    external_reference: str | None = Field(
        None, description="External reference number (e.g., customer's order reference)"
    )
    customer_number: str | None = Field(None, description="Customer account number with the seller")
    order_number: str | None = Field(None, description="Internal order/requisition number")

    # PARTIES
    seller: Party = Field(..., description="Seller/vendor information")
    buyer: Party = Field(..., description="Buyer/customer information")
    purchaser_contact: ContactPerson | None = Field(
        None, description="Contact person for purchase inquiries"
    )

    # DATES
    invoice_date: date = Field(..., description="Date the invoice was issued")
    due_date: date | None = Field(None, description="Payment due date")

    #  DELIVERY
    delivery: DeliveryInfo | None = Field(None, description="Delivery information")

    #  PAYMENT
    payment_terms: PaymentTerms | None = Field(None, description="Payment terms")

    #  MONETARY VALUES
    currency: Currency = Field(default=Currency.EUR, description="Invoice currency")
    net_total: Decimal = Field(..., ge=0, description="Total before tax")
    tax_rate: Decimal = Field(
        default=Decimal("19.00"), ge=0, le=100, description="Tax rate percentage"
    )
    tax_amount: Decimal = Field(..., ge=0, description="Tax amount")
    gross_total: Decimal = Field(..., ge=0, description="Total including tax")

    #  LINE ITEMS
    line_items: list[LineItem] = Field(
        default_factory=list, description="List of line items on the invoice"
    )

    # METADATA
    source_file: str | None = Field(None, description="Original PDF filename")
    extraction_confidence: float | None = Field(
        None, ge=0, le=1, description="Confidence score of the extraction (0-1)"
    )
    notes: str | None = Field(None, description="Additional notes or comments")

    @field_validator("net_total", "tax_amount", "gross_total", "tax_rate", mode="before")
    @classmethod
    def parse_decimal(cls, v: Any) -> Decimal:
        """Parse decimal values, handling German number format"""
        if isinstance(v, str):
            v = v.replace(".", "").replace(",", ".")
        return Decimal(str(v))

    @model_validator(mode="after")
    def validate_dates(self) -> "Invoice":
        """Validate that due_date is not before invoice_date"""
        if self.due_date and self.due_date < self.invoice_date:
            raise ValueError("due_date cannot be before invoice_date")
        return self

    @field_serializer("net_total", "tax_amount", "gross_total", "tax_rate")
    def serialize_decimal(self, value: Decimal, _info: Any) -> float:
        """Serialize Decimal to float for JSON"""
        return float(value)

    @field_serializer("invoice_date", "due_date")
    def serialize_date(self, value: date | None, _info: Any) -> str | None:
        """Serialize date to ISO format string"""
        return value.isoformat() if value else None

    model_config = ConfigDict()
