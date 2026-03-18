"""
Voice Agent Backend — Main Application
"""

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.core.config import settings
from app.db.database import init_db
from app.api.routes import voice, agents, knowledge, calls, companies, auth, whatsapp

# Absolute base so all paths work regardless of where uvicorn is launched from
_BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# _BASE_DIR = .../voice-agent/backend

def _abs(rel: str) -> str:
    """Turn a relative config path into an absolute path under backend/."""
    return os.path.join(_BASE_DIR, rel)


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("🚀 Starting Voice Agent Backend...")
    for rel in [settings.UPLOAD_DIR, settings.AUDIO_DIR,
                settings.KNOWLEDGE_DIR, settings.CHROMA_PATH]:
        os.makedirs(_abs(rel), exist_ok=True)
    await init_db()
    print(f"✅ Audio directory : {_abs(settings.AUDIO_DIR)}")
    print(f"🎙️  STT : {settings.STT_ENGINE}")
    print(f"🤖 LLM : {settings.LLM_ENGINE}")
    print(f"🔊 TTS : {settings.TTS_ENGINE}  ({settings.TTS_LANGUAGE})")
    print("📖 Docs: http://localhost:8000/docs")
    yield
    print("🛑 Shutting down...")


app = FastAPI(
    title="Voice Agent API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount audio using absolute path — works no matter where uvicorn is run from
_audio_abs = _abs(settings.AUDIO_DIR)
os.makedirs(_audio_abs, exist_ok=True)
app.mount("/audio", StaticFiles(directory=_audio_abs), name="audio")

app.include_router(auth.router,      prefix="/api/v1/auth",      tags=["Auth"])
app.include_router(companies.router, prefix="/api/v1/companies", tags=["Companies"])
app.include_router(agents.router,    prefix="/api/v1/agents",    tags=["Agents"])
app.include_router(voice.router,     prefix="/api/v1",           tags=["Voice"])
app.include_router(knowledge.router, prefix="/api/v1/knowledge", tags=["Knowledge"])
app.include_router(calls.router,     prefix="/api/v1/calls",     tags=["Calls"])
app.include_router(whatsapp.router,  prefix="/api/v1/whatsapp",  tags=["WhatsApp"])


@app.get("/health")
async def health():
    audio_dir = _abs(settings.AUDIO_DIR)
    files = len(os.listdir(audio_dir)) if os.path.exists(audio_dir) else 0
    return {
        "status": "healthy",
        "stt": settings.STT_ENGINE,
        "llm": settings.LLM_ENGINE,
        "tts": settings.TTS_ENGINE,
        "audio_dir": audio_dir,
        "audio_files": files,
    }