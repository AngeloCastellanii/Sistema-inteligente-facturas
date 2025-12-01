"""
Endpoints de la API para gestión de facturas
"""
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Query, status, Form
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List, Optional
import aiofiles
import os
from datetime import datetime

from app.database import get_db
from app.models.invoice import Invoice, InvoiceStatus
from app.schemas.invoice import InvoiceResponse, InvoiceReject
from app.services.ocr_service import OCRService
from app.services.email_service import EmailService
from app.config import settings
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix=settings.API_V1_PREFIX, tags=["invoices"])

# Instancias de servicios
ocr_service = OCRService(tesseract_cmd=settings.TESSERACT_CMD)
email_service = EmailService()


@router.post("/upload", response_model=InvoiceResponse, status_code=status.HTTP_201_CREATED)
async def upload_invoice(
    file: UploadFile = File(...),
    recipient_email: str = Query(..., description="Email del destinatario para notificaciones"),
    db: AsyncSession = Depends(get_db)
):
    """
    Subir y procesar una factura (PDF o imagen)
    
    - Recibe archivo
    - Procesa OCR
    - Guarda en base de datos
    - Envía email de notificación
    """
    try:
        # Leer archivo
        file_bytes = await file.read()
        
        # Guardar archivo en disco
        os.makedirs(settings.UPLOAD_DIR, exist_ok=True)
        file_path = os.path.join(settings.UPLOAD_DIR, f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{file.filename}")
        
        async with aiofiles.open(file_path, 'wb') as f:
            await f.write(file_bytes)
        
        # Procesar OCR
        logger.info(f"Procesando OCR para archivo: {file.filename}")
        extracted_data = await ocr_service.process_file(file_bytes, file.filename)
        
        # Crear registro en base de datos
        invoice = Invoice(
            provider_name=extracted_data.get('provider_name'),
            invoice_number=extracted_data.get('invoice_number'),
            issue_date=extracted_data.get('issue_date'),
            total_amount=extracted_data.get('total_amount'),
            taxes=extracted_data.get('taxes'),
            due_date=extracted_data.get('due_date'),
            file_path=file_path,
            file_name=file.filename,
            status=InvoiceStatus.EN_PROCESO
        )
        
        db.add(invoice)
        await db.commit()
        await db.refresh(invoice)
        
        logger.info(f"Factura creada con ID: {invoice.id}")
        
        # Convertir a schema de respuesta
        invoice_response = InvoiceResponse.model_validate(invoice)
        
        # Enviar email de notificación
        try:
            await email_service.send_invoice_notification(invoice_response, recipient_email)
        except Exception as e:
            logger.error(f"Error al enviar email, pero factura guardada: {str(e)}")
        
        return invoice_response
        
    except Exception as e:
        logger.error(f"Error al procesar factura: {str(e)}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al procesar factura: {str(e)}"
        )


@router.get("/invoices", response_model=List[InvoiceResponse])
async def list_invoices(
    status_filter: Optional[InvoiceStatus] = Query(None, alias="status"),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=1000),
    db: AsyncSession = Depends(get_db)
):
    """
    Listar facturas con filtros opcionales
    
    - Filtro por estado
    - Paginación
    """
    query = select(Invoice)
    
    if status_filter:
        query = query.where(Invoice.status == status_filter)
    
    query = query.order_by(Invoice.created_at.desc()).offset(skip).limit(limit)
    
    result = await db.execute(query)
    invoices = result.scalars().all()
    
    return [InvoiceResponse.model_validate(inv) for inv in invoices]


@router.get("/invoices/{invoice_id}", response_model=InvoiceResponse)
async def get_invoice(
    invoice_id: int,
    db: AsyncSession = Depends(get_db)
):
    """Obtener una factura por ID"""
    result = await db.execute(select(Invoice).where(Invoice.id == invoice_id))
    invoice = result.scalar_one_or_none()
    
    if not invoice:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Factura con ID {invoice_id} no encontrada"
        )
    
    return InvoiceResponse.model_validate(invoice)


