# Sistema Inteligente de Gestión de Facturas

Sistema completo para procesamiento OCR de facturas, gestión de estados y notificaciones por email interactivas.

## 🚀 Características

- **Procesamiento OCR**: Extracción automática de datos de facturas (PDF e imágenes)
- **Gestión de Estados**: Sistema de aprobación/rechazo de facturas
- **Notificaciones por Email**: Emails interactivos con botones de acción
- **API REST**: Endpoints completos para gestión de facturas
- **Base de Datos**: SQLAlchemy con SQLite (fácil migración a PostgreSQL)

## 📋 Requisitos Previos

### Software Necesario

1. **Python 3.8+**
2. **Tesseract OCR**
   - **Windows**: Descargar desde [GitHub Tesseract](https://github.com/UB-Mannheim/tesseract/wiki) e instalar
   - **Linux**: `sudo apt-get install tesseract-ocr tesseract-ocr-spa`
   - **macOS**: `brew install tesseract tesseract-lang`

3. **Poppler** (para procesamiento de PDFs)
   - **Windows**: Descargar desde [Poppler Windows](http://blog.alivate.com.au/poppler-windows/) y agregar a PATH
   - **Linux**: `sudo apt-get install poppler-utils`
   - **macOS**: `brew install poppler`

## 📦 Instalación

### 1. Clonar o descargar el proyecto

```bash
cd proyecto_4
```

### 2. Crear entorno virtual

```bash
python -m venv venv
```

### 3. Activar entorno virtual

**Windows:**
```bash
venv\Scripts\activate
```

**Linux/macOS:**
```bash
source venv/bin/activate
```

### 4. Instalar dependencias

```bash
pip install -r requirements.txt
```

### 5. Configurar variables de entorno

Copiar el archivo de ejemplo y editar con tus valores:

```bash
copy .env.example .env
```

Editar `.env` con tus credenciales de email:

```env
MAIL_USERNAME=tu_email@gmail.com
MAIL_PASSWORD=tu_contraseña_de_aplicacion
MAIL_FROM=tu_email@gmail.com
```

**Nota para Gmail**: Necesitarás usar una "Contraseña de aplicación" en lugar de tu contraseña normal. Generarla en: [Google Account Security](https://myaccount.google.com/apppasswords)

### 6. (Opcional) Configurar ruta de Tesseract en Windows

Si Tesseract no está en tu PATH, edita `.env`:

```env
TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe
```

### 7. Inicializar base de datos

```bash
python app/scripts/init_db.py
```

O simplemente ejecutar la aplicación (se inicializa automáticamente).

## 🏃 Ejecutar la Aplicación

```bash
python main.py
```

O usando uvicorn directamente:

```bash
uvicorn main:app --reload
```

La API estará disponible en: `http://localhost:8000`

- **Documentación interactiva**: `http://localhost:8000/docs`
- **Documentación alternativa**: `http://localhost:8000/redoc`
- **Interfaz visual amigable (recomendada para usuarios finales)**: `http://localhost:8000/`
  - Subida de facturas en un clic
  - Métricas de estado en español simple
  - Acciones rápidas de aprobación/rechazo sin usar Swagger

## 📡 Endpoints de la API

### Subir Factura

```bash
POST /api/v1/upload?recipient_email=destinatario@example.com
Content-Type: multipart/form-data

# Body: archivo (PDF o imagen)
```

### Listar Facturas

```bash
GET /api/v1/invoices?status=EN_PROCESO&skip=0&limit=100
```

### Obtener Factura por ID

```bash
GET /api/v1/invoices/{id}
```

### Aprobar Factura

```bash
GET /api/v1/invoices/{id}/approve
```

### Rechazar Factura (Formulario HTML)

```bash
GET /api/v1/invoices/{id}/reject  # Muestra formulario
POST /api/v1/invoices/{id}/reject # Procesa rechazo
```

### Rechazar Factura (API JSON)

```bash
POST /api/v1/invoices/{id}/reject-json
Content-Type: application/json

{
  "reason": "Razón del rechazo"
}
```

## 🔄 Flujo de Trabajo

1. **Subir Factura**: Usuario sube PDF/imagen vía `/upload`
2. **Procesamiento OCR**: El sistema extrae datos automáticamente
3. **Notificación**: Se envía email al destinatario con datos extraídos
4. **Aprobación/Rechazo**: Desde el email, se puede aprobar o rechazar
5. **Gestión**: Consultar estado y listar facturas vía API

## 📁 Estructura del Proyecto

```
proyecto_4/
├── app/
│   ├── __init__.py
│   ├── config.py              # Configuración con pydantic-settings
│   ├── database.py            # Configuración de base de datos
│   ├── models/
│   │   ├── __init__.py
│   │   └── invoice.py         # Modelo SQLAlchemy
│   ├── schemas/
│   │   ├── __init__.py
│   │   └── invoice.py         # Esquemas Pydantic
│   ├── services/
│   │   ├── __init__.py
│   │   ├── ocr_service.py     # Servicio OCR
│   │   └── email_service.py   # Servicio de email
│   ├── routers/
│   │   ├── __init__.py
│   │   └── invoices.py        # Endpoints de la API
│   └── scripts/
│       ├── __init__.py
│       └── init_db.py         # Script de inicialización
├── data/                       # Carpeta para archivos subidos
├── main.py                     # Aplicación FastAPI principal
├── requirements.txt            # Dependencias
├── .env.example                # Ejemplo de variables de entorno
├── .gitignore
└── README.md                   # Este archivo
```

## 🔧 Configuración Avanzada

### Cambiar a PostgreSQL

En `.env`:

```env
DATABASE_URL=postgresql+asyncpg://usuario:password@localhost:5432/facturas_db
```

Y agregar `asyncpg` a `requirements.txt`:

```bash
pip install asyncpg
```

### Personalizar Extracción OCR

Editar `app/services/ocr_service.py` para ajustar los patrones regex según tus facturas.

## 🐛 Solución de Problemas

### Error: "tesseract is not installed"

- Verificar que Tesseract esté instalado
- En Windows, agregar a PATH o especificar `TESSERACT_CMD` en `.env`

### Error: "Building wheel failed" (Pillow)

- Actualizar pip: `python -m pip install --upgrade pip`
- Instalar dependencias del sistema según tu OS

### Error al enviar emails

- Verificar credenciales en `.env`
- Para Gmail, usar "Contraseña de aplicación"
- Verificar que `MAIL_SERVER` y `MAIL_PORT` sean correctos

### OCR no extrae datos correctamente

- Verificar calidad de la imagen/PDF
- Ajustar patrones regex en `ocr_service.py`
- Probar con diferentes formatos de factura

## 📝 Notas

- Los archivos subidos se guardan en la carpeta `data/`
- La base de datos SQLite se crea automáticamente en el directorio raíz
- Los emails incluyen enlaces directos para aprobar/rechazar facturas

## 📄 Licencia

Este proyecto es parte de un trabajo académico.

## 👤 Autor

Sistema desarrollado para Proyecto 4 - Inteligencia Artificial


