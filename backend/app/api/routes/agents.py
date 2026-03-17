"""
Agent Management Routes
CRUD for voice agents (one company can have multiple agents)
"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional

from app.db.database import get_db
from app.models.company import Agent, Company
from app.services.prompt_service import build_system_prompt

router = APIRouter()


class AgentCreate(BaseModel):
    company_id: str
    name: str
    role: str = "general"          # booking / faq / order / triage / general
    persona: Optional[str] = None
    custom_instructions: Optional[str] = None
    welcome_message: Optional[str] = None
    language: str = "en"
    voice_gender: str = "female"


class AgentUpdate(BaseModel):
    name: Optional[str] = None
    persona: Optional[str] = None
    custom_instructions: Optional[str] = None
    welcome_message: Optional[str] = None
    language: Optional[str] = None
    is_active: Optional[bool] = None


@router.get("/")
async def list_agents(
    company_id: Optional[str] = None,
    db: AsyncSession = Depends(get_db),
):
    query = select(Agent)
    if company_id:
        query = query.where(Agent.company_id == company_id)
    result = await db.execute(query)
    agents = result.scalars().all()
    return agents


@router.post("/")
async def create_agent(payload: AgentCreate, db: AsyncSession = Depends(get_db)):
    # Get company info for prompt building
    result = await db.execute(select(Company).where(Company.id == payload.company_id))
    company = result.scalar_one_or_none()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")

    # Auto-build system prompt based on business type
    system_prompt = build_system_prompt(
        agent_name=payload.name,
        business_name=company.name,
        business_type=company.business_type or "general",
        custom_persona=payload.persona,
        custom_instructions=payload.custom_instructions,
    )

    # Default welcome message
    welcome = payload.welcome_message or f"Hello! Thank you for calling {company.name}. I'm {payload.name}, how can I help you today?"

    agent = Agent(
        company_id=payload.company_id,
        name=payload.name,
        role=payload.role,
        persona=payload.persona,
        system_prompt=system_prompt,
        welcome_message=welcome,
        language=payload.language,
        voice_gender=payload.voice_gender,
    )
    db.add(agent)
    await db.commit()
    await db.refresh(agent)
    return agent


@router.get("/{agent_id}")
async def get_agent(agent_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    return agent


@router.patch("/{agent_id}")
async def update_agent(
    agent_id: str,
    payload: AgentUpdate,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    for field, value in payload.model_dump(exclude_none=True).items():
        setattr(agent, field, value)

    await db.commit()
    await db.refresh(agent)
    return agent


@router.delete("/{agent_id}")
async def delete_agent(agent_id: str, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")
    await db.delete(agent)
    await db.commit()
    return {"message": "Agent deleted"}
