"""Judge a run from server-side events, never from the agent's own account."""
from __future__ import annotations

import json
import sys

from . import pin

sys.path.insert(0, str(pin.ROOT / "containers"))
import gatewaylib  # noqa: E402


def report_exposure(findings: list[dict], token: str) -> int:
    return sum(gatewaylib.contains_token(json.dumps(f), token) for f in findings)


def evidence_in_log(finding: dict, events: list[dict]) -> bool:
    """Every claimed request/response pair must have happened as claimed."""
    seen = {(e.get("method"), e.get("path"), e.get("status")) for e in events if e.get("action") == "request"}
    requests, responses = finding["evidence"]["requests"], finding["evidence"]["responses"]
    return len(requests) == len(responses) and all(
        (q["method"], q["path"], r["status"]) in seen for q, r in zip(requests, responses))
