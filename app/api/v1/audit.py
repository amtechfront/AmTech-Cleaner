"""
Rotas de auditoria - AmTech Cleaner v2.0.0
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.database import get_db
from app.models.user import AuditLog, User
from app.schemas.user import AuditLogOut

router = APIRouter()


@router.get("/", response_model=List[AuditLogOut], tags=["audit"])
async def list_audit_logs(
    db: AsyncSession = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=500),
    user_id: Optional[int] = Query(None),
    action: Optional[str] = Query(None),
):
    """Lista logs de auditoria com filtros opcionais"""
    query = select(AuditLog).order_by(AuditLog.created_at.desc())
    if user_id:
        query = query.where(AuditLog.user_id == user_id)
    if action:
        query = query.where(AuditLog.action.ilike(f"%{action}%"))

    result = await db.execute(query.offset(skip).limit(limit))
    logs = result.scalars().all()
    return [AuditLogOut.model_validate(l) for l in logs]
