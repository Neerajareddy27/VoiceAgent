"""
Configuration Settings
All free-tier options supported.
"""

from pydantic_settings import BaseSettings
from typing import Literal
import os


class Settings(BaseSettings):
    # App
    APP_NAME: str = "Voice Agent API"
    SECRET_KEY: str = "change-this-in-production-use-openssl-rand"
    DEBUG: bool = True

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./data/voice_agent.db"

    # Directories
    UPLOAD_DIR: str = "data/uploads"
    AUDIO_DIR: str = "data/audio"
    KNOWLEDGE_DIR: str = "data/knowledge"

    # ─────────────────────────────────────────────
    # STT (Speech-to-Text) - FREE OPTIONS:
    #   "whisper"  → OpenAI Whisper (local, 100% free)
    #   "groq"     → Groq Whisper API (free tier, fast)
    # ─────────────────────────────────────────────
    STT_ENGINE: Literal["whisper", "groq"] = "whisper"
    WHISPER_MODEL: str = "base"  # tiny/base/small/medium/large
    GROQ_API_KEY: str = ""       # Free at console.groq.com

    # ─────────────────────────────────────────────
    # LLM - FREE OPTIONS:
    #   "groq"    → Groq API (free tier: llama3, mixtral)
    #   "ollama"  → Local Ollama (100% free, needs GPU/CPU)
    # ─────────────────────────────────────────────
    LLM_ENGINE: Literal["groq", "ollama"] = "groq"
    GROQ_LLM_MODEL: str = "llama-3.1-8b-instant"   # Free on Groq
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    OLLAMA_MODEL: str = "llama3.2"

    # ─────────────────────────────────────────────
    # TTS (Text-to-Speech) - FREE OPTIONS:
    #   "gtts"   → Google TTS (free, needs internet)
    #   "pyttsx3"→ Local TTS (100% offline, free)
    # ─────────────────────────────────────────────
    TTS_ENGINE: Literal["gtts", "pyttsx3"] = "gtts"
    TTS_LANGUAGE: str = "en"   # "ta" for Tamil, "hi" for Hindi, etc.

    # Vector DB (ChromaDB - 100% free, local)
    CHROMA_PATH: str = "data/chroma"

    # Session timeout (minutes)
    SESSION_TIMEOUT: int = 30

    # ─────────────────────────────────────────────
    # WhatsApp (Meta Cloud API — free, 1,000 conversations/month)
    # Setup guide: https://developers.facebook.com → Create App → WhatsApp
    # ─────────────────────────────────────────────
    WHATSAPP_ENABLED: bool = False
    WHATSAPP_PROVIDER: str = "meta"   # mock | meta | twilio

    # Meta Cloud API
    WHATSAPP_TOKEN: str = ""
    WHATSAPP_PHONE_ID: str = ""
    WHATSAPP_TEMPLATE_NAME: str = "booking_confirmation"

    # Twilio WhatsApp Sandbox
    TWILIO_ACCOUNT_SID: str = ""
    TWILIO_AUTH_TOKEN: str = ""
    TWILIO_WHATSAPP_FROM: str = "whatsapp:+14155238886"

    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()