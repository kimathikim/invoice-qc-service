"""Contact person schema"""

from typing import Optional

from pydantic import BaseModel, Field


class ContactPerson(BaseModel):
    """Contact person information"""

    name: Optional[str] = Field(None, description="Contact person's name")
    phone: Optional[str] = Field(None, description="Direct phone number")
    fax: Optional[str] = Field(None, description="Direct fax number")
    email: Optional[str] = Field(None, description="Direct email address")

