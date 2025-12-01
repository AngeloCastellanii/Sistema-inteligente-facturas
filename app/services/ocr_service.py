"""
Servicio de OCR para extracción de datos de facturas (Corregido)
"""
import re
import pytesseract
from pdf2image import convert_from_bytes
from PIL import Image
import io
from typing import Dict, Optional
import logging

logger = logging.getLogger(__name__)

class OCRService:
    """Servicio para procesamiento OCR y extracción de datos"""
    
    def __init__(self, tesseract_cmd: Optional[str] = None):
        if tesseract_cmd:
            pytesseract.pytesseract.tesseract_cmd = tesseract_cmd
    
    def preprocess_image(self, image: Image.Image) -> Image.Image:
        # Convertir a escala de grises
        if image.mode != 'L':
            image = image.convert('L')
        
        # Mejorar contraste
        from PIL import ImageEnhance
        enhancer = ImageEnhance.Contrast(image)
        image = enhancer.enhance(1.5)
        
        return image
    
    def extract_text_from_image(self, image: Image.Image) -> str:
        processed_image = self.preprocess_image(image)
        # -- CORRECCIÓN: Agregamos configuración para mantener el layout --
        custom_config = r'--oem 3 --psm 6' 
        text = pytesseract.image_to_string(processed_image, lang='spa+eng', config=custom_config)
        return text
    
    def extract_text_from_pdf(self, pdf_bytes: bytes) -> str:
        try:
            images = convert_from_bytes(pdf_bytes, dpi=300)
            all_text = []
            for image in images:
                text = self.extract_text_from_image(image)
                all_text.append(text)
            return "\n".join(all_text)
        except Exception as e:
            logger.error(f"Error al convertir PDF: {str(e)}")
            return ""
    
    def normalize_amount(self, amount_str: str) -> Optional[float]:
        """Normalizar monto a float de forma segura"""
        if not amount_str:
            return None
        
        try:
            # Limpieza básica
            clean_str = amount_str.replace('$', '').replace('€', '').replace('USD', '').strip()
            
            # --- AQUÍ ESTABA EL ERROR ---
            # Solución: Verificamos que la longitud sea suficiente antes de buscar índices negativos
            if ',' in clean_str and '.' in clean_str:
                comma_pos = clean_str.rfind(',')
                dot_pos = clean_str.rfind('.')
                if comma_pos > dot_pos: # Formato Europeo 1.000,00
                    clean_str = clean_str.replace('.', '').replace(',', '.')
                else: # Formato Americano 1,000.00
                    clean_str = clean_str.replace(',', '')
            
            elif ',' in clean_str:
                # Si solo hay coma, verificamos si es decimal
                # CORRECCIÓN: Agregamos "len(clean_str) >= 3" para evitar el crash
                if clean_str.count(',') == 1 and len(clean_str) >= 3 and clean_str[-3] == ',':
                    clean_str = clean_str.replace(',', '.')
                else:
                    clean_str = clean_str.replace(',', '')
            
            # Limpiar todo lo que no sea número o punto
            clean_str = re.sub(r'[^\d.]', '', clean_str)
            
            return float(clean_str)
        except Exception as e:
            logger.warning(f"Error al normalizar monto '{amount_str}': {str(e)}")
            return None

    def extract_invoice_data(self, text: str) -> Dict[str, Optional[str]]:
        """Extraer datos de factura de forma robusta"""
        
        # DEBUG: Ver qué está leyendo la IA
        print("--- TEXTO LEÍDO POR TESSERACT ---")
        print(text)
        print("-----------------------------------")

        data = {
            'provider_name': None,
            'invoice_number': None,
            'issue_date': None,
            'total_amount': None,
            'taxes': None,
            'due_date': None
        }
        
        if not text:
            return data

        text_upper = text.upper()
        lines = text.split('\n')
        
        # 1. Extraer Número de Factura
        try:
            invoice_patterns = [
                r'(?:FACTURA|INVOICE|RECIBO|DOC)[\s:N°º#.-]*(\d{3,}[-]?\d*)', # Mejorado
                r'N°[\s:]*(\d+)',
                r'FAC[-: ]+(\d+)'
            ]
            for pattern in invoice_patterns:
                match = re.search(pattern, text_upper, re.IGNORECASE)
                if match:
                    data['invoice_number'] = match.group(1).strip()
                    break
        except Exception as e:
            logger.error(f"Error extrayendo factura: {e}")

        # 2. Extraer Proveedor
        try:
            for i, line in enumerate(lines[:10]):
                line = line.strip()
                if 3 < len(line) < 50: # Filtro de longitud
                    # Evitar palabras clave comunes
                    if not any(x in line.upper() for x in ['FACTURA', 'FECHA', 'RUC', 'RIF', 'NIT', 'TEL']):
                        # Si está en mayúsculas o inicio mayúscula
                        if line.isupper() or line.istitle():
                            data['provider_name'] = line
                            break
        except Exception as e:
            logger.error(f"Error extrayendo proveedor: {e}")

        # 3. Extraer Fechas
        try:
            date_patterns = [
                r'(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})',
                r'(\d{4}[/-]\d{1,2}[/-]\d{1,2})'
            ]
            dates_found = []
            for pattern in date_patterns:
                matches = re.findall(pattern, text)
                dates_found.extend(matches)
            
            if dates_found:
                data['issue_date'] = dates_found[0]
                if len(dates_found) > 1:
                    data['due_date'] = dates_found[-1]
        except Exception as e:
            logger.error(f"Error extrayendo fechas: {e}")

        # 4. Extraer Montos (Total e Impuestos)
        try:
            # TOTAL
            total_patterns = [
                r'(?:TOTAL|PAGAR|NETO)[\s:.$]*([\d.,]+)', # Regex simplificado pero potente
                r'[\$]([\d.,]+)'
            ]
            for pattern in total_patterns:
                # Buscamos todas las coincidencias y tomamos la última (usualmente el total está al final)
                matches = re.findall(pattern, text_upper)
                if matches:
                    # Probamos desde el último encontrado hacia atrás
                    for amount in reversed(matches):
                        val = self.normalize_amount(amount)
                        if val and val > 0:
                            data['total_amount'] = val
                            break
                    if data['total_amount']: break
            
            # IMPUESTOS
            tax_patterns = [
                r'(?:IVA|TAX|IMPUESTO)[\s:.$%]*([\d.,]+)'
            ]
            for pattern in tax_patterns:
                matches = re.findall(pattern, text_upper)
                if matches:
                    data['taxes'] = self.normalize_amount(matches[-1]) # Asumimos el último IVA encontrado
        except Exception as e:
            logger.error(f"Error extrayendo montos: {e}")
        
        return data
    
    async def process_file(self, file_bytes: bytes, filename: str) -> Dict[str, Optional[str]]:
        try:
            text = ""
            if filename.lower().endswith('.pdf'):
                text = self.extract_text_from_pdf(file_bytes)
            elif filename.lower().endswith(('.png', '.jpg', '.jpeg', '.tiff', '.bmp', '.webp')):
                image = Image.open(io.BytesIO(file_bytes))
                text = self.extract_text_from_image(image)
            else:
                return {} # Retornar vacío en vez de romper
            
            return self.extract_invoice_data(text)
        except Exception as e:
            logger.error(f"Error fatal procesando archivo: {e}")
            return {}

            
