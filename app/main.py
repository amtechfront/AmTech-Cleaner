"""
Ponto de entrada da aplicação FastAPI - AmTech Cleaner v2.0.0
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from contextlib import asynccontextmanager

from app.core.config import settings
from app.core.database import engine, init_db, AsyncSessionLocal
from app.core.security import pwd_context
from app.api.v1 import auth, users, scan, audit, system, secrets
from app.models.user import User, UserRole, UserStatus
from app.models.secret import Secret  # noqa: F401 (garante que o model seja registrado no Base.metadata)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Gerencia o ciclo de vida da aplicação"""
    # Startup
    await init_db()
    await create_first_superuser()
    yield
    # Shutdown
    await engine.dispose()


async def create_first_superuser() -> None:
    """Cria o primeiro superusuário se não existir (requer senha configurada no .env)."""
    if not settings.FIRST_SUPERUSER_PASSWORD:
        # Sem senha configurada: não cria superusuário automaticamente.
        # O admin deve ser criado via endpoint de registro ou pelo próprio .env.
        return
    from sqlalchemy import select
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(User).where(User.email == settings.FIRST_SUPERUSER_EMAIL)
        )
        user = result.scalar_one_or_none()
        if not user:
            user = User(
                email=settings.FIRST_SUPERUSER_EMAIL,
                username="admin",
                full_name="Administrador do Sistema",
                hashed_password=pwd_context.hash(
                    settings.FIRST_SUPERUSER_PASSWORD
                ),
                role=UserRole.ADMIN,
                status=UserStatus.ACTIVE,
                is_superuser=True,
                email_verified=True,
            )
            session.add(user)
            await session.commit()


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="Utilitário de sistema profissional para Windows - AmTech Cleaner",
    openapi_url=f"{settings.API_V1_STR}/openapi.json",
    docs_url=f"{settings.API_V1_STR}/docs",
    redoc_url=f"{settings.API_V1_STR}/redoc",
    lifespan=lifespan,
)

# Middleware CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.BACKEND_CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Middleware TrustedHost
app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["localhost", "127.0.0.1", "*.localhost"],
)

# Incluir rotas da API
app.include_router(auth.router, prefix=f"{settings.API_V1_STR}/auth", tags=["auth"])
app.include_router(users.router, prefix=f"{settings.API_V1_STR}/users", tags=["users"])
app.include_router(scan.router, prefix=f"{settings.API_V1_STR}/scans", tags=["scans"])
app.include_router(audit.router, prefix=f"{settings.API_V1_STR}/audit", tags=["audit"])
app.include_router(system.router, prefix=f"{settings.API_V1_STR}/system", tags=["system"])
app.include_router(secrets.router, prefix=f"{settings.API_V1_STR}/secrets", tags=["secrets"])


@app.get("/", tags=["root"])
async def root():
    """Endpoint raiz - verifica se a API está online"""
    return {
        "app": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "status": "online",
        "docs": f"{settings.API_V1_STR}/docs",
    }


@app.get("/health", tags=["system"])
async def health_check():
    """Endpoint de health check para load balancers"""
    return {"status": "healthy", "version": settings.APP_VERSION}
