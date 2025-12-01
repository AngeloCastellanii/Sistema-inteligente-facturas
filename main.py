"""
Aplicación principal FastAPI
"""
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from contextlib import asynccontextmanager
import logging

from app.database import init_db
from app.routers import invoices
from app.config import settings

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle events de la aplicación"""
    # Startup
    logger.info("Inicializando base de datos...")
    await init_db()
    logger.info("Base de datos inicializada")
    yield
    # Shutdown (si es necesario)
    logger.info("Cerrando aplicación...")


# Crear aplicación FastAPI
app = FastAPI(
    title="Sistema Inteligente de Gestión de Facturas",
    description="API para procesamiento OCR de facturas, gestión de estados y notificaciones por email",
    version="1.0.0",
    lifespan=lifespan
)

# Archivos estáticos y templates
app.mount("/static", StaticFiles(directory="app/static"), name="static")
templates = Jinja2Templates(directory="app/templates")

# Configurar CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # En producción, especificar dominios permitidos
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Incluir routers
app.include_router(invoices.router)


@app.get("/", include_in_schema=False)
async def dashboard(request: Request):
    """Interfaz visual de alto nivel para usuarios no técnicos"""
    api_base = f"{settings.API_V1_PREFIX}"
    return templates.TemplateResponse(
        "dashboard.html",
        {"request": request, "api_base": api_base}
    )


@app.get("/api/info")
async def api_info():
    """Información básica del servicio"""
    return {
        "message": "Sistema Inteligente de Gestión de Facturas",
        "version": "1.0.0",
        "docs": "/docs",
        "api_prefix": settings.API_V1_PREFIX
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )

