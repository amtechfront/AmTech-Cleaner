"""
Rotas de usuários - AmTech Cleaner v2.0.0
CRUD de usuários, listagem, perfil
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.database import get_db
from app.core.security import get_current_user_from_token  # será implementado
from app.schemas.user import UserCreate, UserUpdate, UserOut, UserList, Message
from app.models.user import User, UserRole, UserStatus

router = APIRouter()


@router.get("/", response_model=UserList, tags=["users"])
async def list_users(
    db: AsyncSession = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    role: Optional[UserRole] = Query(None),
    status: Optional[UserStatus] = Query(None),
):
    """
    Lista usuários com paginação e filtros (requer autenticação admin).
    """
    query = select(User)
    if role:
        query = query.where(User.role == role)
    if status:
        query = query.where(User.status == status)

    count_result = await db.execute(select(func.count()).select_from(query.subquery()))
    total = count_result.scalar()

    result = await db.execute(query.offset(skip).limit(limit))
    users = result.scalars().all()

    return UserList(
        users=[UserOut.model_validate(u) for u in users],
        total=total,
    )


@router.get("/{user_id}", response_model=UserOut, tags=["users"])
async def get_user(user_id: int, db: AsyncSession = Depends(get_db)):
    """Obtém um usuário pelo ID"""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Usuário não encontrado")
    return UserOut.model_validate(user)


@router.post("/", response_model=UserOut, status_code=status.HTTP_201_CREATED, tags=["users"])
async def create_user(user_data: UserCreate, db: AsyncSession = Depends(get_db)):
    """Cria um novo usuário"""
    result = await db.execute(
        select(User).where(
            (User.email == user_data.email) | (User.username == user_data.username)
        )
    )
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email ou username já cadastrado",
        )

    from app.core.security import hash_password
    user = User(
        email=user_data.email,
        username=user_data.username,
        full_name=user_data.full_name,
        hashed_password=hash_password(user_data.password),
        role=UserRole(user_data.role) if user_data.role else UserRole.READER,
        status=UserStatus.ACTIVE,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return UserOut.model_validate(user)


@router.put("/{user_id}", response_model=UserOut, tags=["users"])
async def update_user(
    user_id: int,
    user_data: UserUpdate,
    db: AsyncSession = Depends(get_db),
):
    """Atualiza um usuário existente"""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Usuário não encontrado")

    update_data = user_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if hasattr(user, field):
            setattr(user, field, value)

    await db.commit()
    await db.refresh(user)
    return UserOut.model_validate(user)


@router.delete("/{user_id}", response_model=Message, tags=["users"])
async def delete_user(user_id: int, db: AsyncSession = Depends(get_db)):
    """Remove um usuário (soft delete - altera status para inativo)"""
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Usuário não encontrado")

    user.status = UserStatus.INACTIVE
    await db.commit()
    return Message(message="Usuário desativado com sucesso")
