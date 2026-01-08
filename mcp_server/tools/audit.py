import time
from typing import Any, Dict, Callable
from sqlalchemy.orm import Session
from ..db import ToolCall

def record_tool_call(
    db: Session,
    run_id: str,
    tool_name: str,
    started: float,
    request_json: Dict[str, Any],
    ok: bool,
    response_json: Dict[str, Any],
    error: str | None = None,
) -> int:
    latency_ms = int((time.time() - started) * 1000)
    status = "ok" if ok else "error"
    payload = {
        "ok": ok,
        "error": error,
        "result": response_json,
    }
    row = ToolCall(
        run_id=run_id,
        tool_name=tool_name,
        status=status,
        latency_ms=latency_ms,
        request_json=request_json,
        response_json=payload,
    )
    db.add(row)
    db.commit()
    return latency_ms
