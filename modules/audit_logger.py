import json
from datetime import datetime, timezone
from pathlib import Path


LOG_PATH = Path(__file__).resolve().parent.parent / "audit_logs.jsonl"


def save_log(request: str, sql: str | None, decision: dict) -> None:
    event = {
        "time": datetime.now(timezone.utc).isoformat(),
        "request": request,
        "sql": sql,
        "risk": decision.get("risk"),
        "allowed": decision.get("allowed", False),
        "reason": decision.get("reason"),
    }
    with LOG_PATH.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(event) + "\n")


def recent_logs(limit: int = 25) -> list[dict]:
    """Load recent audit events without requiring a separate logging service."""
    if not LOG_PATH.exists():
        return []
    events = []
    for line in LOG_PATH.read_text(encoding="utf-8").splitlines():
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return list(reversed(events[-limit:]))
