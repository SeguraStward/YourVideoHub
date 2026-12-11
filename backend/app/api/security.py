"""Security headers for every response (SPEC §8). A pure ASGI middleware: no buffering."""

from starlette.datastructures import MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send


def _policy(**directives: str) -> str:
    return "; ".join(f"{name.replace('_', '-')} {value}" for name, value in directives.items())


# The YouTube IFrame API (ADR-0005) needs exactly two holes, verified by a spike in M3b:
# its loader scripts come from www.youtube.com and the player frame from youtube-nocookie.
# Everything the player itself loads runs inside its frame, under YouTube's own policy.
APP_CSP = _policy(
    default_src="'self'",
    script_src="'self' https://www.youtube.com",
    style_src="'self'",
    img_src="'self' data: https://i.ytimg.com",
    connect_src="'self'",
    frame_src="https://www.youtube-nocookie.com",
    object_src="'none'",
    base_uri="'self'",
    form_action="'self'",
    frame_ancestors="'none'",
)

# Swagger UI (/api/docs) loads from a CDN and uses inline code; it is a developer tool.
DOCS_CSP = _policy(
    default_src="'self'",
    script_src="'self' 'unsafe-inline' https://cdn.jsdelivr.net",
    style_src="'self' 'unsafe-inline' https://cdn.jsdelivr.net",
    img_src="'self' data: https://fastapi.tiangolo.com",
    object_src="'none'",
    frame_ancestors="'none'",
)

STATIC_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    # Must send at least the origin: YouTube's embedded player refuses to play without it.
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Cross-Origin-Opener-Policy": "same-origin",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=(), payment=(), usb=()",
}


class SecurityHeadersMiddleware:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        csp = DOCS_CSP if scope["path"] == "/api/docs" else APP_CSP

        async def send_with_headers(message: Message) -> None:
            if message["type"] == "http.response.start":
                headers = MutableHeaders(scope=message)
                for name, value in STATIC_HEADERS.items():
                    headers.setdefault(name, value)
                headers.setdefault("Content-Security-Policy", csp)
            await send(message)

        await self.app(scope, receive, send_with_headers)
