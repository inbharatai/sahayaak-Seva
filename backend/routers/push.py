from fastapi import APIRouter
from models import PushSubscription
from utils.audit import log_action
from utils.push import get_vapid_public_key, save_subscription, delete_subscription

router = APIRouter(prefix="/api/push", tags=["push"])


@router.get("/vapid-public-key")
def vapid_key():
    return {"public_key": get_vapid_public_key()}


@router.post("/subscribe")
def subscribe(req: PushSubscription):
    save_subscription(req.user_ref, req.subscription)
    log_action("create", "push_subscription", details=f"user={req.user_ref}")
    return {"status": "subscribed"}


@router.delete("/subscribe")
def unsubscribe(body: dict):
    endpoint = body.get("endpoint", "")
    if endpoint:
        delete_subscription(endpoint)
        log_action("delete", "push_subscription")
    return {"status": "unsubscribed"}
