from __future__ import annotations

from typing import Any

from fastapi import Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException


class AppError(Exception):
    def __init__(
        self,
        status: int,
        code: str,
        detail: str,
        title: str | None = None,
        type_uri: str = "about:blank",
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(detail)
        self.status = status
        self.code = code
        self.detail = detail
        self.title = title or code.replace("_", " ").title()
        self.type_uri = type_uri
        self.headers = headers or {}


def problem_response(
    *,
    status: int,
    title: str,
    detail: str,
    code: str,
    request_id: str | None,
    type_uri: str = "about:blank",
    errors: list[dict[str, Any]] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    body: dict[str, Any] = {
        "type": type_uri,
        "title": title,
        "status": status,
        "detail": detail,
        "code": code,
    }
    if request_id:
        body["request_id"] = request_id
    if errors:
        body["errors"] = errors
    hdrs = dict(headers or {})
    hdrs["Content-Type"] = "application/problem+json"
    if request_id:
        hdrs.setdefault("X-Request-ID", request_id)
    return JSONResponse(status_code=status, content=body, headers=hdrs)


def request_id_from(request: Request) -> str | None:
    return getattr(request.state, "request_id", None)


async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    rid = request_id_from(request)
    return problem_response(
        status=exc.status,
        title=exc.title,
        detail=exc.detail,
        code=exc.code,
        request_id=rid,
        type_uri=exc.type_uri,
        headers=exc.headers,
    )


async def http_exception_handler(request: Request, exc: StarletteHTTPException) -> JSONResponse:
    rid = request_id_from(request)
    detail = exc.detail if isinstance(exc.detail, str) else "Request failed"
    return problem_response(
        status=exc.status_code,
        title="HTTP Error",
        detail=detail,
        code=f"http_{exc.status_code}",
        request_id=rid,
        headers=dict(exc.headers) if exc.headers else None,
    )


async def validation_exception_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    rid = request_id_from(request)
    errors = [{"loc": list(e["loc"]), "msg": e["msg"], "type": e["type"]} for e in exc.errors()]
    return problem_response(
        status=422,
        title="Validation Error",
        detail="Request validation failed",
        code="validation_error",
        request_id=rid,
        errors=errors,
    )