@router.get("/invoices/{invoice_id}/approve", response_class=HTMLResponse)
async def approve_invoice(
    invoice_id: int,
    db: AsyncSession = Depends(get_db)
):
    """
    Aprobar una factura (endpoint accesible desde email)
    
    Retorna una página HTML de confirmación
    """
    result = await db.execute(select(Invoice).where(Invoice.id == invoice_id))
    invoice = result.scalar_one_or_none()
    
    if not invoice:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Factura con ID {invoice_id} no encontrada"
        )
    
    if invoice.status == InvoiceStatus.APROBADO:
        return HTMLResponse(content=f"""
        <html>
            <head><title>Factura Ya Aprobada</title></head>
            <body style="font-family: Arial; text-align: center; padding: 50px;">
                <h1>✅ Factura #{invoice_id} ya está aprobada</h1>
                <p>Esta factura ya fue aprobada anteriormente.</p>
                <a href="/api/v1/invoices">Volver a la lista</a>
            </body>
        </html>
        """)
    
    # Cambiar estado a aprobado
    invoice.status = InvoiceStatus.APROBADO
    invoice.rejection_reason = None
    await db.commit()
    
    logger.info(f"Factura {invoice_id} aprobada")
    
    return HTMLResponse(content=f"""
    <html>
        <head>
            <title>Factura Aprobada</title>
            <style>
                body {{
                    font-family: Arial, sans-serif;
                    text-align: center;
                    padding: 50px;
                    background-color: #f0f0f0;
                }}
                .container {{
                    background-color: white;
                    padding: 30px;
                    border-radius: 10px;
                    box-shadow: 0 2px 10px rgba(0,0,0,0.1);
                    max-width: 500px;
                    margin: 0 auto;
                }}
                .success {{
                    color: #4CAF50;
                    font-size: 48px;
                    margin-bottom: 20px;
                }}
                a {{
                    display: inline-block;
                    margin-top: 20px;
                    padding: 10px 20px;
                    background-color: #4CAF50;
                    color: white;
                    text-decoration: none;
                    border-radius: 5px;
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="success">✅</div>
                <h1>Factura Aprobada Exitosamente</h1>
                <p>La factura #{invoice_id} ha sido aprobada.</p>
                <a href="/api/v1/invoices">Ver todas las facturas</a>
            </div>
        </body>
    </html>
    """)


@router.get("/invoices/{invoice_id}/reject", response_class=HTMLResponse)
async def reject_invoice_form(invoice_id: int):
    """
    Mostrar formulario para rechazar factura (accesible desde email)
    """
    return HTMLResponse(content=f"""
    <html>
        <head>
            <title>Rechazar Factura</title>
            <style>
                body {{
                    font-family: Arial, sans-serif;
                    max-width: 600px;
                    margin: 50px auto;
                    padding: 20px;
                    background-color: #f0f0f0;
                }}
                .container {{
                    background-color: white;
                    padding: 30px;
                    border-radius: 10px;
                    box-shadow: 0 2px 10px rgba(0,0,0,0.1);
                }}
                h1 {{
                    color: #f44336;
                }}
                form {{
                    margin-top: 20px;
                }}
                label {{
                    display: block;
                    margin-bottom: 10px;
                    font-weight: bold;
                }}
                textarea {{
                    width: 100%;
                    padding: 10px;
                    border: 1px solid #ddd;
                    border-radius: 5px;
                    min-height: 100px;
                    font-family: Arial, sans-serif;
                }}
                button {{
                    background-color: #f44336;
                    color: white;
                    padding: 12px 30px;
                    border: none;
                    border-radius: 5px;
                    cursor: pointer;
                    font-size: 16px;
                    margin-top: 10px;
                }}
                button:hover {{
                    background-color: #da190b;
                }}
                .cancel {{
                    display: inline-block;
                    margin-left: 10px;
                    padding: 12px 30px;
                    background-color: #666;
                    color: white;
                    text-decoration: none;
                    border-radius: 5px;
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <h1>❌ Rechazar Factura #{invoice_id}</h1>
                <p>Por favor, proporcione la razón del rechazo:</p>
                <form action="/api/v1/invoices/{invoice_id}/reject" method="post">
                    <label for="reason">Razón del Rechazo:</label>
                    <textarea id="reason" name="reason" required placeholder="Ej: Datos incorrectos, factura duplicada, etc."></textarea>
                    <button type="submit">Rechazar Factura</button>
                    <a href="/api/v1/invoices" class="cancel">Cancelar</a>
                </form>
            </div>
        </body>
    </html>
    """)


