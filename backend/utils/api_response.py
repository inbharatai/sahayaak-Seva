from datetime import datetime, timezone
from typing import Any

from fastapi import Request


def paginated(items: list[dict[str, Any]], total: int, limit: int, offset: int) -> dict[str, Any]:
    """Return a consistent page envelope for list endpoints."""
    count = len(items)
    return {
        "items": items,
        "pagination": {
            "total": total,
            "limit": limit,
            "offset": offset,
            "count": count,
            "has_more": offset + count < total,
        },
    }


def wants_strict_errors(request: Request) -> bool:
    """Opt-in gate for strict error envelopes (non-breaking default)."""
    query_flag = request.query_params.get("error_format", "").strip().lower()
    if query_flag == "strict":
        return True
    header_flag = request.headers.get("x-error-format", "").strip().lower()
    if header_flag == "strict":
        return True
    custom_header_flag = request.headers.get("x-sahaayak-error-format", "").strip().lower()
    return custom_header_flag == "strict"


def strict_error_payload(
    *,
    status_code: int,
    code: str,
    message: str,
    request_id: str | None = None,
    details: Any | None = None,
) -> dict[str, Any]:
    """Build the strict, structured error envelope."""
    error: dict[str, Any] = {
        "code": code,
        "message": message,
        "status": status_code,
    }
    if request_id:
        error["request_id"] = request_id
    if details is not None:
        error["details"] = details
    return {
        "error": error,
        "meta": {
            "time_utc": datetime.now(timezone.utc).isoformat(),
        },
    }


def legacy_or_strict_error(
    request: Request,
    *,
    status_code: int,
    detail: Any,
    code: str,
    details: Any | None = None,
) -> dict[str, Any]:
    """Return legacy FastAPI detail response unless strict mode is explicitly requested."""
    if not wants_strict_errors(request):
        return {"detail": detail}

    if isinstance(detail, str):
        message = detail
    else:
        message = "Request failed"

    request_id = getattr(getattr(request, "state", object()), "request_id", None)
    return strict_error_payload(
        status_code=status_code,
        code=code,
        message=message,
        request_id=request_id,
        details=details,
    )
