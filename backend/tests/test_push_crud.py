"""Comprehensive tests for the Push Notifications router (push.py)."""
import os
from unittest.mock import patch

os.environ["SAHAAYAK_REQUIRE_API_KEY"] = "true"
os.environ["SAHAAYAK_API_KEY"] = "test-secret"

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)
HEADERS = {"x-api-key": "test-secret"}


# ── VAPID Public Key ─────────────────────────────────────────────────────


@patch("routers.push.get_vapid_public_key", return_value="BHxVxmY...")
def test_get_vapid_key(mock_key):
    """GET /api/push/vapid-public-key returns the VAPID public key."""
    res = client.get("/api/push/vapid-public-key", headers=HEADERS)
    assert res.status_code == 200
    assert res.json()["public_key"] == "BHxVxmY..."


@patch("routers.push.get_vapid_public_key", return_value="")
def test_get_vapid_key_empty(mock_key):
    """GET /api/push/vapid-public-key returns empty when not configured."""
    res = client.get("/api/push/vapid-public-key", headers=HEADERS)
    assert res.status_code == 200
    assert res.json()["public_key"] == ""


# ── Subscribe ────────────────────────────────────────────────────────────


@patch("routers.push.save_subscription")
def test_subscribe_success(mock_save):
    """POST /api/push/subscribe saves subscription and returns status."""
    res = client.post(
        "/api/push/subscribe",
        headers=HEADERS,
        json={
            "user_ref": "chw-worker-001",
            "subscription": {
                "endpoint": "https://fcm.googleapis.com/fcm/send/abc123",
                "keys": {"p256dh": "key1", "auth": "key2"},
            },
        },
    )
    assert res.status_code == 200
    assert res.json()["status"] == "subscribed"
    mock_save.assert_called_once()


def test_subscribe_validation_error_empty_user():
    """POST /api/push/subscribe rejects empty user_ref."""
    res = client.post(
        "/api/push/subscribe",
        headers=HEADERS,
        json={"user_ref": "", "subscription": {}},
    )
    assert res.status_code == 422


def test_subscribe_validation_error_missing_subscription():
    """POST /api/push/subscribe rejects missing subscription dict."""
    res = client.post(
        "/api/push/subscribe",
        headers=HEADERS,
        json={"user_ref": "worker-001"},
    )
    assert res.status_code == 422


# ── Unsubscribe ──────────────────────────────────────────────────────────


@patch("routers.push.delete_subscription")
def test_unsubscribe_success(mock_del):
    """DELETE /api/push/subscribe removes subscription by endpoint."""
    res = client.request(
        "DELETE",
        "/api/push/subscribe",
        headers=HEADERS,
        json={"endpoint": "https://fcm.googleapis.com/fcm/send/abc123"},
    )
    assert res.status_code == 200
    assert res.json()["status"] == "unsubscribed"
    mock_del.assert_called_once_with("https://fcm.googleapis.com/fcm/send/abc123")


@patch("routers.push.delete_subscription")
def test_unsubscribe_no_endpoint(mock_del):
    """DELETE /api/push/subscribe with empty endpoint skips deletion gracefully."""
    res = client.request(
        "DELETE",
        "/api/push/subscribe",
        headers=HEADERS,
        json={"endpoint": ""},
    )
    assert res.status_code == 200
    assert res.json()["status"] == "unsubscribed"
    mock_del.assert_not_called()


@patch("routers.push.delete_subscription")
def test_unsubscribe_missing_endpoint(mock_del):
    """DELETE /api/push/subscribe with missing endpoint key skips deletion gracefully."""
    res = client.request(
        "DELETE",
        "/api/push/subscribe",
        headers=HEADERS,
        json={},
    )
    assert res.status_code == 200
    assert res.json()["status"] == "unsubscribed"
    mock_del.assert_not_called()


# ── Auth gate ────────────────────────────────────────────────────────────


def test_push_requires_api_key():
    """All push endpoints require x-api-key header."""
    res = client.get("/api/push/vapid-public-key")
    assert res.status_code == 401
