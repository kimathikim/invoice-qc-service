"""Party schema for seller and buyer information"""

from pydantic import BaseModel, Field

from src.schemas.address import Address


class Party(BaseModel):
    """Information about a business party. Seller or Buyer"""

    name: str = Field(..., description="Company or organization name")
    trading_name: str | None = Field(
        None, description="Trading/operating name if different from legal name"
    )
    address: Address = Field(..., description="Party's address")
    tax_id: str | None = Field(None, description="Tax identification number (e.g., VAT ID)")
    fax: str | None = Field(None, description="Fax number")
    phone: str | None = Field(None, description="Phone number")
    email: str | None = Field(None, description="Email address")
