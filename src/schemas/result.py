"""Invoice extraction result schema"""

from typing import Any, Optional

from pydantic import BaseModel, Field

from src.schemas.invoice import Invoice


class InvoiceExtractionResult(BaseModel):
    """Result of invoice extraction with validation status"""

    invoice: Optional[Invoice] = Field(None, description="Extracted invoice data")
    is_valid: bool = Field(..., description="Whether the extraction passed all validations")
    errors: list[str] = Field(default_factory=list, description="List of validation errors")
    warnings: list[str] = Field(default_factory=list, description="List of validation warnings")
    extraction_metadata: dict[str, Any] = Field(
        default_factory=dict, description="Additional extraction metadata"
    )

