import imaplib
import email
from email.header import decode_header
from datetime import datetime, timedelta
import logging

logger = logging.getLogger("sahaayak.email")


def _decode_header_value(raw):
    if not raw:
        return ""
    parts = decode_header(raw)
    result = []
    for data, charset in parts:
        if isinstance(data, bytes):
            result.append(data.decode(charset or "utf-8", errors="replace"))
        else:
            result.append(str(data))
    return " ".join(result)


def _get_body_preview(msg, max_chars=500):
    body = ""
    if msg.is_multipart():
        for part in msg.walk():
            ct = part.get_content_type()
            if ct == "text/plain":
                payload = part.get_payload(decode=True)
                if payload:
                    charset = part.get_content_charset() or "utf-8"
                    body = payload.decode(charset, errors="replace")
                    break
    else:
        payload = msg.get_payload(decode=True)
        if payload:
            charset = msg.get_content_charset() or "utf-8"
            body = payload.decode(charset, errors="replace")
    return body[:max_chars].strip()


def test_imap_connection(email_addr: str, password: str, host: str = "imap.gmail.com") -> bool:
    try:
        mail = imaplib.IMAP4_SSL(host, 993)
        mail.login(email_addr, password)
        mail.logout()
        return True
    except Exception as e:
        logger.warning("IMAP test failed: %s", e)
        return False


def fetch_inbox(email_addr: str, password: str, host: str = "imap.gmail.com",
                days: int = 7, limit: int = 20) -> list[dict]:
    try:
        mail = imaplib.IMAP4_SSL(host, 993)
        mail.login(email_addr, password)
        mail.select("INBOX", readonly=True)

        since = (datetime.now() - timedelta(days=days)).strftime("%d-%b-%Y")
        _, msg_ids = mail.search(None, f'(SINCE "{since}")')
        id_list = msg_ids[0].split()
        if not id_list:
            mail.logout()
            return []

        id_list = id_list[-limit:]  # latest N
        id_list.reverse()  # newest first

        emails = []
        for uid in id_list:
            _, data = mail.fetch(uid, "(RFC822)")
            if not data or not data[0]:
                continue
            raw = data[0][1]
            msg = email.message_from_bytes(raw)
            emails.append({
                "uid": uid.decode() if isinstance(uid, bytes) else str(uid),
                "subject": _decode_header_value(msg.get("Subject", "")),
                "from_addr": _decode_header_value(msg.get("From", "")),
                "date": msg.get("Date", ""),
                "preview": _get_body_preview(msg),
                "is_read": True,
            })

        mail.logout()
        return emails
    except Exception as e:
        logger.error("Inbox fetch failed: %s", e)
        return []


def summarize_inbox(emails: list[dict], target_language: str = "en") -> dict:
    if not emails:
        return {"summary": "No emails to summarize.", "email_count": 0, "language": target_language}

    from utils.ai import ai_complete

    email_text = "\n\n".join(
        f"From: {e['from_addr']}\nSubject: {e['subject']}\nDate: {e['date']}\nPreview: {e['preview']}"
        for e in emails[:20]
    )

    lang_map = {
        "en": "English", "hi": "Hindi", "bn": "Bengali", "ta": "Tamil",
        "te": "Telugu", "mr": "Marathi", "gu": "Gujarati", "kn": "Kannada",
        "ml": "Malayalam", "pa": "Punjabi", "as": "Assamese", "or": "Odia", "ur": "Urdu",
    }
    lang_name = lang_map.get(target_language, "English")

    prompt = (
        f"Summarize these {len(emails)} emails in {lang_name}. "
        "Group by topic, highlight urgent items, and list action items:\n\n"
        f"{email_text[:4000]}"
    )

    summary = ai_complete(
        prompt,
        system="You are an email summarization assistant. Be concise and actionable.",
        max_tokens=1500,
    )

    return {
        "summary": summary or "AI summary unavailable.",
        "email_count": len(emails),
        "language": target_language,
    }
