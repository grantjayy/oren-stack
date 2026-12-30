"""Name the chat in each Codex Pooler request, so Pooler carries it over one WebSocket to OpenAI.

Pooler bridges a streaming /v1/responses request to its WebSocket only when a header names the session.
Hermes core sends such a header to its built-in `openai-codex` provider alone, and Pooler is a custom provider.
Model calls outside the chat loop (summaries, title writing) do not pass this middleware and stay on HTTP.
"""

import hashlib
from functools import partial
from typing import Any

from hermes_cli.config import load_config_readonly

HEADER = "x-codex-session-id"


def _is_pooler(base_url: str) -> bool:
    provider = (load_config_readonly().get("providers") or {}).get("codex-pooler") or {}
    configured = str(provider.get("base_url") or "").rstrip("/")
    return bool(configured) and base_url.rstrip("/") == configured


def _in_share(session_id: str, share: int) -> bool:
    """Whether this chat is in the first `share` percent. The same chat always gets the same answer."""
    return int.from_bytes(hashlib.sha256(session_id.encode()).digest()[:8]) % 100 < share


def name_session(ctx: Any, request: dict[str, Any], session_id: str = "", base_url: str = "",
                 api_mode: str = "", **_: Any) -> dict[str, Any] | None:
    if api_mode != "codex_responses" or not session_id or not _is_pooler(base_url or ""):
        return None
    if not _in_share(session_id, ctx.get_config("share", 0)):
        return None
    headers = {**(request.get("extra_headers") or {}), HEADER: session_id}
    return {"request": {**request, "extra_headers": headers}, "source": "codex-pooler-websocket"}


def register(ctx: Any) -> None:
    ctx.register_middleware("llm_request", partial(name_session, ctx))
