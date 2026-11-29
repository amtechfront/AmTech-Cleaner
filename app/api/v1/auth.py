"""
Rotas de autenticação - AmTech Cleaner v2.0.0
Login, logout, refresh token, change password
"""
from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db, AsyncSessionLocal
from app.core.security import (
    verify_password,
    hash_password,
    create_access_token,
    create_refresh_token,
    decode_token,
)
from app.core.config import settings
from app.schemas.user import (
    LoginRequest,
    LoginResponse,
    Token,
    UserCreate,
    UserOut,
    ChangePasswordRequest,
    Message,
)
from app.models.user import User, UserRole, UserStatus

router = APIRouter()


@router.post("/login", response_model=LoginResponse, tags=["auth"])
async def login(
    request: Request,
    login_data: LoginRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Autentica um usuário e retorna access_token + refresh_token.
    Aceita username ou email no campo 'username'.
    """
    # Busca usuário por email ou username
    result = await db.execute(
        select(User).where(
            (User.username == login_data.username) | (User.email == login_data.username)
        )
    )
    user = result.scalar_one_or_none()

    if not user or not verify_password(login_data.password, user.hashed_password):
        # Incrementa tentativas falhadas se o usuário existir
        if user:
            user.failed_login_attempts += 1
            if user.failed_login_attempts >= 5:
                from datetime import datetime, timezone, timedelta as td
                user.locked_until = datetime.now(timezone.utc) + td(minutes=30)
            await db.commit()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciais inválidas",
            headers={"WWW-Authenticate": "Bearer"},
        )

    # Verifica se a conta está bloqueada
    if user.locked_until and user.locked_until > datetime.now(timedelta().__class__().utc):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Conta bloqueada temporariamente. Tente novamente em 30 minutos.",
        )

    # Verifica se a conta está ativa
    if user.status != UserStatus.ACTIVE:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"Conta {user.status.value}. Entre em contato com o suporte.",
        )

    # Reseta tentativas falhadas e registra login
    user.failed_login_attempts = 0
    user.locked_until = None
    user.last_login_at = datetime.now(timedelta().__class__().utc)
    await db.commit()

    # Cria tokens
    access_token = create_access_token(subject=str(user.id))
    refresh_token = create_refresh_token(subject=str(user.id))

    # Salva refresh token no banco
    from app.models.user import RefreshToken
    db.add(
        RefreshToken(
            token=refresh_token,
            user_id=user.id,
            expires_at=datetime.now(timedelta().__class__().utc)
            + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        )
    )
    await db.commit()

    return LoginResponse(
        user=UserOut.model_validate(user),
        token=Token(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type="bearer",
            expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        ),
    )


@router.post("/refresh", response_model=Token, tags=["auth"])
async def refresh_token(
    token_data: TokenRefresh,
    db: AsyncSession = Depends(get_db),
):
    """
    Renova o access token usando um refresh token válido.
    """
    from app.models.user import RefreshToken

    # Valida o refresh token
    try:
        payload = decode_token(token_data.refresh_token)
        if payload.get("type") != "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Tipo de token inválido",
            )
        user_id = int(payload.get("sub"))
    except (ValueError, KeyError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token de refresh inválido",
        )

    # Verifica se o token existe no banco e não foi revogado
    result = await db.execute(
        select(RefreshToken).where(
            RefreshToken.token == token_data.refresh_token,
            RefreshToken.user_id == user_id,
            RefreshToken.revoked_at.is_(None),
        )
    )
    stored_token = result.scalar_one_or_none()
    if not stored_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token de refresh revogado ou não encontrado",
        )

    # Verifica expiração
    from datetime import datetime, timezone
    if stored_token.expires_at < datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token de refresh expirado",
        )

    # Revoga o token antigo e cria um novo (token rotation)
    stored_token.revoked_at = datetime.now(timezone.utc)
    new_refresh_token = create_refresh_token(subject=str(user_id))
    db.add(
        RefreshToken(
            token=new_refresh_token,
            user_id=user_id,
            expires_at=datetime.now(timezone.utc)
            + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        )
    )
    await db.commit()

    access_token = create_access_token(subject=str(user_id))

    return Token(
        access_token=access_token,
        refresh_token=new_refresh_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.post("/logout", response_model=Message, tags=["auth"])
async def logout(
    token_data: TokenRefresh,
    db: AsyncSession = Depends(get_db),
):
    """
    Revoga um refresh token (logout).
    """
    from app.models.user import RefreshToken
    from datetime import datetime, timezone

    try:
        payload = decode_token(token_data.refresh_token)
        user_id = int(payload.get("sub"))
    except (ValueError, KeyError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido",
        )

    result = await db.execute(
        select(RefreshToken).where(
            RefreshToken.token == token_data.refresh_token,
            RefreshToken.user_id == user_id,
        )
    )
    stored_token = result.scalar_one_or_none()
    if stored_token:
        stored_token.revoked_at = datetime.now(timezone.utc)
        await db.commit()

    return Message(message="Logout realizado com sucesso")


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED, tags=["auth"])
async def register(
    user_data: UserCreate,
    db: AsyncSession = Depends(get_db),
):
    """
    Registra um novo usuário no sistema.
    Apenas para criação inicial - em produção deve ter restrições.
    """
    # Verifica se email ou username já existem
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

    user = User(
        email=user_data.email,
        username=user_data.username,
        full_name=user_data.full_name,
        hashed_password=hash_password(user_data.password),
        role=UserRole(user_data.role) if user_data.role else UserRole.READER,
        status=UserStatus.PENDING_VERIFICATION,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    return UserOut.model_validate(user)


@router.get("/me", response_model=UserOut, tags=["auth"])
async def get_current_user(
    current_user: User = Depends(lambda: None),  # Placeholder - será implementado com dependency real
):
    """
    Retorna o usuário autenticado (placeholder - implementar dependency de auth real).
    """
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Use o endpoint /auth/login para autenticar",
    )


@router.post("/change-password", response_model=Message, tags=["auth"])
async def change_password(
    password_data: ChangePasswordRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Altera a senha do usuário (placeholder - requer autenticação real).
    """
    raise HTTPException(
        status_code=status.HTTP_501_NOT_IMPLEMENTED,
        detail="Implementar dependency de autenticação JWT",
    )
