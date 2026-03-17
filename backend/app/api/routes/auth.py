"""
Auth Routes
Simple API key-based authentication for companies.
"""

from fastapi import APIRouter, Depends, HTTPException, Header
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import Optional

from app.db.database import get_db
from app.models.company import Company

router = APIRouter()


@router.post("/validate")
async def validate_api_key(
    x_api_key: str = Header(...),
    db: AsyncSession = Depends(get_db),
):
    """Validate an API key and return company info."""
    result = await db.execute(select(Company).where(Company.api_key == x_api_key))
    company = result.scalar_one_or_none()
    if not company:
        raise HTTPException(status_code=401, detail="Invalid API key")
    if not company.is_active:
        raise HTTPException(status_code=403, detail="Company account is inactive")
    return {
        "company_id": company.id,
        "company_name": company.name,
        "business_type": company.business_type,
    }


async def get_current_company(
    x_api_key: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db),
) -> Optional[Company]:
    """Dependency: get company from API key header (returns None if not provided)."""
    if not x_api_key:
        return None
    result = await db.execute(select(Company).where(Company.api_key == x_api_key))
    return result.scalar_one_or_none()
