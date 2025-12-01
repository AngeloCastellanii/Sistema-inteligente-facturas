"""
Modelos de base de datos para facturas
"""
from sqlalchemy import Column, Integer, String, Float, DateTime, Enum as SQLEnum, Text
from sqlalchemy.sql import func
import enum
from datetime import datetime

from app.database import Base


class InvoiceStatus(str, enum.Enum):
    """Estados de la factura"""
    EN_PROCESO = "EN_PROCESO"
    APROBADO = "APROBADO"
    RECHAZADO = "RECHAZADO"


class Invoice(Base):
    """Modelo de factura"""
    __tablename__ = "invoices"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Datos extraídos
    provider_name = Column(String(255), nullable=True, index=True)
    invoice_number = Column(String(100), nullable=True, index=True)
    issue_date = Column(String(50), nullable=True)
    total_amount = Column(Float, nullable=True)
    taxes = Column(Float, nullable=True)
    due_date = Column(String(50), nullable=True)
    
    # Estado y gestión
    status = Column(
        SQLEnum(InvoiceStatus),
        default=InvoiceStatus.EN_PROCESO,
        nullable=False,
        index=True
    )
    rejection_reason = Column(Text, nullable=True)
    
    # Archivo
    file_path = Column(String(500), nullable=True)
    file_name = Column(String(255), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    def __repr__(self):
        return f"<Invoice(id={self.id}, invoice_number={self.invoice_number}, status={self.status})>"

