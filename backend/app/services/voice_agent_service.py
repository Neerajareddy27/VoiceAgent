"""
Voice Agent Orchestration Service
Pipeline: STT → RAG → LLM → TTS → WhatsApp (if booking confirmed)
"""

import time
import asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.company import Agent, CallLog, Company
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
    4. Update session memory
    5. TTS: response → audio
    6. Detect intent & sentiment
    7. Log to DB
    8. If booking confirmed → extract details → send WhatsApp (async, non-blocking)
    """
    start_time = time.time()

    # 1. Load agent + company from DB
    result = await db.execute(select(Agent).where(Agent.id == agent_id))
    agent = result.scalar_one_or_none()
    if not agent:
        return {"error": f"Agent {agent_id} not found"}

    result = await db.execute(select(Company).where(Company.id == agent.company_id))
    company = result.scalar_one_or_none()

    # 2. Speech to Text
    try:
        transcript = await transcribe_audio(audio_bytes)
    except Exception as e:
        return {"error": f"STT failed: {str(e)}"}

    if not transcript.strip():
        return {"error": "Could not understand audio. Please try again."}

    # 3. RAG — retrieve relevant knowledge
    context = await search_knowledge(agent_id, transcript)

    # 4. Get/create conversation history
    history = _sessions.get(session_id, [])

    # 5. LLM response
    try:
        ai_response = await get_ai_response(
            system_prompt=agent.system_prompt or "",
            conversation_history=history,
            user_message=transcript,
            context=context,
        )
    except Exception as e:
        return {"error": f"LLM failed: {str(e)}"}

    # 6. Update session memory
    history.append({"role": "user", "content": transcript})
    history.append({"role": "assistant", "content": ai_response})
    _sessions[session_id] = history[-20:]

    # 7. TTS
    audio_url = None
    try:
        audio_url = await synthesize_speech(ai_response, agent.language)
    except Exception as e:
        print(f"[tts] warning: {e}")

    # 8. Detect intent & sentiment
    # Pass full conversation history so short replies like "yes" / "thanks"
    # still get classified correctly based on the session context
    intent    = detect_intent(transcript, conversation_history=_sessions.get(session_id, []))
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

    # 10. WhatsApp follow-up — fire and forget, never blocks the response
    from app.core.config import settings as _s
    print(f"[whatsapp] intent={intent} | enabled={_s.WHATSAPP_ENABLED} | provider={_s.WHATSAPP_PROVIDER}")
    print(f"[whatsapp] confirmation check: {_looks_like_confirmation(ai_response)}")
    print(f"[whatsapp] agent said: {ai_response[:120]}")
    if intent == "booking" and _looks_like_confirmation(ai_response) and _s.WHATSAPP_ENABLED:
        business_name = company.name if company else "the business"
        print(f"[whatsapp] Triggering background send for {business_name}")
        asyncio.create_task(
            _send_whatsapp_if_booking(
                history=_sessions.get(session_id, []),
                business_name=business_name,
            )
        )
    elif not _s.WHATSAPP_ENABLED:
        print("[whatsapp] Skipped — set WHATSAPP_ENABLED=true in .env")
    elif intent != "booking":
        print(f"[whatsapp] Skipped — intent is '{intent}', not 'booking'")
    elif not _looks_like_confirmation(ai_response):
        print("[whatsapp] Skipped — agent response doesn't look like a confirmation yet")

    return {
        "session_id": session_id,
        "transcript": transcript,
        "text_response": ai_response,
        "audio_url": audio_url,
        "intent": intent,
        "sentiment": sentiment,
        "duration_seconds": round(duration, 2),
    }


def _looks_like_confirmation(agent_response: str) -> bool:
    """
    Check if the agent response signals a confirmed booking.
    Intentionally broad — false positives are fine (extractor will verify).
    """
    text = agent_response.lower()
    confirmation_phrases = [
        "confirmed", "booked", "reserved", "see you",
        "appointment is set", "all set", "noted",
        "we have you down", "looking forward", "scheduled",
        "i'll book", "i will book", "booking is",
        "table is ready", "slot is", "we'll see you",
        "you're all set", "great, so", "perfect, so",
        "wonderful, so", "i've booked", "have you booked",
        "let me confirm", "to confirm", "just to confirm",
        "your reservation", "your appointment",
    ]
    return any(phrase in text for phrase in confirmation_phrases)


async def _send_whatsapp_if_booking(history: list, business_name: str):
    """
    Background task: extract booking details and send WhatsApp confirmation.
    Runs completely in the background — never blocks the voice response.
    """
    try:
        from app.services.booking_extractor import extract_booking_details, format_whatsapp_details
        from app.services.whatsapp_service import send_booking_confirmation

        booking = await extract_booking_details(history)
        if not booking:
            print("[whatsapp] No confirmed booking detected in conversation")
            return

        details = format_whatsapp_details(booking, business_name)

        if not details["customer_phone"]:
            print("[whatsapp] No phone number found in booking — cannot send WhatsApp")
            return

        success = await send_booking_confirmation(
            customer_phone=details["customer_phone"],
            customer_name=details["customer_name"],
            business_name=details["business_name"],
            booking_date=details["booking_date"],
            booking_time=details["booking_time"],
        )

        if success:
            print(f"[whatsapp] Confirmation sent to {details['customer_phone']} "
                  f"({details['customer_name']}) for {details['booking_date']} {details['booking_time']}")

    except Exception as e:
        # Never let WhatsApp errors affect the voice response
        print(f"[whatsapp] Background task error: {e}")


def clear_session(session_id: str):
    """End a conversation session."""
    _sessions.pop(session_id, None)


def get_session_history(session_id: str) -> list:
    return _sessions.get(session_id, [])