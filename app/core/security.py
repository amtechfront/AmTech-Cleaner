"""
Utilitários de segurança: hash de senha (Argon2id + Pepper + Salt), JWT (access + refresh tokens)

Segurança de senha:
- Argon2id: função de derivação de chave vencedora da Password Hashing Competition
- Salt: gerado automaticamente pelo Argon2 (16 bytes aleatórios por senha)
- Pepper: valor secreto armazenado separadamente (variável de ambiente), adicionado antes do hash
- Parâmetros: tempo=3, memória=64MB, paralelismo=4 (configuráveis)
"""
from datetime import datetime, timedelta, timezone
from typing import Any, Union, Optional
import jwt
from jwt.exceptions import InvalidTokenError
from argon2 import PasswordHasher, exceptions as argon2_exceptions
from argon2.low_level import hash_secret_raw, Type
from app.core.config import settings

# Pepper: segredo armazenado separadamente (variável de ambiente PEPPER)
# Nunca deve ficar no banco de dados nem no código fonte
PEPPER = settings.PEPPER.encode("utf-8") if settings.PEPPER else b""

# Configuração do Argon2id
# time_cost=3, memory_cost=65536 (64 MB), parallelism=4
# São valores seguros para uso em produção em hardware comum
_password_hasher = PasswordHasher(
    time_cost=3,
    memory_cost=65536,
    parallelism=4,
    hash_len=32,
    salt_len=16,
    type=Type.ID,  # Argon2id: resistente a ataques de lado de canal e GPU
)


def _pepper_password(password: str) -> str:
    """Adiciona o pepper (segredo separado) à senha antes do hash."""
    return password + PEPPER.decode("utf-8")


def _verify_pepper_password(password: str, peppered: str) -> bool:
    """Remove o pepper de uma senha já processada para comparação."""
    return password + PEPPER.decode("utf-8") == peppered


def hash_password(password: str) -> str:
    """
    Gera hash de uma senha usando Argon2id com salt automático e pepper.

    O salt é gerado aleatoriamente (16 bytes) pelo próprio Argon2
    e armazenado junto com o hash no formato PHC (Password Hashing Competition).

    Retorna uma string no formato:
    $argon2id$v=19$m=65536,t=3,p=4$<salt>$<hash>
    """
    peppered_password = _pepper_password(password)
    return _password_hasher.hash(peppered_password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verifica se uma senha em texto claro corresponde ao hash Argon2id.

    Aplica o mesmo pepper antes de verificar. Retorna True se a senha estiver
    correta, False caso contrário (incluindo hash inválido ou corrompido).
    """
    try:
        peppered_password = _pepper_password(plain_password)
        return _password_hasher.verify(hashed_password, peppered_password)
    except (argon2_exceptions.VerifyError, ValueError, TypeError):
        return False


def needs_rehash(hashed_password: str) -> bool:
    """
    Verifica se o hash precisa ser refeito com novos parâmetros (ex: após
    aumentar o time_cost ou memory_cost). Útil para migração gradual.
    """
    try:
        return _password_hasher.check_needs_rehash(hashed_password)
    except (argon2_exceptions.VerifyError, ValueError):
        return True


def create_access_token(subject: Union[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """Cria um JWT de acesso com expiração curta (padrão: 15 min)"""
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(
            minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES
        )
    to_encode = {
        "exp": expire,
        "sub": str(subject),
        "type": "access",
    }
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


def create_refresh_token(subject: Union[str, Any], expires_delta: Optional[timedelta] = None) -> str:
    """Cria um JWT de refresh com expiração mais longa (padrão: 7 dias)"""
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(
            days=settings.REFRESH_TOKEN_EXPIRE_DAYS
        )
    to_encode = {
        "exp": expire,
        "sub": str(subject),
        "type": "refresh",
    }
    encoded_jwt = jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


def decode_token(token: str) -> dict:
    """Decodifica e valida um JWT"""
    try:
        payload = jwt.decode(
            token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM]
        )
        return payload
    except InvalidTokenError as e:
        raise ValueError(f"Token inválido: {e}")


def get_token_expiry(token: str) -> datetime:
    """Retorna a data de expiração de um token"""
    payload = decode_token(token)
    exp = payload.get("exp")
    if exp is None:
        raise ValueError("Token sem data de expiração")
    return datetime.fromtimestamp(exp, tz=timezone.utc)
