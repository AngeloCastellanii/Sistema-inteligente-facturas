# 📋 Instrucciones Rápidas de Configuración

## ⚡ Inicio Rápido

### 1. Instalar Dependencias del Sistema

**Windows:**
- Descargar e instalar [Tesseract OCR](https://github.com/UB-Mannheim/tesseract/wiki)
- Descargar [Poppler para Windows](http://blog.alivate.com.au/poppler-windows/) y agregar a PATH

**Linux:**
```bash
sudo apt-get update
sudo apt-get install tesseract-ocr tesseract-ocr-spa poppler-utils
```

**macOS:**
```bash
brew install tesseract tesseract-lang poppler
```

### 2. Configurar Entorno Python

```bash
# Crear entorno virtual
python -m venv venv

# Activar (Windows)
venv\Scripts\activate

# Activar (Linux/macOS)
source venv/bin/activate

# Instalar dependencias
pip install -r requirements.txt
```

### 3. Configurar Variables de Entorno

Crear archivo `.env` en la raíz del proyecto con el siguiente contenido:

```env
# Base de Datos
DATABASE_URL=sqlite+aiosqlite:///./facturas.db

# Email (Gmail ejemplo)
MAIL_USERNAME=tu_email@gmail.com
MAIL_PASSWORD=tu_contraseña_de_aplicacion
MAIL_FROM=tu_email@gmail.com
MAIL_PORT=587
MAIL_SERVER=smtp.gmail.com
MAIL_FROM_NAME=Sistema de Gestión de Facturas
MAIL_TLS=True
MAIL_SSL=False
USE_CREDENTIALS=True
VALIDATE_CERTS=True

# API
API_V1_PREFIX=/api/v1
BASE_URL=http://localhost:8000

# OCR (Opcional - solo si Tesseract no está en PATH)
# TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe

# Directorios
UPLOAD_DIR=./data
```

**⚠️ IMPORTANTE para Gmail:**
- No uses tu contraseña normal
- Genera una "Contraseña de aplicación" en: https://myaccount.google.com/apppasswords
- Usa esa contraseña en `MAIL_PASSWORD`

### 4. Inicializar Base de Datos

```bash
python app/scripts/init_db.py
```

O simplemente ejecutar la aplicación (se inicializa automáticamente).

### 5. Ejecutar la Aplicación

```bash
python main.py
```

O:

```bash
uvicorn main:app --reload
```

### 6. Acceder a la API

- **Panel visual para usuarios**: http://localhost:8000
- **Documentación interactiva**: http://localhost:8000/docs
- **Documentación alternativa**: http://localhost:8000/redoc

## 🧪 Probar el Sistema

### Subir una Factura

```bash
curl -X POST "http://localhost:8000/api/v1/upload?recipient_email=destinatario@example.com" \
  -F "file=@ruta/a/tu/factura.pdf"
```

O usar la interfaz de Swagger en `/docs` para subir archivos fácilmente.

### Ver Facturas

```bash
curl http://localhost:8000/api/v1/invoices
```

## 🔍 Verificar Instalación

### Verificar Tesseract

```bash
tesseract --version
```

### Verificar Poppler

```bash
pdftoppm -h
```

## ❗ Problemas Comunes

### "tesseract is not installed"
- Verificar instalación: `tesseract --version`
- En Windows, agregar a PATH o especificar `TESSERACT_CMD` en `.env`

### Error al enviar emails
- Verificar credenciales en `.env`
- Para Gmail, usar "Contraseña de aplicación"
- Verificar firewall/antivirus no bloquea conexiones SMTP

### "Building wheel failed"
- Actualizar pip: `python -m pip install --upgrade pip`
- Instalar compiladores necesarios según tu OS

## 📚 Más Información

Ver `README.md` para documentación completa.

