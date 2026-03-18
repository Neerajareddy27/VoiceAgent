"""
WhatsApp Notification Service

Modes (set WHATSAPP_PROVIDER in .env):
  "mock"   → Stores messages in memory. View at GET /api/v1/whatsapp/inbox
             Zero accounts, zero phone numbers, perfect for local testing.
  "meta"   → Meta Cloud API (free 1,000 conversations/month, needs Meta account)
  "twilio" → Twilio WhatsApp Sandbox (free, needs Twilio account)
"""

import httpx
from datetime import datetime, timezone
from typing import Optional
from app.core.config import settings


# ── Mock inbox (in-memory, for testing without any external account) ──────────
_mock_inbox: list[dict] = []


def get_mock_inbox() -> list[dict]:
    """Return all messages sent in mock mode."""
    return list(reversed(_mock_inbox))   # newest first


def clear_mock_inbox():
    _mock_inbox.clear()


# ── Main send function ─────────────────────────────────────────────────────────

async def send_booking_confirmation(
    customer_phone: str,
    customer_name: str,
    business_name: str,
    booking_date: str,
    booking_time: str,
) -> bool:
    """
    Send a WhatsApp booking confirmation.
    Routes to mock / Meta / Twilio based on WHATSAPP_PROVIDER setting.
    """
    if not settings.WHATSAPP_ENABLED:
        print("[whatsapp] Disabled — set WHATSAPP_ENABLED=true in .env")
        return False

    message = (
        f"Hi {customer_name}, your booking at {business_name} is confirmed "
        f"for {booking_date} at {booking_time}. See you then! "
        f"Reply CANCEL to cancel."
    )

    provider = settings.WHATSAPP_PROVIDER.lower()

    if provider == "mock":
        return _send_mock(customer_phone, customer_name, business_name,
                          booking_date, booking_time, message)
    elif provider == "meta":
        return await _send_meta(customer_phone, customer_name, business_name,
                                booking_date, booking_time)
    elif provider == "twilio":
        return await _send_twilio(customer_phone, message)
    else:
        print(f"[whatsapp] Unknown provider: {provider}. Use mock / meta / twilio")
        return False


# ── Mock provider ─────────────────────────────────────────────────────────────

def _send_mock(phone, name, business, date, time, message) -> bool:
    """Store message in memory. View at GET /api/v1/whatsapp/inbox"""
    entry = {
        "id": len(_mock_inbox) + 1,
        "to": clean_phone(phone) or phone,
        "customer_name": name,
        "business_name": business,
        "booking_date": date,
        "booking_time": time,
        "message": message,
        "status": "delivered",
        "sent_at": datetime.now(timezone.utc).isoformat(),
    }
    _mock_inbox.append(entry)
    print(f"[whatsapp:mock] Message #{entry['id']} to {entry['to']}: {message}")
    return True


# ── Meta Cloud API provider ───────────────────────────────────────────────────

async def _send_meta(phone, name, business, date, time) -> bool:
    """Send via Meta Cloud API using an approved template."""
    print(f"[whatsapp:meta] Attempting send → phone={phone}, name={name}, template={settings.WHATSAPP_TEMPLATE_NAME}")

    if not settings.WHATSAPP_TOKEN:
        print("[whatsapp:meta] ❌ WHATSAPP_TOKEN is empty in .env")
        return False
    if not settings.WHATSAPP_PHONE_ID:
        print("[whatsapp:meta] ❌ WHATSAPP_PHONE_ID is empty in .env")
        return False

    cleaned = clean_phone(phone)
    if not cleaned:
        print(f"[whatsapp:meta] ❌ Could not parse phone number: {phone}. Make sure caller says their number clearly. Expected: 10 digits like 9876543210")
        return False

    print(f"[whatsapp:meta] Sending to: {cleaned}")
    url = f"https://graph.facebook.com/v19.0/{settings.WHATSAPP_PHONE_ID}/messages"

    payload = {
        "messaging_product": "whatsapp",
        "to": cleaned,
        "type": "template",
        "template": {
            "name": settings.WHATSAPP_TEMPLATE_NAME,
            "language": {"code": "en"},
            "components": [{
                "type": "body",
                "parameters": [
                    {"type": "text", "text": name},
                    {"type": "text", "text": business},
                    {"type": "text", "text": date},
                    {"type": "text", "text": time},
                ],
            }],
        },
    }

    print(f"[whatsapp:meta] Payload: {payload}")

    try:
        async with httpx.AsyncClient(timeout=15) as client:
            r = await client.post(url,
                headers={"Authorization": f"Bearer {settings.WHATSAPP_TOKEN}",
                         "Content-Type": "application/json"},
                json=payload)

        print(f"[whatsapp:meta] Response status: {r.status_code}")
        print(f"[whatsapp:meta] Response body: {r.text}")

        if r.status_code == 200:
            print(f"[whatsapp:meta] ✅ Message sent to {cleaned}")
            return True

        # Parse error for common issues
        try:
            err = r.json().get("error", {})
            code = err.get("code")
            msg  = err.get("message", "")
            if code == 190:
                print("[whatsapp:meta] ❌ Token expired or invalid. Regenerate at developers.facebook.com")
            elif code == 131030:
                print("[whatsapp:meta] ❌ Recipient phone not in test whitelist. Add it at Meta App → WhatsApp → API Setup")
            elif code == 132001:
                print(f"[whatsapp:meta] ❌ Template '{settings.WHATSAPP_TEMPLATE_NAME}' not found or not approved")
            elif code == 131026:
                print("[whatsapp:meta] ❌ Recipient has not opted in to receive messages")
            else:
                print(f"[whatsapp:meta] ❌ API error {code}: {msg}")
        except Exception:
            pass

        return False

    except Exception as e:
        print(f"[whatsapp:meta] ❌ Network error: {e}")
        return False


# ── Twilio WhatsApp Sandbox provider ─────────────────────────────────────────

async def _send_twilio(phone: str, message: str) -> bool:
    """
    Send via Twilio WhatsApp Sandbox.
    Recipient must have joined the sandbox first by texting the join code.
    """
    if not settings.TWILIO_ACCOUNT_SID or not settings.TWILIO_AUTH_TOKEN:
        print("[whatsapp:twilio] Missing TWILIO_ACCOUNT_SID or TWILIO_AUTH_TOKEN")
        return False

    cleaned = clean_phone(phone)
    if not cleaned:
        print(f"[whatsapp:twilio] Bad phone: {phone}")
        return False

    url = f"https://api.twilio.com/2010-04-01/Accounts/{settings.TWILIO_ACCOUNT_SID}/Messages.json"
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            r = await client.post(url,
                auth=(settings.TWILIO_ACCOUNT_SID, settings.TWILIO_AUTH_TOKEN),
                data={
                    "From": settings.TWILIO_WHATSAPP_FROM,
                    "To": f"whatsapp:+{cleaned}",
                    "Body": message,
                })
        if r.status_code in (200, 201):
            print(f"[whatsapp:twilio] Sent to +{cleaned}")
            return True
        print(f"[whatsapp:twilio] Failed {r.status_code}: {r.text}")
        return False
    except Exception as e:
        print(f"[whatsapp:twilio] Error: {e}")
        return False


# ── Utility ───────────────────────────────────────────────────────────────────

def clean_phone(phone: str) -> Optional[str]:
    """Normalise to international digits only. 10-digit numbers get +91 prefix."""
    if not phone:
        return None
    digits = "".join(c for c in phone if c.isdigit())
    if not digits:
        return None
    if len(digits) == 10:
        return "91" + digits
    if len(digits) >= 11:
        return digits
    return None