"""
Serviço de segredos sensíveis persistidos criptografados no banco de dados.

Fluxo de segurança:
  - O valor em texto puro NUNCA é gravado no banco.
  - Antes de gravar, o valor é cifrado com core.cripto.criptografar
    (Fernet + Argon2id + pepper.key armazenado separadamente).
  - Ao ler, o valor é decifrado com core.cripto.descriptografar e retornado
    apenas para uso interno autenticado.

Exemplo:
    from app.core.secrets import set_secret, get_secret

    await set_secret(session, "virustotal_api_key", "chave-do-virustotal")
    chave = await get_secret(session, "virustotal_api_key")
"""
from typing import List, Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

# Garante que o pacote 'core' (raiz do projeto) seja encontrado ao importar
# este modulo de dentro do pacote app.core.
import os
import sys
_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

from core import cripto  # noqa: E402  (Fernet + Argon2id, ja auditado)
from app.models.secret import Secret  # noqa: E402


async def set_secret(session: AsyncSession, name: str, value: str) -> None:
    """Armazena um segredo cifrado no banco (cria ou atualiza)."""
    nome = (name or "").strip()
    if not nome:
        raise ValueError("Nome do segredo nao pode ser vazio.")
    valor = (value or "").strip()
    ciphertext = cripto.criptografar(valor)

    result = await session.execute(select(Secret).where(Secret.name == nome))
    existente = result.scalar_one_or_none()
    if existente:
        existente.encrypted_value = ciphertext
    else:
        session.add(Secret(name=nome, encrypted_value=ciphertext))
    await session.commit()


async def get_secret(session: AsyncSession, name: str) -> Optional[str]:
    """Retorna o segredo decifrado, ou None se nao existir."""
    nome = (name or "").strip()
    if not nome:
        return None
    result = await session.execute(select(Secret).where(Secret.name == nome))
    segredo = result.scalar_one_or_none()
    if segredo is None or not segredo.encrypted_value:
        return None
    return cripto.descriptografar(segredo.encrypted_value) or None


async def delete_secret(session: AsyncSession, name: str) -> bool:
    """Remove um segredo do banco. Retorna True se removeu algo."""
    nome = (name or "").strip()
    if not nome:
        return False
    result = await session.execute(select(Secret).where(Secret.name == nome))
    segredo = result.scalar_one_or_none()
    if segredo is None:
        return False
    await session.delete(segredo)
    await session.commit()
    return True


async def list_secret_names(session: AsyncSession) -> List[str]:
    """Retorna apenas os nomes dos segredos cadastrados (sem expor valores)."""
    result = await session.execute(select(Secret.name).order_by(Secret.name))
    return [row[0] for row in result.all()]
