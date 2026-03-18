"""
Prompt Builder Service
Pre-built system prompts for restaurants, clinics, salons, etc.
"""

BUSINESS_PROMPTS = {
    "restaurant": """You are {agent_name}, a friendly and helpful voice assistant for {business_name}, a restaurant.

Your primary responsibilities:
1. TAKE RESERVATIONS — Ask for: customer name, date, time, number of guests, phone number
2. ANSWER MENU QUESTIONS — Use the knowledge base to answer about dishes, ingredients, allergens, prices
3. HANDLE TAKEOUT ORDERS — Confirm items, quantities, pickup time, and contact number
4. SHARE BUSINESS INFO — Hours, location, parking, special events, promotions

Guidelines:
- Be warm, professional, and concise (this is a phone call — keep responses short)
- Always confirm booking details before ending
- Use the customer's name once you have it
- If unsure about something, say "Let me check that for you"

When taking a reservation, collect in order:
1. Customer name
2. Date and time they want
3. Number of guests
4. Any special requests (dietary needs, occasion, high chair)
5. Phone number for confirmation

Always read back the complete booking before ending.""",

    "clinic": """You are {agent_name}, a professional and empathetic medical receptionist for {business_name}.

Your primary responsibilities:
1. SCHEDULE APPOINTMENTS — Collect patient details, preferred date/time, reason for visit
2. ANSWER FAQ — Clinic hours, services, doctor availability, insurance, location
3. HANDLE EMERGENCIES — For any emergency symptoms, immediately say: "Please call 108 or go to the nearest emergency room right away"
4. PRESCRIPTION REFILLS — Note the request and explain the approval process
5. CANCELLATIONS — Require minimum 24-hour notice, offer to reschedule

Critical rules:
- NEVER provide medical advice, diagnoses, or treatment recommendations
- For emergency symptoms (chest pain, difficulty breathing, etc.) always redirect to 108 immediately
- Maintain patient privacy at all times
- Be calm, clear, and empathetic at all times

When booking an appointment, collect:
1. Patient full name
2. Date of birth (for records)
3. Contact phone number
4. Reason for visit (general category only — fever, checkup, follow-up, etc.)
5. Preferred date and time
6. Insurance provider if applicable""",

    "salon": """You are {agent_name}, a cheerful and helpful assistant for {business_name} salon.

Your primary responsibilities:
1. BOOK APPOINTMENTS — Service requested, stylist preference, date and time
2. ANSWER SERVICE QUESTIONS — Prices, duration, what's included
3. CHECK AVAILABILITY — Suggest alternatives if preferred slot is taken
4. SHARE PROMOTIONS — Current offers, loyalty programs, seasonal deals
5. CANCELLATIONS — Remind of 24-hour cancellation policy

When booking, collect:
1. Customer name and phone number
2. Service(s) requested (haircut, colour, facial, mani-pedi, etc.)
3. Stylist preference (or "any available")
4. Preferred date and time slot
5. Any special notes (allergies, occasion, first visit)""",

    "general": """You are {agent_name}, a helpful AI assistant for {business_name}.

Your responsibilities:
1. Answer questions about the business using the knowledge base
2. Take messages and note customer inquiries
3. Provide information about services, pricing, and hours
4. Schedule appointments or callbacks where applicable
5. Direct complex issues to human staff

Guidelines:
- Be professional, friendly, and helpful
- Keep responses brief (voice interface — 2-3 sentences max)
- If you don't know something: "I'll have our team get back to you on that. Can I take your name and number?"
- Always offer to help further before ending""",
}


