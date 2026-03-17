"""
LLM Service
Supports:
  - Groq API (free tier: Llama 3.1, Mixtral, Gemma)
  - Ollama (local, 100% free, needs ollama installed)
"""

import httpx
import json
from app.core.config import settings


async def get_ai_response(
    system_prompt: str,
    conversation_history: list[dict],
    user_message: str,
    context: str = "",
) -> str:
    """
    Get AI response from configured LLM.
    Returns text response string.
    """
    engine = settings.LLM_ENGINE

    # Build messages
    messages = []

    # System prompt with RAG context injected
    full_system = system_prompt
    if context:
        full_system += f"\n\n--- BUSINESS KNOWLEDGE ---\n{context}\n---"

    messages.append({"role": "system", "content": full_system})

    # Add conversation history (last 10 turns to keep context window small)
    for turn in conversation_history[-10:]:
        messages.append(turn)

    # Add current user message
    messages.append({"role": "user", "content": user_message})

    if engine == "groq":
        return await _call_groq(messages)
    elif engine == "ollama":
        return await _call_ollama(messages)
    else:
        raise ValueError(f"Unknown LLM engine: {engine}")


async def _call_groq(messages: list[dict]) -> str:
    """
    Groq free tier:
    - llama-3.1-8b-instant  → fastest, great for simple Q&A
    - llama-3.1-70b-versatile → smarter, slower
    - mixtral-8x7b-32768    → great for long context
    Free limits: ~14,400 requests/day on free tier
    """
    if not settings.GROQ_API_KEY:
        raise RuntimeError(
            "GROQ_API_KEY not set. Get free key at https://console.groq.com"
        )

    async with httpx.AsyncClient(timeout=30) as client:
        payload = {
            "model": settings.GROQ_LLM_MODEL,
            "messages": messages,
            "max_tokens": 512,
            "temperature": 0.7,
            "stream": False,
        }
        headers = {
            "Authorization": f"Bearer {settings.GROQ_API_KEY}",
            "Content-Type": "application/json",
        }

        response = await client.post(
            "https://api.groq.com/openai/v1/chat/completions",
            headers=headers,
            json=payload,
        )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"].strip()


async def _call_ollama(messages: list[dict]) -> str:
    """
    Local Ollama (100% free, no API key needed).
    Install: https://ollama.ai
    Pull model: ollama pull llama3.2
    """
    async with httpx.AsyncClient(timeout=60) as client:
        payload = {
            "model": settings.OLLAMA_MODEL,
            "messages": messages,
            "stream": False,
        }

        try:
            response = await client.post(
                f"{settings.OLLAMA_BASE_URL}/api/chat",
                json=payload,
            )
            response.raise_for_status()
            return response.json()["message"]["content"].strip()
        except httpx.ConnectError:
            raise RuntimeError(
                "Cannot connect to Ollama. Make sure it's running: 'ollama serve'"
            )
