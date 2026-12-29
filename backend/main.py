"""OpenCostLab private, stateless local cost API."""
from __future__ import annotations

import hmac
import json
import os
import re
from typing import Iterable

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse, Response
from starlette.types import ASGIApp, Scope, Receive, Send

from .model import Calculation, BillingImport, BillingExport, Scenario, Usage, Architecture
from .engine import calculate, billing_report, billing_csv, parse_billing, BillingError, scenario, recommend, architecture
from .intelligence import IntelligenceRequest, MappedImport, WideImport, intelligence, mapped_import, wide_import

BODY_LIMIT = 2 * 1024 * 1024
TOKEN_HEADER = b"x-opencostlab-token"
SAFE_HEADERS = [(b"cache-control", b"no-store"),
                (b"x-content-type-options", b"nosniff"),
                (b"referrer-policy", b"no-referrer")]


def no_duplicates(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def reject_constant(_value):
    raise ValueError("nonfinite JSON constant")


def validate_json_shape(value):
    """Reject invalid Unicode escapes and deeply nested JSON before validation/serialization."""
    pending = [(value, 0)]
    while pending:
        node, depth = pending.pop()
        if depth > 16:
            raise ValueError("JSON nested too deeply")
        if isinstance(node, str):
            node.encode("utf-8", errors="strict")
        elif isinstance(node, dict):
            pending.extend((item, depth + 1) for pair in node.items() for item in pair)
        elif isinstance(node, list):
            pending.extend((item, depth + 1) for item in node)



class LocalApiGate:
    """Host/auth/origin checks and bounded body reads before parsing user input."""

    def __init__(self, app: ASGIApp, token: str, hosts: Iterable[str]):
        self.app = app
        self.token = token.encode("ascii")
        self.hosts = frozenset(h.lower() for h in hosts)

    async def __call__(self, scope: Scope, receive: Receive, send: Send):
        if scope["type"] != "http":
            return await self.app(scope, receive, send)
        headers = {}
        for key, value in scope["headers"]:
            headers.setdefault(key.lower(), []).append(value)

        async def secure_send(message):
            if message["type"] == "http.response.start":
                names = {key.lower() for key, _ in message.get("headers", [])}
                message["headers"] = message.get("headers", []) + [item for item in SAFE_HEADERS if item[0] not in names]
            await send(message)

        async def fail(status: int, message: str):
            await JSONResponse({"detail": message}, status_code=status)(scope, receive, secure_send)

        host = headers.get(b"host", [])
        if len(host) != 1:
            return await fail(400, "Invalid host.")
        try:
            host_name = host[0].decode("ascii").lower()
        except UnicodeDecodeError:
            return await fail(400, "Invalid host.")
        base, sep, port = host_name.partition(":")
        if base not in self.hosts or (sep and (not port.isdigit() or len(port) > 5 or not 1 <= int(port) <= 65535)):
            return await fail(400, "Invalid host.")

        if scope["method"] == "GET" and scope["path"] == "/health":
            return await self.app(scope, receive, secure_send)

        # Only the trusted, server-side proxy or local CLI must hold the token.
        # No browser context may call this private API directly.
        auth = headers.get(TOKEN_HEADER, [])
        if len(auth) != 1 or not hmac.compare_digest(auth[0], self.token):
            return await fail(401, "Local API authentication required.")
        if b"origin" in headers or b"sec-fetch-site" in headers:
            return await fail(403, "Direct browser requests are not allowed.")
        if scope["method"] != "POST":
            return await fail(405, "Method not allowed.")
        content_types = headers.get(b"content-type", [])
        if len(content_types) != 1 or not re.fullmatch(rb"application/json(?:\s*;\s*charset=utf-8)?", content_types[0].lower()):
            return await fail(415, "Only UTF-8 JSON is accepted.")
        if b"content-encoding" in headers:
            return await fail(415, "Encoded request bodies are not accepted.")
        limits = headers.get(b"content-length", [])
        if len(limits) > 1 or (limits and not re.fullmatch(rb"[0-9]{1,12}", limits[0])):
            return await fail(400, "Invalid content length.")
        if limits and int(limits[0]) > BODY_LIMIT:
            return await fail(413, "Request exceeds 2 MiB.")
        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            if message["type"] != "http.request":
                return await fail(400, "Invalid request.")
            chunk = message.get("body", b"")
            if len(body) + len(chunk) > BODY_LIMIT:
                return await fail(413, "Request exceeds 2 MiB.")
            body.extend(chunk)
            if not message.get("more_body"):
                break
        if limits and int(limits[0]) != len(body):
            return await fail(400, "Content length mismatch.")
        try:
            parsed = json.loads(body.decode("utf-8"), object_pairs_hook=no_duplicates, parse_constant=reject_constant)
            if not isinstance(parsed, dict):
                raise ValueError
            validate_json_shape(parsed)
        except (ValueError, UnicodeDecodeError, RecursionError):
            return await fail(400, "Invalid JSON object.")
        # Hand the validated, bounded body to FastAPI exactly once.
        consumed = False

        async def replay():
            nonlocal consumed
            if consumed:
                return await receive()
            consumed = True
            return {"type": "http.request", "body": bytes(body), "more_body": False}

        return await self.app(scope, replay, secure_send)


def create_app(token: str | None = None, hosts: Iterable[str] | None = None) -> FastAPI:
    token = token if token is not None else os.getenv("OCL_API_TOKEN", "")
    if not re.fullmatch(r"[A-Za-z0-9_-]{32,128}", token):
        raise RuntimeError("Set a generated OCL_API_TOKEN (32–128 URL-safe characters); no defaults.")
    if hosts is None:
        hosts = os.getenv("OCL_API_HOSTS", "localhost,127.0.0.1,api").split(",")
    names = tuple(h.strip().lower() for h in hosts)
    if not names or not all(re.fullmatch(r"[a-z0-9][a-z0-9.-]{0,252}", h) for h in names):
        raise RuntimeError("OCL_API_HOSTS must contain exact hostnames, not wildcards or URLs.")

    app = FastAPI(title="OpenCostLab", version="0.1.0", docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(LocalApiGate, token=token, hosts=names)

    @app.exception_handler(RequestValidationError)
    async def invalid_request(_request: Request, _exc: RequestValidationError):
        # Validation details may echo credentials, source URLs or billing data.
        return JSONResponse({"detail": "Input failed validation. Check required fields, formats and ranges."}, status_code=422)

    @app.exception_handler(BillingError)
    async def invalid_csv(_request: Request, exc: BillingError):
        return JSONResponse({"detail": str(exc)}, status_code=422)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.post("/v1/calculate")
    def calculate_route(data: Calculation):
        return calculate(data)

    @app.post("/v1/billing/import")
    def import_route(data: BillingImport):
        return billing_report(parse_billing(data.csv))

    @app.post("/v1/billing/export")
    def export_route(data: BillingExport):
        return Response(billing_csv(data.records), media_type="text/csv; charset=utf-8",
                        headers={"Content-Disposition": 'attachment; filename="opencostlab-billing.csv"'})

    @app.post("/v1/billing/intelligence")
    def intelligence_route(data: IntelligenceRequest):
        return intelligence(data)

    @app.post("/v1/billing/map")
    def mapped_import_route(data: MappedImport):
        return mapped_import(data)

    @app.post("/v1/billing/map-wide")
    def wide_import_route(data: WideImport):
        return wide_import(data)

    @app.post("/v1/scenario")
    def scenario_route(data: Scenario):
        return scenario(data)

    @app.post("/v1/recommend")
    def recommend_route(data: Usage):
        return recommend(data)

    @app.post("/v1/architecture")
    def architecture_route(data: Architecture):
        return architecture(data)

    return app
