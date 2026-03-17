"""
Voice Agent Orchestration Service
Ties together: STT → RAG → LLM → TTS
"""

import time
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.company import Agent, CallLog
from app.services.stt_service import transcribe_audio
from app.services.llm_service import get_ai_response
from app.services.tts_service import synthesize_speech
from app.services.knowledge_service import search_knowledge
from app.services.prompt_service import detect_intent, detect_sentiment


# In-memory session store: {session_id: [{"role": "user/assistant", "content": "..."}]}
_sessions: dict[str, list] = {}


async def process_voice_turn(
    audio_bytes: bytes,
    session_id: str,
    agent_id: str,
    db: AsyncSession,
) -> dict:
    """
    Full pipeline:
    1. STT: audio → text
    2. RAG: search knowledge base  
    3. LLM: generate response
    4. TTS: response → audio
    5. Log to DB
    
    Returns: {text_response, audio_url, transcript, intent, session_id}
    """
    start_time = time.time()

    # 1. Load agent from DB
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()

    if not agent:
        return {"error": f"Agent {agent_id} not found"}

    # 2. Speech to Text
    try:
        transcript = await transcribe_audio(audio_bytes)
    except Exception as e:
        return {"error": f"STT failed: {str(e)}"}

    if not transcript.strip():
        return {"error": "Could not understand audio. Please try again."}

    # 3. Retrieve relevant knowledge (RAG)
    context = await search_knowledge(agent_id, transcript)

    # 4. Get/create conversation history
    history = _sessions.get(session_id, [])

    # 5. Get LLM response
    try:
        system_prompt = agent.system_prompt or ""
        ai_response = await get_ai_response(
            system_prompt=system_prompt,
            conversation_history=history,
            user_message=transcript,
            context=context,
        )
    except Exception as e:
        return {"error": f"LLM failed: {str(e)}"}

    # 6. Update conversation history
    history.append({"role": "user", "content": transcript})
    history.append({"role": "assistant", "content": ai_response})
    _sessions[session_id] = history[-20:]  # Keep last 20 messages

    # 7. TTS: Convert response to audio
    audio_url = None
    try:
        audio_url = await synthesize_speech(ai_response, agent.language)
    except Exception as e:
        print(f"TTS warning (response will be text-only): {e}")

    # 8. Detect intent & sentiment for logging
    intent = detect_intent(transcript)
    sentiment = detect_sentiment(transcript)
    duration = time.time() - start_time

    # 9. Log to database
    call_log = CallLog(
        agent_id=agent_id,
        session_id=session_id,
        caller_transcript=transcript,
        agent_response=ai_response,
        intent=intent,
        sentiment=sentiment,
        duration_seconds=duration,
    )
    db.add(call_log)
    await db.commit()

    return {
        "session_id": session_id,
        "transcript": transcript,
        "text_response": ai_response,
        "audio_url": audio_url,
        "intent": intent,
        "sentiment": sentiment,
        "duration_seconds": round(duration, 2),
    }


def clear_session(session_id: str):
    """End a conversation session."""
    _sessions.pop(session_id, None)


def get_session_history(session_id: str) -> list:
    return _sessions.get(session_id, [])
