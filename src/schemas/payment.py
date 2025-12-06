"""Payment terms schema"""

from datetime import date
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, Field


class PaymentTerms(BaseModel):
    """Payment terms and conditions"""

    description: Optional[str] = Field(None, description="Payment terms description")
    discount_days: Optional[int] = Field(
        None, ge=0, description="Number of days for early payment discount"
    )
    discount_percentage: Optional[Decimal] = Field(
        None, ge=0, le=100, description="Early payment discount percentage"
    )
    due_days: Optional[int] = Field(None, ge=0, description="Number of days until payment is due")
    due_date: Optional[date] = Field(None, description="Explicit due date if specified")

