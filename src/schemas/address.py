"""Address schema for invoice parties"""

from typing import Optional

from pydantic import BaseModel, Field


class Address(BaseModel):
    """Address information for a party (seller or buyer)"""

    street: Optional[str] = Field(None, description="Street address with house number")
    city: Optional[str] = Field(None, description="City name")
    postal_code: Optional[str] = Field(None, description="Postal/ZIP code")
    state: Optional[str] = Field(None, description="State or region code")
    country: str = Field(default="Deutschland", description="Country name")

