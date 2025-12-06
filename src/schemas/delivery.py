"""Delivery information schema"""

from datetime import date

from pydantic import BaseModel, Field

from src.schemas.address import Address


class DeliveryInfo(BaseModel):
    """Delivery information"""

    address: Address | None = Field(None, description="Delivery address if different from buyer")
    department: str | None = Field(None, description="Department name")
    desired_date: date | None = Field(None, description="Requested delivery date")
    terms: str | None = Field(None, description="Delivery terms/conditions")
