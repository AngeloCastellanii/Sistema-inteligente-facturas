"""
Servicio de envío de emails con templates HTML
"""
from fastapi_mail import FastMail, MessageSchema, ConnectionConfig
from jinja2 import Template
from app.config import settings
from app.schemas.invoice import InvoiceResponse
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class EmailService:
    """Servicio para envío de emails"""
    
    def __init__(self):
        """Inicializar servicio de email"""
        self.conf = ConnectionConfig(
            MAIL_USERNAME=settings.MAIL_USERNAME,
            MAIL_PASSWORD=settings.MAIL_PASSWORD,
            MAIL_FROM=settings.MAIL_FROM,
            MAIL_PORT=settings.MAIL_PORT,
            MAIL_SERVER=settings.MAIL_SERVER,
            MAIL_FROM_NAME=settings.MAIL_FROM_NAME,
            MAIL_STARTTLS=settings.MAIL_TLS,
            MAIL_SSL_TLS=settings.MAIL_SSL,
            USE_CREDENTIALS=settings.USE_CREDENTIALS,
            VALIDATE_CERTS=settings.VALIDATE_CERTS,
            TEMPLATE_FOLDER=None
        )
        self.fastmail = FastMail(self.conf)
    
    def get_approve_url(self, invoice_id: int) -> str:
        """Generar URL de aprobación"""
        return f"{settings.BASE_URL}{settings.API_V1_PREFIX}/invoices/{invoice_id}/approve"
    
    def get_reject_url(self, invoice_id: int) -> str:
        """Generar URL de rechazo"""
        return f"{settings.BASE_URL}{settings.API_V1_PREFIX}/invoices/{invoice_id}/reject"
    
    def render_invoice_email_template(self, invoice: InvoiceResponse) -> str:
        """
        Renderizar template HTML para email de factura
        
        Args:
            invoice: Datos de la factura
            
        Returns:
            HTML renderizado
        """
        template_str = """
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Nueva Factura Requiere Revisión</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            line-height: 1.6;
            color: #333;
            max-width: 600px;
            margin: 0 auto;
            padding: 20px;
        }
        .header {
            background-color: #4CAF50;
            color: white;
            padding: 20px;
            text-align: center;
            border-radius: 5px 5px 0 0;
        }
        .content {
            background-color: #f9f9f9;
            padding: 20px;
            border: 1px solid #ddd;
        }
        table {
            width: 100%;
            border-collapse: collapse;
            margin: 20px 0;
            background-color: white;
        }
        th, td {
            padding: 12px;
            text-align: left;
            border-bottom: 1px solid #ddd;
        }
        th {
            background-color: #4CAF50;
            color: white;
            font-weight: bold;
        }
        .actions {
            margin-top: 30px;
            text-align: center;
        }
        .btn {
            display: inline-block;
            padding: 12px 30px;
            margin: 10px;
            text-decoration: none;
            border-radius: 5px;
            font-weight: bold;
            transition: background-color 0.3s;
        }
        .btn-approve {
            background-color: #4CAF50;
            color: white;
        }
        .btn-approve:hover {
            background-color: #45a049;
        }
        .btn-reject {
            background-color: #f44336;
            color: white;
        }
        .btn-reject:hover {
            background-color: #da190b;
        }
        .footer {
            margin-top: 20px;
            padding: 10px;
            text-align: center;
            color: #666;
            font-size: 12px;
        }
        .status {
            display: inline-block;
            padding: 5px 15px;
            border-radius: 3px;
            font-weight: bold;
        }
        .status-en-proceso {
            background-color: #ff9800;
            color: white;
        }
    </style>
</head>
<body>
    <div class="header">
        <h1>📄 Nueva Factura Requiere Revisión</h1>
    </div>
    <div class="content">
        <p>Se ha recibido una nueva factura que requiere su revisión y aprobación.</p>
        
        <h2>Datos Extraídos de la Factura</h2>
        <table>
            <tr>
                <th>Campo</th>
                <th>Valor</th>
            </tr>
            <tr>
                <td><strong>ID Factura</strong></td>
                <td>{{ invoice.id }}</td>
            </tr>
            <tr>
                <td><strong>Proveedor</strong></td>
                <td>{{ invoice.provider_name or 'No detectado' }}</td>
            </tr>
            <tr>
                <td><strong>Número de Factura</strong></td>
                <td>{{ invoice.invoice_number or 'No detectado' }}</td>
            </tr>
            <tr>
                <td><strong>Fecha de Emisión</strong></td>
                <td>{{ invoice.issue_date or 'No detectado' }}</td>
            </tr>
            <tr>
                <td><strong>Monto Total</strong></td>
                <td>
                    {% if invoice.total_amount %}
                        ${{ "%.2f"|format(invoice.total_amount) }}
                    {% else %}
                        No detectado
                    {% endif %}
                </td>
            </tr>
            <tr>
                <td><strong>Impuestos</strong></td>
                <td>
                    {% if invoice.taxes %}
                        ${{ "%.2f"|format(invoice.taxes) }}
                    {% else %}
                        No detectado
                    {% endif %}
                </td>
            </tr>
            <tr>
                <td><strong>Fecha de Vencimiento</strong></td>
                <td>{{ invoice.due_date or 'No detectado' }}</td>
            </tr>
            <tr>
                <td><strong>Estado</strong></td>
                <td>
                    <span class="status status-en-proceso">{{ invoice.status.value }}</span>
                </td>
            </tr>
        </table>
        
        <div class="actions">
            <a href="{{ approve_url }}" class="btn btn-approve">✅ APROBAR</a>
            <a href="{{ reject_url }}" class="btn btn-reject">❌ RECHAZAR</a>
        </div>
        
        <div class="footer">
            <p>Este es un email automático del Sistema de Gestión de Facturas.</p>
            <p>Si no puede hacer clic en los botones, copie y pegue estos enlaces en su navegador:</p>
            <p>Aprobar: {{ approve_url }}</p>
            <p>Rechazar: {{ reject_url }}</p>
        </div>
    </div>
</body>
</html>
        """
        
        template = Template(template_str)
        return template.render(
            invoice=invoice,
            approve_url=self.get_approve_url(invoice.id),
            reject_url=self.get_reject_url(invoice.id)
        )
    
    async def send_invoice_notification(self, invoice: InvoiceResponse, recipient: str):
        """
        Enviar email de notificación de nueva factura
        
        Args:
            invoice: Datos de la factura
            recipient: Email del destinatario
        """
        try:
            html_content = self.render_invoice_email_template(invoice)
            
            message = MessageSchema(
                subject=f"Nueva Factura #{invoice.id} - Requiere Revisión",
                recipients=[recipient],
                body=html_content,
                subtype="html"
            )
            
            await self.fastmail.send_message(message)
            logger.info(f"Email enviado exitosamente para factura {invoice.id} a {recipient}")
        except Exception as e:
            logger.error(f"Error al enviar email: {str(e)}")
            raise

