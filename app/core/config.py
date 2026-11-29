"""
Configurações da aplicação AmTech Cleaner v2.0.0
Variáveis de ambiente carregadas de .env
"""
from pydantic_settings import BaseSettings
from typing import List, Optional
import secrets


class Settings(BaseSettings):
    # ===== App =====
    APP_NAME: str = "AmTech Cleaner"
    APP_VERSION: str = "2.0.0"
    DEBUG: bool = False
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str = secrets.token_urlsafe(32)
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # ===== Banco de Dados =====
    DATABASE_URL: str = "sqlite+aiosqlite:///./amtechcleaner.db"

    # ===== Segurança ====
    BCRYPT_ROUNDS: int = 12
    FIRST_SUPERUSER_EMAIL: str = "admin@amtech.local"
    FIRST_SUPERUSER_PASSWORD: Optional[str] = None  # deve vir de .env (nao hardcode)
    PEPPER: str = ""  # Segredo separado para hash de senha (ARGON2_PEPPER)

    # ===== Variaveis do ambiente antigo (mantidas para compatibilidade com .env) =====
    AMTECH_CHAVE_MESTRE: Optional[str] = None
    AMTECH_CHAVE_SESSION: Optional[str] = None
    HOST: str = "127.0.0.1"
    PORT: int = 5050

    # ===== CORS =====
    BACKEND_CORS_ORIGINS: List[str] = ["http://localhost:5050", "http://127.0.0.1:5050"]

    # ===== VirusTotal =====
    VIRUSTOTAL_API_KEY: Optional[str] = None

    # ===== Notificações =====
    SMTP_HOST: Optional[str] = None
    SMTP_PORT: Optional[int] = None
    SMTP_USER: Optional[str] = None
    SMTP_PASSWORD: Optional[str] = None

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = True


settings = Settings()
