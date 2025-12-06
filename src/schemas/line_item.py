"""Line item schema for invoice line items"""

from decimal import Decimal
from typing import Any, Optional

from pydantic import BaseModel, Field, field_validator


class LineItem(BaseModel):
    """Individual line item on the invoice"""

    position: int = Field(..., ge=1, description="Line item position number (1-indexed)")
    description: str = Field(..., min_length=1, description="Article/product description")
    supplier_article_number: Optional[str] = Field(
        None, description="Supplier's article/SKU number"
    )
    internal_material_number: Optional[str] = Field(
        None, description="Buyer's internal material number"
    )
    cost_center: Optional[str] = Field(None, description="Cost center code for accounting")
    quantity: Decimal = Field(..., gt=0, description="Quantity ordered")
    unit: str = Field(..., description="Unit of measure (e.g.'kg')")
    unit_price: Decimal = Field(..., ge=0, description="Price per unit")
    unit_conversion: Optional[str] = Field(
        None, description="Unit conversion info"
    )
    line_total: Decimal = Field(..., ge=0, description="Total for this line item")

    @field_validator("quantity", "unit_price", "line_total", mode="before")
    @classmethod
    def parse_decimal(cls, v: Any) -> Decimal:
        """Parse decimal values, handling german number format(comma as decimal separator)"""
        if isinstance(v, str):
            v = v.replace(".", "").replace(",", ".")
        return Decimal(str(v))

