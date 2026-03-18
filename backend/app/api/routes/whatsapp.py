"""
WhatsApp Mock Inbox Routes
View and manage the mock inbox during local testing.

GET  /api/v1/whatsapp/inbox        → list all mock messages (newest first)
DELETE /api/v1/whatsapp/inbox      → clear the inbox
GET  /api/v1/whatsapp/inbox/html   → visual inbox page in browser
"""

from fastapi import APIRouter
from fastapi.responses import HTMLResponse
from app.services.whatsapp_service import get_mock_inbox, clear_mock_inbox

router = APIRouter()


@router.get("/inbox")
async def get_inbox():
    """Return all mock WhatsApp messages as JSON."""
    messages = get_mock_inbox()
    return {
        "count": len(messages),
        "messages": messages,
    }


@router.delete("/inbox")
async def clear_inbox():
    """Clear all mock messages."""
    clear_mock_inbox()
    return {"message": "Inbox cleared"}


@router.get("/inbox/view", response_class=HTMLResponse)
async def view_inbox():
    """
    Visual inbox — open this in your browser to see sent WhatsApp messages.
    http://localhost:8000/api/v1/whatsapp/inbox/view
    """
    messages = get_mock_inbox()

    cards = ""
    if not messages:
        cards = """
        <div style="text-align:center;padding:60px 20px;color:#64748b">
            <div style="font-size:48px;margin-bottom:12px">📭</div>
            <p style="font-size:16px">No messages yet.</p>
            <p style="font-size:13px;margin-top:6px">Complete a booking call and the confirmation will appear here.</p>
        </div>"""
    else:
        for m in messages:
            cards += f"""
            <div style="background:#1a1d27;border:1px solid #2d3148;border-radius:12px;
                        padding:16px 20px;margin-bottom:12px">
                <div style="display:flex;justify-content:space-between;align-items:flex-start;margin-bottom:10px">
                    <div>
                        <span style="font-weight:600;color:#e2e8f0;font-size:15px">
                            {m['customer_name']}
                        </span>
                        <span style="color:#64748b;font-size:13px;margin-left:10px">
                            +{m['to']}
                        </span>
                    </div>
                    <span style="background:#22c55e22;color:#22c55e;border-radius:20px;
                                 padding:2px 10px;font-size:11px;font-weight:600">
                        ✓ {m['status']}
                    </span>
                </div>
                <div style="background:#0f1117;border-radius:8px;padding:12px 14px;
                            font-size:14px;color:#e2e8f0;line-height:1.6;margin-bottom:10px">
                    {m['message']}
                </div>
                <div style="display:flex;gap:16px;font-size:12px;color:#64748b">
                    <span>📅 {m['booking_date']}</span>
                    <span>⏰ {m['booking_time']}</span>
                    <span>🏢 {m['business_name']}</span>
                    <span style="margin-left:auto">{m['sent_at'][:19].replace('T', ' ')} UTC</span>
                </div>
            </div>"""

    count_badge = f"{len(messages)} message{'s' if len(messages) != 1 else ''}"

    html = f"""<!DOCTYPE html>
<html>
<head>
    <title>WhatsApp Mock Inbox</title>
    <meta name="viewport" content="width=device-width,initial-scale=1">
    <style>
        * {{ box-sizing: border-box; margin: 0; padding: 0 }}
        body {{ background: #0f1117; color: #e2e8f0; font-family: -apple-system, sans-serif;
                min-height: 100vh; padding: 24px }}
        .header {{ display: flex; align-items: center; justify-content: space-between;
                   margin-bottom: 24px; max-width: 700px; margin-left: auto;
                   margin-right: auto; padding-bottom: 16px;
                   border-bottom: 1px solid #2d3148 }}
        .title {{ font-size: 20px; font-weight: 700 }}
        .subtitle {{ font-size: 13px; color: #64748b; margin-top: 2px }}
        .badge {{ background: #6c63ff22; color: #a78bfa; border-radius: 20px;
                  padding: 4px 12px; font-size: 12px; font-weight: 600 }}
        .actions {{ display: flex; gap: 10px; align-items: center }}
        .btn {{ padding: 7px 14px; border-radius: 8px; border: 1px solid #2d3148;
                background: transparent; color: #64748b; cursor: pointer;
                font-size: 12px; text-decoration: none }}
        .btn:hover {{ background: #1a1d27; color: #e2e8f0 }}
        .container {{ max-width: 700px; margin: 0 auto }}
        .refresh-note {{ font-size:12px;color:#64748b;text-align:center;
                         margin-top:20px }}
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <div>
                <div class="title">📱 WhatsApp Mock Inbox</div>
                <div class="subtitle">Messages sent during testing (mock mode)</div>
            </div>
            <div class="actions">
                <span class="badge">{count_badge}</span>
                <a href="/api/v1/whatsapp/inbox/view" class="btn">↻ Refresh</a>
                <a href="#" class="btn" onclick="clearInbox()">🗑 Clear</a>
            </div>
        </div>
        {cards}
        <p class="refresh-note">
            This page shows messages sent while WHATSAPP_PROVIDER=mock.<br>
            Refresh after completing a booking call to see new messages.
        </p>
    </div>
    <script>
        async function clearInbox() {{
            if (!confirm('Clear all messages?')) return;
            await fetch('/api/v1/whatsapp/inbox', {{ method: 'DELETE' }});
            location.reload();
        }}
        // Auto-refresh every 5 seconds
        setTimeout(() => location.reload(), 5000);
    </script>
</body>
</html>"""
    return html