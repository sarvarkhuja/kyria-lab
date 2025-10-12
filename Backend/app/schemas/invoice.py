from pydantic import BaseModel, Field, field_validator
from datetime import date, datetime
from typing import Optional
from app.models.invoice import InvoiceStatus


class InvoiceBase(BaseModel):
    """Base invoice schema with common fields"""
    invoice_number: str = Field(..., min_length=1, max_length=100, description="Unique invoice number")
    client_name: str = Field(..., min_length=1, max_length=255, description="Client name")
    issue_date: date = Field(..., description="Invoice issue date")
    due_date: date = Field(..., description="Invoice due date")
    amount: float = Field(..., gt=0, description="Invoice amount (must be positive)")
    status: InvoiceStatus = Field(default=InvoiceStatus.DRAFT, description="Invoice status")
    notes: Optional[str] = Field(None, max_length=1000, description="Optional notes")

    @field_validator('due_date')
    @classmethod
    def validate_due_date(cls, v: date, info) -> date:
        """Validate that due_date is not before issue_date"""
        if 'issue_date' in info.data and v < info.data['issue_date']:
            raise ValueError('due_date must be equal to or after issue_date')
        return v


class InvoiceCreate(InvoiceBase):
    """Schema for creating a new invoice"""
    pass


class InvoiceUpdate(BaseModel):
    """Schema for updating an invoice"""
    invoice_number: Optional[str] = Field(None, min_length=1, max_length=100)
    client_name: Optional[str] = Field(None, min_length=1, max_length=255)
    issue_date: Optional[date] = None
    due_date: Optional[date] = None
    amount: Optional[float] = Field(None, gt=0)
    status: Optional[InvoiceStatus] = None
    notes: Optional[str] = Field(None, max_length=1000)

    @field_validator('due_date')
    @classmethod
    def validate_due_date(cls, v: Optional[date], info) -> Optional[date]:
        """Validate that due_date is not before issue_date"""
        if v is not None and 'issue_date' in info.data and info.data['issue_date'] is not None:
            if v < info.data['issue_date']:
                raise ValueError('due_date must be equal to or after issue_date')
        return v


class InvoiceResponse(InvoiceBase):
    """Schema for invoice response"""
    id: int
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class InvoiceListResponse(BaseModel):
    """Schema for paginated invoice list response"""
    total: int
    invoices: list[InvoiceResponse]

    class Config:
        from_attributes = True
