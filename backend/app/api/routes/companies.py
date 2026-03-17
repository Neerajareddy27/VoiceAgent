"""
Company Management Routes
Each company (restaurant/clinic/salon) gets their own API key and agents.
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel, EmailStr
from typing import Optional
import secrets

from app.db.database import get_db
from app.models.company import Company

router = APIRouter()


class CompanyCreate(BaseModel):
    name: str
    business_type: str = "general"   # restaurant / clinic / salon / general
    email: str
    phone: Optional[str] = None


class CompanyUpdate(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    is_active: Optional[bool] = None


@router.post("/")
async def create_company(payload: CompanyCreate, db: AsyncSession = Depends(get_db)):
    # Check duplicate email
    result = await db.execute(select(Company).where(Company.email == payload.email))
    if result.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Email already registered")

    api_key = secrets.token_hex(32)  # 64-char hex key

    company = Company(
        name=payload.name,
        business_type=payload.business_type,
        email=payload.email,
        phone=payload.phone,
        api_key=api_key,
    )
    db.add(company)
    await db.commit()
    await db.refresh(company)
    return company


@router.get("/")
async def list_companies(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Company))
    return result.scalars().all()


@router.get("/{company_id}")
async def get_company(company_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Company).where(Company.id == company_id))
    company = result.scalar_one_or_none()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")
    return company


@router.patch("/{company_id}")
async def update_company(
    company_id: str,
    payload: CompanyUpdate,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Company).where(Company.id == company_id))
    company = result.scalar_one_or_none()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")
    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(company, field, value)
    await db.commit()
    await db.refresh(company)
    return company


@router.post("/{company_id}/regenerate-key")
async def regenerate_api_key(company_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Company).where(Company.id == company_id))
    company = result.scalar_one_or_none()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")
    company.api_key = secrets.token_hex(32)
    await db.commit()
    return {"api_key": company.api_key}
