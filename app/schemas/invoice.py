"""
Esquemas Pydantic para validación de datos
"""
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from app.models.invoice import InvoiceStatus


class InvoiceCreate(BaseModel):
    """Esquema para crear una factura"""
    provider_name: Optional[str] = None
    invoice_number: Optional[str] = None
    issue_date: Optional[str] = None
    total_amount: Optional[float] = None
    taxes: Optional[float] = None
    due_date: Optional[str] = None
    file_name: Optional[str] = None


class InvoiceUpdate(BaseModel):
    """Esquema para actualizar una factura"""
    provider_name: Optional[str] = None
    invoice_number: Optional[str] = None
    issue_date: Optional[str] = None
    total_amount: Optional[float] = None
    taxes: Optional[float] = None
    due_date: Optional[str] = None
    status: Optional[InvoiceStatus] = None


class InvoiceReject(BaseModel):
    """Esquema para rechazar una factura"""
    reason: str = Field(..., min_length=1, description="Razón del rechazo")


class InvoiceResponse(BaseModel):
    """Esquema de respuesta de factura"""
    id: int
    provider_name: Optional[str]
    invoice_number: Optional[str]
    issue_date: Optional[str]
    total_amount: Optional[float]
    taxes: Optional[float]
    due_date: Optional[str]
    status: InvoiceStatus
    rejection_reason: Optional[str]
    file_name: Optional[str]
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True

