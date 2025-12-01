"""
Script para inicializar la base de datos
"""
import asyncio
from app.database import init_db
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


async def main():
    """Inicializar base de datos"""
    logger.info("Inicializando base de datos...")
    await init_db()
    logger.info("Base de datos inicializada correctamente")


if __name__ == "__main__":
    asyncio.run(main())

