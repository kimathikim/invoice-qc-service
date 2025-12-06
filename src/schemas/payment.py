"""Payment terms schema"""

from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field


class PaymentTerms(BaseModel):
    """Payment terms and conditions"""

    description: str | None = Field(None, description="Payment terms description")
    discount_days: int | None = Field(
        None, ge=0, description="Number of days for early payment discount"
    )
    discount_percentage: Decimal | None = Field(
        None, ge=0, le=100, description="Early payment discount percentage"
    )
    due_days: int | None = Field(None, ge=0, description="Number of days until payment is due")
    due_date: date | None = Field(None, description="Explicit due date if specified")
