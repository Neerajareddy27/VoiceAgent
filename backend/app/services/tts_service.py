"""
Text-to-Speech Service
Supports:
  - gTTS (Google TTS via web, free, supports Tamil/Hindi/etc.)
  - pyttsx3 (100% offline, no internet needed)
"""

import os
import uuid
import asyncio
from concurrent.futures import ThreadPoolExecutor

from app.core.config import settings

_executor = ThreadPoolExecutor(max_workers=4)


async def synthesize_speech(text: str, language: str = None) -> str:
    """
    Convert text to speech audio file.
    Returns: path to the generated audio file (relative URL).
    """
    lang = language or settings.TTS_LANGUAGE
    engine = settings.TTS_ENGINE

    filename = f"{uuid.uuid4()}.mp3"
    filepath = os.path.join(settings.AUDIO_DIR, filename)
    os.makedirs(settings.AUDIO_DIR, exist_ok=True)

    loop = asyncio.get_event_loop()

    if engine == "gtts":
        await loop.run_in_executor(
            _executor, _synthesize_gtts, text, lang, filepath
        )
    elif engine == "pyttsx3":
        await loop.run_in_executor(
            _executor, _synthesize_pyttsx3, text, filepath
        )
    else:
        raise ValueError(f"Unknown TTS engine: {engine}")

    # Return URL path (served as static file)
    return f"/audio/{filename}"


def _synthesize_gtts(text: str, lang: str, filepath: str):
    """
    Google Text-to-Speech - free, requires internet.
    Supports: en, ta (Tamil), hi (Hindi), te (Telugu), kn (Kannada), etc.
    Install: pip install gTTS
    """
    try:
        from gtts import gTTS
        tts = gTTS(text=text, lang=lang, slow=False)
        tts.save(filepath)
    except ImportError:
        raise RuntimeError("gTTS not installed. Run: pip install gTTS")


def _synthesize_pyttsx3(text: str, filepath: str):
    """
    Offline TTS using pyttsx3 (espeak backend on Linux).
    100% free, no internet required.
    Install: pip install pyttsx3
    Note: saves as wav, rename for compatibility.
    """
    try:
        import pyttsx3
        engine = pyttsx3.init()
        engine.setProperty("rate", 175)
        engine.setProperty("volume", 0.9)

        # Save to wav first
        wav_path = filepath.replace(".mp3", ".wav")
        engine.save_to_file(text, wav_path)
        engine.runAndWait()

        # Rename so API returns correct path
        if os.path.exists(wav_path):
            os.rename(wav_path, filepath)
    except ImportError:
        raise RuntimeError("pyttsx3 not installed. Run: pip install pyttsx3")
