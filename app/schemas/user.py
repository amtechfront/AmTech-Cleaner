"""
Schemas Pydantic para validação de entrada e saída da API
"""
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, EmailStr, Field, ConfigDict


# ===== Token =====
class Token(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int  # segundos


class TokenPayload(BaseModel):
    sub: Optional[str] = None
    exp: Optional[int] = None
    type: Optional[str] = None


class TokenRefresh(BaseModel):
    refresh_token: str


# ===== User =====
class UserBase(BaseModel):
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=100)
    full_name: Optional[str] = Field(None, max_length=255)
    role: str = "reader"
    is_superuser: bool = False


class UserCreate(UserBase):
    password: str = Field(..., min_length=8, max_length=128)


class UserUpdate(BaseModel):
    email: Optional[EmailStr] = None
    username: Optional[str] = Field(None, min_length=3, max_length=100)
    full_name: Optional[str] = Field(None, max_length=255)
    role: Optional[str] = None
    is_superuser: Optional[bool] = None
    status: Optional[str] = None


class UserOut(UserBase):
    id: int
    is_superuser: bool
    email_verified: bool
    status: str
    failed_login_attempts: int
    last_login_at: Optional[datetime] = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class UserList(BaseModel):
    users: List[UserOut]
    total: int


# ===== Auth =====
class LoginRequest(BaseModel):
    username: str = Field(..., description="Nome de usuário ou email")
    password: str = Field(..., min_length=1)


class LoginResponse(BaseModel):
    user: UserOut
    token: Token


class ChangePasswordRequest(BaseModel):
    current_password: str
    new_password: str = Field(..., min_length=8, max_length=128)


# ===== Audit Log =====
class AuditLogOut(BaseModel):
    id: int
    user_id: Optional[int]
    action: str
    resource_type: Optional[str]
    resource_id: Optional[str]
    details: Optional[str]
    ip_address: Optional[str]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ===== Scan =====
class ScanBase(BaseModel):
    scan_type: str = Field(..., pattern="^(full|quick|custom)$")


class ScanCreate(ScanBase):
    pass


class ScanOut(ScanBase):
    id: int
    user_id: Optional[int]
    status: str
    total_findings: int
    high_findings: int
    medium_findings: int
    low_findings: int
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


# ===== Generic Response =====
class Message(BaseModel):
    message: str