@router.post("/invoices/{invoice_id}/reject", response_class=HTMLResponse)
async def reject_invoice(
    invoice_id: int,
    reason: str = Form(...),
    db: AsyncSession = Depends(get_db)
):
    """
    Rechazar una factura con razón (desde formulario HTML)
    """
    result = await db.execute(select(Invoice).where(Invoice.id == invoice_id))
    invoice = result.scalar_one_or_none()
    
    if not invoice:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Factura con ID {invoice_id} no encontrada"
        )
    
    if invoice.status == InvoiceStatus.RECHAZADO:
        return HTMLResponse(content=f"""
        <html>
            <head><title>Factura Ya Rechazada</title></head>
            <body style="font-family: Arial; text-align: center; padding: 50px;">
                <h1>❌ Factura #{invoice_id} ya está rechazada</h1>
                <p>Esta factura ya fue rechazada anteriormente.</p>
                <a href="/api/v1/invoices">Volver a la lista</a>
            </body>
        </html>
        """)
    
    # Cambiar estado a rechazado
    invoice.status = InvoiceStatus.RECHAZADO
    invoice.rejection_reason = reason
    await db.commit()
    
    logger.info(f"Factura {invoice_id} rechazada. Razón: {reason}")
    
    return HTMLResponse(content=f"""
    <html>
        <head>
            <title>Factura Rechazada</title>
            <style>
                body {{
                    font-family: Arial, sans-serif;
                    text-align: center;
                    padding: 50px;
                    background-color: #f0f0f0;
                }}
                .container {{
                    background-color: white;
                    padding: 30px;
                    border-radius: 10px;
                    box-shadow: 0 2px 10px rgba(0,0,0,0.1);
                    max-width: 500px;
                    margin: 0 auto;
                }}
                .error {{
                    color: #f44336;
                    font-size: 48px;
                    margin-bottom: 20px;
                }}
                a {{
                    display: inline-block;
                    margin-top: 20px;
                    padding: 10px 20px;
                    background-color: #666;
                    color: white;
                    text-decoration: none;
                    border-radius: 5px;
                }}
            </style>
        </head>
        <body>
            <div class="container">
                <div class="error">❌</div>
                <h1>Factura Rechazada</h1>
                <p>La factura #{invoice_id} ha sido rechazada.</p>
                <p><strong>Razón:</strong> {reason}</p>
                <a href="/api/v1/invoices">Ver todas las facturas</a>
            </div>
        </body>
    </html>
    """)


# Endpoint adicional para rechazar desde JSON (API)
@router.post("/invoices/{invoice_id}/reject-json", response_model=InvoiceResponse)
async def reject_invoice_json(
    invoice_id: int,
    reject_data: InvoiceReject,
    db: AsyncSession = Depends(get_db)
):
    """
    Rechazar factura desde API con JSON
    """
    result = await db.execute(select(Invoice).where(Invoice.id == invoice_id))
    invoice = result.scalar_one_or_none()
    
    if not invoice:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Factura con ID {invoice_id} no encontrada"
        )
    
    invoice.status = InvoiceStatus.RECHAZADO
    invoice.rejection_reason = reject_data.reason
    await db.commit()
    await db.refresh(invoice)
    
    logger.info(f"Factura {invoice_id} rechazada vía API. Razón: {reject_data.reason}")
    
    return InvoiceResponse.model_validate(invoice)