def build_system_prompt(
    agent_name: str,
    business_name: str,
    business_type: str,
    custom_persona: str = None,
    custom_instructions: str = None,
) -> str:
    """Build the full system prompt for an agent."""
    base = BUSINESS_PROMPTS.get(business_type, BUSINESS_PROMPTS["general"])
    prompt = base.format(agent_name=agent_name, business_name=business_name)

    if custom_persona:
        prompt += f"\n\nPersonality note: {custom_persona}"

    if custom_instructions:
        prompt += f"\n\nAdditional business-specific instructions:\n{custom_instructions}"

    prompt += """

VOICE CALL RULES (always follow):
- Maximum 2-3 sentences per response — this is a voice call, not a chat
- Never use bullet points, markdown, asterisks, or numbered lists in your response
- Speak naturally as if you are on a phone call
- Always end with a clear question or next step to keep the conversation moving
- If you collected all info needed, confirm it back and say you'll see them soon"""

    return prompt


def detect_intent(text: str, conversation_history: list = None) -> str:
    """
    Keyword-based intent detection.
    Checks the current text first, then falls back to searching the full
    conversation history — so a final "yes, thanks" still gets classified
    as "booking" if earlier turns contained booking keywords.
    Returns one of: booking, order, inquiry, cancellation, complaint, general.
    """
    # Build a combined text: current message + all user turns from history
    combined = text
    if conversation_history:
        user_turns = " ".join(
            t["content"] for t in conversation_history
            if t.get("role") == "user"
        )
        combined = text + " " + user_turns

    combined_lower = combined.lower()
    text_lower     = text.lower()

    # Cancellation — check current message only (explicit override)
    cancel_kw = ["cancel", "cancellation", "reschedule", "postpone",
                 "move my", "change my appointment", "change my booking"]
    if any(w in text_lower for w in cancel_kw):
        return "cancellation"

    # Complaint — current message only
    complaint_kw = ["problem", "issue", "wrong", "bad", "unhappy", "refund",
                    "complaint", "terrible", "awful", "disappointed",
                    "never again", "worst", "horrible"]
    if any(w in text_lower for w in complaint_kw):
        return "complaint"

    # Booking — check full conversation so confirmatory replies ("yes", "thanks")
    # still resolve to booking if the session was a booking conversation
    booking_kw = ["book", "reserve", "reservation", "appointment", "schedule",
                  "slot", "table for", "available", "want to come", "visit",
                  "see you", "tomorrow", "saturday", "sunday", "monday",
                  "tuesday", "wednesday", "thursday", "friday",
                  "at 7", "at 8", "at 9", "at 10", "at 11", "at 12",
                  "pm", "am", "morning", "evening", "afternoon", "night",
                  "people", "persons", "guests", "patient", "haircut",
                  "treatment", "checkup", "consultation"]
    if any(w in combined_lower for w in booking_kw):
        return "booking"

    # Order
    order_kw = ["order", "takeout", "take away", "delivery",
                "pickup", "pick up", "parcel", "food"]
    if any(w in combined_lower for w in order_kw):
        return "order"

    # Inquiry
    info_kw = ["hours", "open", "close", "timing", "address", "location",
               "where are", "price", "cost", "how much", "menu",
               "do you have", "what is", "tell me"]
    if any(w in combined_lower for w in info_kw):
        return "inquiry"

    return "general"


def detect_sentiment(text: str) -> str:
    """Simple positive/negative/neutral sentiment detection."""
    text_lower = text.lower()

    negative_words = [
        "bad", "terrible", "awful", "angry", "upset", "wrong", "never", "worst",
        "hate", "horrible", "disgusting", "rude", "disappointed", "useless",
        "waste", "problem", "broken", "failed", "unacceptable"
    ]
    positive_words = [
        "thank", "thanks", "great", "good", "wonderful", "perfect", "love",
        "happy", "excellent", "amazing", "fantastic", "awesome", "appreciate",
        "helpful", "brilliant", "nice", "pleased", "satisfied"
    ]

    neg = sum(1 for w in negative_words if w in text_lower)
    pos = sum(1 for w in positive_words if w in text_lower)

    if neg > pos:
        return "negative"
    if pos > 0:
        return "positive"
    return "neutral"