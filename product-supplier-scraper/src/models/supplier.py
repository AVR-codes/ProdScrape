"""
Data models for the product supplier scraper.
"""
from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field, validator


class Supplier(BaseModel):
    """
    Pydantic model representing a supplier with validation.
    """
    company_name: str = Field(..., min_length=1,
                              description="Name of the supplier company")
    product: str = Field(..., min_length=1,
                         description="Product or service offered")
    city: Optional[str] = Field(
        None, description="City where supplier is located")
    state: Optional[str] = Field(
        None, description="State where supplier is located")
    website: Optional[str] = Field(None, description="Company website URL")
    email: Optional[str] = Field(
        None, description="Contact email address")
    phone: Optional[str] = Field(None, description="Contact phone number")
    contact_person: Optional[str] = Field(
        None, description="Name of the contact person")
    full_address: Optional[str] = Field(
        None, description="Complete address of the company")
    source: str = Field(..., min_length=1,
                        description="Website source where data was scraped from")
    scraped_date: datetime = Field(
        default_factory=datetime.now, description="Timestamp when data was scraped")

    @validator('phone')
    def validate_phone(cls, v):
        """Validate phone number format - more flexible for real-world data."""
        if not v or not v.strip():
            return None  # Return None for empty strings
        # Remove common phone number formatting
        cleaned = ''.join(filter(str.isdigit, v))
        if len(cleaned) < 10:
            # Don't raise error, just return None for invalid phones
            return None
        return v

    @validator('email')
    def validate_email(cls, v):
        """Validate email format - more flexible for real-world data."""
        if not v or not v.strip():
            return None  # Return None for empty strings
        # Basic email validation without strict EmailStr requirement
        if '@' not in v or '.' not in v.split('@')[-1]:
            return None  # Return None for invalid emails
        return v.strip()

    @validator('website')
    def validate_website(cls, v):
        """Validate website URL - more flexible for real-world data."""
        if not v or not v.strip():
            return None  # Return None for empty strings
        # Basic URL validation without strict HttpUrl requirement
        v = v.strip()
        if not (v.startswith('http://') or v.startswith('https://')):
            if '.' in v:  # Looks like a domain
                v = 'http://' + v
            else:
                return None  # Invalid URL
        return v

    @validator('company_name', 'product')
    def validate_required_strings(cls, v):
        """Ensure required string fields are not empty or whitespace only."""
        if not v or not v.strip():
            raise ValueError(
                'This field cannot be empty or contain only whitespace')
        return v.strip()

    def to_dict(self) -> dict:
        """
        Convert the Supplier model to a dictionary for CSV export.

        Returns:
            dict: Dictionary representation of the supplier data
        """
        data = {
            'company_name': self.company_name,
            'product': self.product,
            'city': self.city,
            'state': self.state,
            'website': str(self.website) if self.website else None,
            'email': self.email,
            'phone': self.phone,
            'source': self.source,
            'scraped_date': self.scraped_date.isoformat()
        }
        return data

    class Config:
        """Pydantic configuration."""
        # Allow validation of datetime objects
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
        # Example for documentation
        json_schema_extra = {
            "example": {
                "company_name": "ABC Manufacturing Co.",
                "product": "Industrial Machinery Parts",
                "city": "Mumbai",
                "state": "Maharashtra",
                "website": "https://www.abcmanufacturing.com",
                "email": "contact@abcmanufacturing.com",
                "phone": "+91-22-12345678",
                "source": "indiamart"
            }
        }
