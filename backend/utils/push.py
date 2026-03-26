import os
import json
import logging
from database import get_db

logger = logging.getLogger("sahaayak.push")


def _get_vapid_keys() -> tuple[str, str]:
    """Get VAPID keys from env, app_config, or auto-generate."""
    priv = os.getenv("VAPID_PRIVATE_KEY", "")
    pub = os.getenv("VAPID_PUBLIC_KEY", "")
    if priv and pub:
        return priv, pub

    # Try app_config
    try:
        with get_db() as conn:
            row = conn.execute("SELECT value FROM app_config WHERE key = 'vapid_keys'").fetchone()
        if row:
            keys = json.loads(row["value"])
            return keys["private"], keys["public"]
    except Exception:
        pass

    # Auto-generate
    try:
        from py_vapid import Vapid
        v = Vapid()
        v.generate_keys()
        priv = v.private_pem().decode()
        pub = v.public_key_urlsafe_base64()
        with get_db() as conn:
            conn.execute(
                "INSERT OR REPLACE INTO app_config (key, value) VALUES ('vapid_keys', ?)",
                (json.dumps({"private": priv, "public": pub}),),
            )
        return priv, pub
    except Exception as e:
        logger.warning("VAPID key generation failed: %s", e)
        return "", ""


def get_vapid_public_key() -> str:
    _, pub = _get_vapid_keys()
    return pub


def save_subscription(user_ref: str, subscription: dict):
    endpoint = subscription.get("endpoint", "")
    if not endpoint:
        return
    sub_json = json.dumps(subscription)
    with get_db() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO push_subscriptions (user_ref, endpoint, subscription_json) VALUES (?, ?, ?)",
            (user_ref, endpoint, sub_json),
        )


def delete_subscription(endpoint: str):
    with get_db() as conn:
        conn.execute("DELETE FROM push_subscriptions WHERE endpoint = ?", (endpoint,))


def send_push(subscription_json: str, title: str, body: str, url: str = None):
    try:
        from pywebpush import webpush
        priv, _ = _get_vapid_keys()
        if not priv:
            return
        vapid_email = os.getenv("VAPID_EMAIL", "mailto:admin@sahaayakseva.app")
        payload = json.dumps({"title": title, "body": body, "url": url or "/"})
        sub = json.loads(subscription_json) if isinstance(subscription_json, str) else subscription_json
        webpush(
            subscription_info=sub,
            data=payload,
            vapid_private_key=priv,
            vapid_claims={"sub": vapid_email},
        )
    except Exception as e:
        logger.warning("Push send failed: %s", e)


def broadcast_push(title: str, body: str, url: str = None):
    try:
        with get_db() as conn:
            rows = conn.execute("SELECT subscription_json FROM push_subscriptions").fetchall()
        for row in rows:
            send_push(row["subscription_json"], title, body, url)
    except Exception as e:
        logger.warning("Broadcast push failed: %s", e)
