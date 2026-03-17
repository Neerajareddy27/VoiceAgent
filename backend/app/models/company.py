"""
Database Models: Company, Agent, CallLog
"""

from sqlalchemy import Column, String, Text, DateTime, Boolean, Integer, ForeignKey, Float
from sqlalchemy.orm import relationship
from datetime import datetime, timezone
import uuid

from app.db.database import Base


def utcnow():
    return datetime.now(timezone.utc)


class Company(Base):
    __tablename__ = "companies"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column(String(200), nullable=False)
    business_type = Column(String(50))   # restaurant / clinic / salon / other
    phone = Column(String(20))
    email = Column(String(200), unique=True, nullable=False)
    api_key = Column(String(64), unique=True, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=utcnow)

    agents = relationship("Agent", back_populates="company", cascade="all, delete")


class Agent(Base):
    __tablename__ = "agents"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    company_id = Column(String, ForeignKey("companies.id"), nullable=False)
    name = Column(String(200), nullable=False)          # e.g. "Priya - Booking Agent"
    role = Column(String(100), nullable=False)          # booking / faq / order / triage
    persona = Column(Text)                              # Agent personality prompt
    system_prompt = Column(Text)                        # Full system instructions
    welcome_message = Column(Text)                      # First message when call starts
    language = Column(String(10), default="en")         # en / ta / hi / etc.
    voice_gender = Column(String(10), default="female")
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=utcnow)

    company = relationship("Company", back_populates="agents")
    call_logs = relationship("CallLog", back_populates="agent", cascade="all, delete")
    knowledge_docs = relationship("KnowledgeDoc", back_populates="agent", cascade="all, delete")


class CallLog(Base):
    __tablename__ = "call_logs"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    agent_id = Column(String, ForeignKey("agents.id"), nullable=False)
    session_id = Column(String(64), nullable=False)
    caller_transcript = Column(Text)
    agent_response = Column(Text)
    intent = Column(String(100))           # booking / inquiry / complaint / etc.
    sentiment = Column(String(20))         # positive / neutral / negative
    duration_seconds = Column(Float, default=0)
    resolved = Column(Boolean, default=False)
    created_at = Column(DateTime, default=utcnow)

    agent = relationship("Agent", back_populates="call_logs")


class KnowledgeDoc(Base):
    __tablename__ = "knowledge_docs"

    id = Column(String, primary_key=True, default=lambda: str(uuid.uuid4()))
    agent_id = Column(String, ForeignKey("agents.id"), nullable=False)
    filename = Column(String(300))
    content = Column(Text)
    doc_type = Column(String(50))          # menu / faq / policy / schedule
    created_at = Column(DateTime, default=utcnow)

    agent = relationship("Agent", back_populates="knowledge_docs")
