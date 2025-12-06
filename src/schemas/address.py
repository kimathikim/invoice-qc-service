"""Address schema for invoice parties"""

from pydantic import BaseModel, Field


class Address(BaseModel):
    """Address information for a party (seller or buyer)"""

    street: str | None = Field(None, description="Street address with house number")
    city: str | None = Field(None, description="City name")
    postal_code: str | None = Field(None, description="Postal/ZIP code")
    state: str | None = Field(None, description="State or region code")
    country: str = Field(default="Deutschland", description="Country name")
