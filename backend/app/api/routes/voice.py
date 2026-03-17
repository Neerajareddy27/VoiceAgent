"""
Voice API Routes
POST /api/v1/voice-agent  → main voice pipeline
POST /api/v1/voice-agent/text  → text-only (for testing)
"""

from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.services.voice_agent_service import process_voice_turn, clear_session

router = APIRouter()


@router.post("/voice-agent")
async def voice_agent(
    audio_file: UploadFile = File(...),
    session_id: str = Form(...),
    agent_id: str = Form(...),
    db: AsyncSession = Depends(get_db),
):
    """
    Main voice endpoint.
    Accepts audio file + session_id + agent_id.
    Returns transcription + AI text response + audio URL.
    """
    # Validate file type
    allowed_types = ["audio/wav", "audio/webm", "audio/ogg", "audio/mpeg", "audio/mp4"]
    if audio_file.content_type and audio_file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid audio format. Allowed: {', '.join(allowed_types)}"
        )

    audio_bytes = await audio_file.read()

    if len(audio_bytes) < 100:
        raise HTTPException(status_code=400, detail="Audio file too small")

    result = await process_voice_turn(
        audio_bytes=audio_bytes,
        session_id=session_id,
        agent_id=agent_id,
        db=db,
    )

    if "error" in result:
        raise HTTPException(status_code=422, detail=result["error"])

    return result


@router.post("/voice-agent/text")
async def voice_agent_text(
    text: str = Form(...),
    session_id: str = Form(...),
    agent_id: str = Form(...),
    db: AsyncSession = Depends(get_db),
):
    """
    Text-only mode for testing without microphone.
    Skips STT, still runs LLM + TTS.
    """
    from app.services.llm_service import get_ai_response
    from app.services.tts_service import synthesize_speech
    from app.services.knowledge_service import search_knowledge
    from app.services.prompt_service import detect_intent, detect_sentiment
    from app.services.voice_agent_service import _sessions
    from app.models.company import Agent, CallLog
    from sqlalchemy import select
    import time

    start = time.time()

    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()
    if not agent:
        raise HTTPException(status_code=404, detail="Agent not found")

    context = await search_knowledge(agent_id, text)
    history = _sessions.get(session_id, [])

    ai_response = await get_ai_response(
        system_prompt=agent.system_prompt or "",
        conversation_history=history,
        user_message=text,
        context=context,
    )

    history.append({"role": "user", "content": text})
    history.append({"role": "assistant", "content": ai_response})
    _sessions[session_id] = history[-20:]

    audio_url = None
    try:
        audio_url = await synthesize_speech(ai_response, agent.language)
    except Exception:
        pass

    intent = detect_intent(text)
    sentiment = detect_sentiment(text)

    log = CallLog(
        agent_id=agent_id,
        session_id=session_id,
        caller_transcript=text,
        agent_response=ai_response,
        intent=intent,
        sentiment=sentiment,
        duration_seconds=round(time.time() - start, 2),
    )
    db.add(log)
    await db.commit()

    return {
        "session_id": session_id,
        "transcript": text,
        "text_response": ai_response,
        "audio_url": audio_url,
        "intent": intent,
        "sentiment": sentiment,
    }


@router.delete("/voice-agent/session/{session_id}")
async def end_session(session_id: str):
    """Clear conversation memory for a session."""
    clear_session(session_id)
    return {"message": "Session ended", "session_id": session_id}
