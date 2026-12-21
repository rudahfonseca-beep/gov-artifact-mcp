from __future__ import annotations

from contextvars import ContextVar

tool_call_id: ContextVar[str | None] = ContextVar("tool_call_id", default=None)
