"""
Text-to-Speech Service
"""

import os
import uuid
import asyncio
from concurrent.futures import ThreadPoolExecutor
from typing import Optional

from app.core.config import settings

_executor = ThreadPoolExecutor(max_workers=4)

# Use absolute path so the file is always saved to the same place
# regardless of which directory uvicorn is launched from.
_BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# _BASE_DIR = .../voice-agent/backend


def _audio_dir() -> str:
    """Return absolute path to the audio directory, creating it if needed."""
    path = os.path.join(_BASE_DIR, settings.AUDIO_DIR)
    os.makedirs(path, exist_ok=True)
    return path


async def synthesize_speech(text: str, language: str = None) -> Optional[str]:
    """
    Convert text → speech mp3.
    Returns a relative URL  '/audio/<uuid>.mp3'  served by FastAPI StaticFiles.
    Returns None if TTS is unavailable (app still works, text response is sent).
    """
    if not text or not text.strip():
        return None

    lang = language or settings.TTS_LANGUAGE
    loop = asyncio.get_event_loop()

    if settings.TTS_ENGINE == "gtts":
        filename = f"{uuid.uuid4()}.mp3"
        filepath = os.path.join(_audio_dir(), filename)
        try:
            await loop.run_in_executor(_executor, _gtts, text, lang, filepath)
            if os.path.exists(filepath) and os.path.getsize(filepath) > 0:
                print(f"[tts] gTTS saved → {filepath}")
                return f"/audio/{filename}"
            else:
                print("[tts] gTTS produced empty file, trying pyttsx3...")
        except Exception as e:
            print(f"[tts] gTTS failed ({e}), trying pyttsx3...")

    # pyttsx3 — offline fallback
    filename = f"{uuid.uuid4()}.wav"
    filepath = os.path.join(_audio_dir(), filename)
    try:
        await loop.run_in_executor(_executor, _pyttsx3, text, filepath)
        if os.path.exists(filepath) and os.path.getsize(filepath) > 0:
            print(f"[tts] pyttsx3 saved → {filepath}")
            return f"/audio/{filename}"
    except Exception as e:
        print(f"[tts] pyttsx3 failed ({e})")

    print("[tts] No TTS engine available — text-only response")
    return None


def _gtts(text: str, lang: str, filepath: str):
    from gtts import gTTS
    tts = gTTS(text=text, lang=lang, slow=False)
    tts.save(filepath)


def _pyttsx3(text: str, filepath: str):
    import pyttsx3
    engine = pyttsx3.init()
    engine.setProperty("rate", 165)
    engine.setProperty("volume", 0.95)
    engine.save_to_file(text, filepath)
    engine.runAndWait()