"""
Voice Agent Backend - Main Application
Free Stack: FastAPI + Whisper STT + Groq LLM + gTTS + SQLite + ChromaDB
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
import os

from app.db.database import init_db
from app.api.routes import voice, agents, knowledge, calls, companies, auth
from app.core.config import settings

app = FastAPI(
    title="Voice Agent API",
    description="AI Voice Agent for restaurants, clinics, salons & more",
    version="1.0.0",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Static files (serve generated audio)
# app.mount("/audio", StaticFiles(directory=settings.AUDIO_DIR), name="audio")

# Routes
app.include_router(auth.router, prefix="/api/v1/auth", tags=["Auth"])
app.include_router(companies.router, prefix="/api/v1/companies", tags=["Companies"])
app.include_router(agents.router, prefix="/api/v1/agents", tags=["Agents"])
app.include_router(voice.router, prefix="/api/v1", tags=["Voice"])
app.include_router(knowledge.router, prefix="/api/v1/knowledge", tags=["Knowledge"])
app.include_router(calls.router, prefix="/api/v1/calls", tags=["Calls"])


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "stt": settings.STT_ENGINE,
        "llm": settings.LLM_ENGINE,
        "tts": settings.TTS_ENGINE,
    }
