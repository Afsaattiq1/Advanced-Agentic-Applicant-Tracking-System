import time
import uuid
from collections import defaultdict, deque
from typing import Deque, Dict

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware

from backend.app.core.errors import error_payload
from fastapi.responses import JSONResponse

# In-memory sliding window rate limiter for auth endpoints (per IP)
_AUTH_ATTEMPTS: Dict[str, Deque[float]] = defaultdict(deque)
_AUTH_WINDOW_SECONDS = 60
_AUTH_MAX_REQUESTS = 30


class RequestContextMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        req_id = f"req_{uuid.uuid4().hex[:12]}"
        request.state.request_id = req_id

        # Basic rate limiting on auth endpoints
        if request.url.path.startswith("/api/v1/auth/login") or request.url.path.startswith(
            "/api/v1/auth/register"
        ):
            client_ip = request.client.host if request.client else "unknown"
            now = time.time()
            dq = _AUTH_ATTEMPTS[client_ip]
            while dq and now - dq[0] > _AUTH_WINDOW_SECONDS:
                dq.popleft()
            if len(dq) >= _AUTH_MAX_REQUESTS:
                return JSONResponse(
                    status_code=429,
                    content=error_payload(
                        "RATE_LIMITED",
                        "Too many authentication attempts. Please wait a minute.",
                        req_id,
                    ),
                )
            dq.append(now)

        response = await call_next(request)
        response.headers["X-Request-ID"] = req_id
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        return response
