"""
Call Logs & Analytics Routes
"""

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from typing import Optional
from datetime import datetime, timedelta, timezone

from app.db.database import get_db
from app.models.company import CallLog, Agent

router = APIRouter()


@router.get("/")
async def get_call_logs(
    agent_id: Optional[str] = Query(None),
    company_id: Optional[str] = Query(None),
    intent: Optional[str] = Query(None),
    limit: int = Query(50, le=200),
    offset: int = Query(0),
    db: AsyncSession = Depends(get_db),
):
    """Get call logs with optional filters."""
    query = select(CallLog).order_by(CallLog.created_at.desc())

    if agent_id:
        query = query.where(CallLog.agent_id == agent_id)
    elif company_id:
        # Join to filter by company
        query = query.join(Agent).where(Agent.company_id == company_id)

    if intent:
        query = query.where(CallLog.intent == intent)

    query = query.offset(offset).limit(limit)
    result = await db.execute(query)
    logs = result.scalars().all()
    return logs


@router.get("/analytics")
async def get_analytics(
    agent_id: Optional[str] = Query(None),
    company_id: Optional[str] = Query(None),
    days: int = Query(7, le=90),
    db: AsyncSession = Depends(get_db),
):
    """
    Dashboard analytics:
    - Total calls
    - Calls by intent
    - Calls by sentiment
    - Avg duration
    - Daily call volume
    """
    since = datetime.now(timezone.utc) - timedelta(days=days)

    base_query = select(CallLog).where(CallLog.created_at >= since)

    if agent_id:
        base_query = base_query.where(CallLog.agent_id == agent_id)
    elif company_id:
        base_query = base_query.join(Agent).where(Agent.company_id == company_id)

    result = await db.execute(base_query)
    logs = result.scalars().all()

    # Aggregate
    total = len(logs)
    by_intent: dict = {}
    by_sentiment: dict = {}
    daily: dict = {}
    total_duration = 0.0

    for log in logs:
        # Intent counts
        intent = log.intent or "general"
        by_intent[intent] = by_intent.get(intent, 0) + 1

        # Sentiment counts
        sentiment = log.sentiment or "neutral"
        by_sentiment[sentiment] = by_sentiment.get(sentiment, 0) + 1

        # Daily volume
        if log.created_at:
            day = log.created_at.strftime("%Y-%m-%d")
            daily[day] = daily.get(day, 0) + 1

        # Duration
        total_duration += log.duration_seconds or 0

    return {
        "period_days": days,
        "total_calls": total,
        "avg_duration_seconds": round(total_duration / total, 1) if total else 0,
        "by_intent": by_intent,
        "by_sentiment": by_sentiment,
        "daily_volume": dict(sorted(daily.items())),
    }


@router.get("/{log_id}")
async def get_call_log(log_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(CallLog).where(CallLog.id == log_id))
    log = result.scalar_one_or_none()
    if not log:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Call log not found")
    return log


@router.patch("/{log_id}/resolve")
async def mark_resolved(log_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(CallLog).where(CallLog.id == log_id))
    log = result.scalar_one_or_none()
    if not log:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Call log not found")
    log.resolved = True
    await db.commit()
    return {"message": "Marked as resolved"}
