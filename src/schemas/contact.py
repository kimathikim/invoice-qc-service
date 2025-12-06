"""Contact person schema"""

from pydantic import BaseModel, Field


class ContactPerson(BaseModel):
    """Contact person information"""

    name: str | None = Field(None, description="Contact person's name")
    phone: str | None = Field(None, description="Direct phone number")
    fax: str | None = Field(None, description="Direct fax number")
    email: str | None = Field(None, description="Direct email address")
