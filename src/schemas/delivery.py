"""Delivery information schema"""

from datetime import date
from typing import Optional

from pydantic import BaseModel, Field

from src.schemas.address import Address


class DeliveryInfo(BaseModel):
    """Delivery information"""

    address: Optional[Address] = Field(None, description="Delivery address if different from buyer")
    department: Optional[str] = Field(None, description="Department name")
    desired_date: Optional[date] = Field(None, description="Requested delivery date")
    terms: Optional[str] = Field(None, description="Delivery terms/conditions")

