"""
Rotas do sistema - AmTech Cleaner v2.0.0
Health check, versão, configurações públicas
"""
from fastapi import APIRouter
from app.core.config import settings

router = APIRouter()


@router.get("/version", tags=["system"])
async def get_version():
    """Retorna a versão da aplicação"""
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "api_version": "v1",
    }


@router.get("/status", tags=["system"])
async def get_system_status():
    """Retorna o status geral do sistema"""
    return {
        "status": "operational",
        "version": settings.APP_VERSION,
        "environment": "production" if not settings.DEBUG else "development",
    }
