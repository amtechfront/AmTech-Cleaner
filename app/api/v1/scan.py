"""
Rotas de varredura - AmTech Cleaner v2.0.0
"""
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from datetime import datetime, timezone

from app.core.database import get_db
from app.schemas.user import ScanCreate, ScanOut, Message
from app.models.user import Scan, User

router = APIRouter()


@router.get("/", response_model=List[ScanOut], tags=["scans"])
async def list_scans(
    db: AsyncSession = Depends(get_db),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
):
    """Lista varreduras recentes"""
    result = await db.execute(select(Scan).order_by(Scan.created_at.desc()).offset(skip).limit(limit))
    scans = result.scalars().all()
    return [ScanOut.model_validate(s) for s in scans]


@router.post("/", response_model=ScanOut, status_code=status.HTTP_201_CREATED, tags=["scans"])
async def create_scan(
    scan_data: ScanCreate,
    db: AsyncSession = Depends(get_db),
):
    """Inicia uma nova varredura"""
    scan = Scan(
        scan_type=scan_data.scan_type,
        status="pending",
        started_at=datetime.now(timezone.utc),
    )
    db.add(scan)
    await db.commit()
    await db.refresh(scan)
    return ScanOut.model_validate(scan)


@router.get("/{scan_id}", response_model=ScanOut, tags=["scans"])
async def get_scan(scan_id: int, db: AsyncSession = Depends(get_db)):
    """Obtém detalhes de uma varredura"""
    result = await db.execute(select(Scan).where(Scan.id == scan_id))
    scan = result.scalar_one_or_none()
    if not scan:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Varredura não encontrada")
    return ScanOut.model_validate(scan)
