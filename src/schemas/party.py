"""Party schema for seller and buyer information"""

from typing import Optional

from pydantic import BaseModel, Field

from src.schemas.address import Address


class Party(BaseModel):
    """Information about a business party. Seller or Buyer"""

    name: str = Field(..., description="Company or organization name")
    trading_name: Optional[str] = Field(
        None, description="Trading/operating name if different from legal name"
    )
    address: Address = Field(..., description="Party's address")
    tax_id: Optional[str] = Field(None, description="Tax identification number (e.g., VAT ID)")
    fax: Optional[str] = Field(None, description="Fax number")
    phone: Optional[str] = Field(None, description="Phone number")
    email: Optional[str] = Field(None, description="Email address")

