"""
Modelo de segredos sensiveis armazenados no banco de dados.

Nunca armazene valores em texto puro. O campo encrypted_value guarda o segredo
ja cifrado (Fernet + Argon2id, via core.cripto) antes de qualquer INSERT/UPDATE.

Uso:
    from app.core.secrets import set_secret, get_secret
    await set_secret(session, "virustotal_api_key", "sua-chave-aqui")
    valor = await get_secret(session, "virustotal_api_key")
"""
from datetime import datetime
from sqlalchemy import String, Text, DateTime, Index
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import func

from app.core.database import Base


class Secret(Base):
    """Segredo sensível (chave de API, senha SMTP, segredo de sessão, etc.).

    O valor real nunca é gravado em texto puro: sempre passa por criptografia
    simétrica autenticada antes de ser persistido.
    """

    __tablename__ = "secrets"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    # Nome identificador do segredo (ex: virustotal_api_key, smtp_password)
    name: Mapped[str] = mapped_column(String(128), unique=True, index=True, nullable=False)
    # Valor cifrado (base64). Nunca texto puro.
    encrypted_value: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    __table_args__ = (
        Index("ix_secrets_name", "name"),
    )

    def __repr__(self) -> str:
        return f"<Secret(id={self.id}, name={self.name})>"
