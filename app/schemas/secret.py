"""
Schemas para segredos sensíveis (chaves de API, senhas SMTP, etc.).

Nunca expõe o valor cifrado nem o texto puro nas respostas da API.
"""
from typing import List
from pydantic import BaseModel, Field, ConfigDict


class SecretCreate(BaseModel):
    """Payload para criar ou atualizar um segredo. O valor é cifrado antes de gravar no DB."""
    name: str = Field(..., min_length=1, max_length=128, description="Nome do segredo (ex: virustotal_api_key)")
    value: str = Field(..., min_length=1, description="Valor em texto puro (será cifrado antes de salvar)")


class SecretOut(BaseModel):
    """Resposta segura: apenas o nome do segredo, nunca o valor."""
    name: str

    model_config = ConfigDict(from_attributes=True)


class SecretList(BaseModel):
    """Lista de nomes de segredos cadastrados (sem expor valores)."""
    names: List[str]


class Message(BaseModel):
    message: str
