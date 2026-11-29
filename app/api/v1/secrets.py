"""
Rotas de segredos sensíveis - AmTech Cleaner v2.0.0

Os valores são armazenados CIFRADOS no banco (Fernet + Argon2id).
A API nunca devolve o texto puro nem o valor cifrado — apenas confirma
que o segredo foi salvo ou lista os nomes cadastrados.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.core.secrets import set_secret, get_secret, delete_secret, list_secret_names
from app.schemas.secret import SecretCreate, SecretOut, SecretList, Message

router = APIRouter()


@router.post(
    "/",
    response_model=Message,
    status_code=status.HTTP_201_CREATED,
    tags=["secrets"],
)
async def create_or_update_secret(
    secret: SecretCreate,
    db: AsyncSession = Depends(get_db),
):
    """
    Armazena um segredo cifrado no banco de dados.

    O valor em texto puro NUNCA é gravado: é cifrado com Fernet + Argon2id
    antes de ser persistido.
    """
    try:
        await set_secret(db, secret.name, secret.value)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc))
    return Message(message=f"Segredo '{secret.name}' armazenado com sucesso (cifrado).")


@router.get(
    "/",
    response_model=SecretList,
    tags=["secrets"],
)
async def list_secrets(db: AsyncSession = Depends(get_db)):
    """
    Lista apenas os nomes dos segredos cadastrados (não expõe valores).
    """
    names = await list_secret_names(db)
    return SecretList(names=names)


@router.get(
    "/{name}",
    response_model=SecretOut,
    tags=["secrets"],
)
async def get_secret_meta(name: str, db: AsyncSession = Depends(get_db)):
    """
    Confirma se um segredo existe (não devolve o valor).
    """
    names = await list_secret_names(db)
    if name not in names:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Segredo não encontrado"
        )
    return SecretOut(name=name)


@router.delete(
    "/{name}",
    response_model=Message,
    tags=["secrets"],
)
async def remove_secret(name: str, db: AsyncSession = Depends(get_db)):
    """Remove um segredo do banco de dados."""
    removed = await delete_secret(db, name)
    if not removed:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Segredo não encontrado"
        )
    return Message(message=f"Segredo '{name}' removido com sucesso.")
