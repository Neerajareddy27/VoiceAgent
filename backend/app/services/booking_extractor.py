"""
Booking Detail Extractor

After the LLM confirms a booking, this service makes a second LLM call
to extract structured data (name, phone, date, time) from the conversation.

Why a second call instead of regex?
  The customer might say "day after tomorrow at half past seven" or
  "Saturday evening around 7-ish for 3 people". A regex can't parse that.
  The LLM can.
"""

import json
import re
from typing import Optional
from app.services.llm_service import get_ai_response


EXTRACTION_PROMPT = """You are a data extraction assistant. 
Extract booking details from the conversation below.
Return ONLY a valid JSON object with these exact keys — nothing else, no markdown:

{
  "customer_name": "string or null",
  "customer_phone": "string or null (digits only, e.g. 9876543210)",
  "booking_date": "string or null (e.g. 'Saturday 21 June' or 'tomorrow')",
  "booking_time": "string or null (e.g. '7:00 PM' or '19:00')",
  "party_size": "string or null (e.g. '4 people')",
  "service": "string or null (e.g. 'haircut', 'general checkup', 'dinner for 2')",
  "booking_confirmed": true or false
}

Rules:
- booking_confirmed must be true ONLY if the agent explicitly confirmed the booking
- If any field is not mentioned in the conversation, set it to null
- For phone numbers, extract digits only — strip +, spaces, dashes
- Return raw JSON only — no explanation, no code block markers"""


async def extract_booking_details(conversation_history: list[dict]) -> Optional[dict]:
    """
    Extract structured booking data from the conversation.
    Returns a dict if a confirmed booking is found, None otherwise.
    
    conversation_history: list of {"role": "user"/"assistant", "content": "..."}
    """
    if not conversation_history:
        return None

    # Build a readable transcript for the extractor
    transcript = "\n".join(
        f"{turn['role'].upper()}: {turn['content']}"
        for turn in conversation_history[-12:]  # last 12 turns is enough
    )

    try:
        raw = await get_ai_response(
            system_prompt=EXTRACTION_PROMPT,
            conversation_history=[],
            user_message=f"Extract booking details from this conversation:\n\n{transcript}",
            context="",
        )

        # Strip any accidental markdown code fences
        raw = raw.strip()
        if raw.startswith("```"):
            raw = re.sub(r"```[a-z]*\n?", "", raw).strip("`").strip()

        data = json.loads(raw)

        # Only return if a confirmed booking was detected
        if not data.get("booking_confirmed"):
            return None

        # Must have at least a name or phone to be useful
        if not data.get("customer_name") and not data.get("customer_phone"):
            return None

        return data

    except (json.JSONDecodeError, Exception) as e:
        print(f"[booking_extractor] Failed to parse: {e} | raw: {raw[:200] if 'raw' in dir() else 'N/A'}")
        return None


def format_whatsapp_details(booking: dict, business_name: str) -> dict:
    """
    Turn raw extracted booking into clean strings for WhatsApp template.
    Fills in sensible defaults for any missing fields.
    """
    return {
        "customer_name":  booking.get("customer_name") or "Guest",
        "customer_phone": booking.get("customer_phone") or "",
        "business_name":  business_name,
        "booking_date":   booking.get("booking_date") or "the date you requested",
        "booking_time":   booking.get("booking_time") or "the time you requested",
        "party_size":     booking.get("party_size") or "",
        "service":        booking.get("service") or "",
    }