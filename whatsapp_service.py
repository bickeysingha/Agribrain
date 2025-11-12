import os
from typing import Optional

try:
    from twilio.rest import Client
except Exception:
    Client = None

from dotenv import load_dotenv

load_dotenv()

_ACCOUNT_SID = os.environ.get("TWILIO_ACCOUNT_SID")
_AUTH_TOKEN = os.environ.get("TWILIO_AUTH_TOKEN")
# Example: 'whatsapp:+14155238886' (Twilio sandbox number or your WhatsApp-enabled sender)
_WHATSAPP_FROM = os.environ.get("TWILIO_WHATSAPP_FROM")
_DRY_RUN = os.environ.get("WHATSAPP_DRY_RUN", "true").lower() in ("1", "true", "yes")


def is_configured() -> bool:
    return Client is not None and _ACCOUNT_SID and _AUTH_TOKEN and _WHATSAPP_FROM


def send_whatsapp_message(to_number: str, body: str, dry_run: Optional[bool] = None) -> dict:
    """Send a WhatsApp message via Twilio.

    to_number: phone number in E.164 format, e.g. +919876543210 or with whatsapp: prefix.
    body: message text to send.
    dry_run: if True, do not actually call Twilio (overrides env). If None, obey env.

    Returns a dict with keys: success (bool), sid (str|None), error (str|None)
    """
    if dry_run is None:
        dry_run = _DRY_RUN

    # Normalize to Twilio WhatsApp format
    if not to_number:
        return {"success": False, "sid": None, "error": "No recipient number provided"}

    # Accept either '+919...' or 'whatsapp:+919...'
    if not to_number.startswith("whatsapp:"):
        to = f"whatsapp:{to_number}"
    else:
        to = to_number

    if dry_run:
        # Don't actually send - helpful for local tests
        return {"success": True, "sid": "dry-run", "error": None}

    if not is_configured():
        return {"success": False, "sid": None, "error": "Twilio not configured (missing env vars or package)"}

    try:
        client = Client(_ACCOUNT_SID, _AUTH_TOKEN)
        message = client.messages.create(
            body=body,
            from_=_WHATSAPP_FROM,
            to=to
        )
        return {"success": True, "sid": getattr(message, 'sid', None), "error": None}
    except Exception as e:
        return {"success": False, "sid": None, "error": str(e)}


if __name__ == "__main__":
    # Quick manual test helper
    print("WhatsApp service configured:", is_configured())
    print("Dry run mode:", _DRY_RUN)