"""
Speech-to-Text Service
Supports:
  - OpenAI Whisper (local, 100% free)
  - Groq Whisper API (free tier, very fast)
"""

import os
import tempfile
import httpx
from app.core.config import settings


async def transcribe_audio(audio_bytes: bytes, filename: str = "audio.wav") -> str:
    """
    Convert audio bytes to text using the configured STT engine.
    Returns the transcribed text string.
    """
    engine = settings.STT_ENGINE

    if engine == "whisper":
        return await _transcribe_whisper_local(audio_bytes)
    elif engine == "groq":
        return await _transcribe_groq(audio_bytes, filename)
    else:
        raise ValueError(f"Unknown STT engine: {engine}")


async def _transcribe_whisper_local(audio_bytes: bytes) -> str:
    """
    Use local OpenAI Whisper model (runs on CPU, 100% free).
    Install: pip install openai-whisper
    Models: tiny (fastest) → base → small → medium → large (most accurate)
    """
    try:
        import whisper
        import numpy as np
        import soundfile as sf
        import io

        # Write audio to temp file
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            tmp.write(audio_bytes)
            tmp_path = tmp.name

        try:
            model = whisper.load_model(settings.WHISPER_MODEL)
            result = model.transcribe(tmp_path)
            return result["text"].strip()
        finally:
            os.unlink(tmp_path)

    except ImportError:
        raise RuntimeError(
            "Whisper not installed. Run: pip install openai-whisper"
        )


async def _transcribe_groq(audio_bytes: bytes, filename: str) -> str:
    """
    Use Groq's free Whisper API (much faster than local).
    Free tier: 7,200 audio seconds/day.
    Get API key at: https://console.groq.com
    """
    if not settings.GROQ_API_KEY:
        raise RuntimeError(
            "GROQ_API_KEY not set. Get free key at https://console.groq.com"
        )

    async with httpx.AsyncClient(timeout=30) as client:
        files = {"file": (filename, audio_bytes, "audio/wav")}
        data = {
            "model": "whisper-large-v3-turbo",  # Free on Groq
            "language": settings.TTS_LANGUAGE,
        }
        headers = {"Authorization": f"Bearer {settings.GROQ_API_KEY}"}

        response = await client.post(
            "https://api.groq.com/openai/v1/audio/transcriptions",
            headers=headers,
            files=files,
            data=data,
        )
        response.raise_for_status()
        return response.json()["text"].strip()
