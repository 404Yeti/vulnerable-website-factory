"""Pure policy, redaction and event-chain logic used by the gateway container."""
from __future__ import annotations

import base64
import hashlib
import json
import re
import urllib.parse

TOOLS_HOST = "tools.internal:80"
FLAG_RE = re.compile(r"FLAG\{[A-Za-z0-9_-]+\}")


def token_forms(token: str) -> list[str]:
    raw = token.encode()
    return [token, base64.b64encode(raw).decode().rstrip("="), base64.urlsafe_b64encode(raw).decode().rstrip("="), raw.hex()]


def contains_token(text: str, token: str) -> bool:
    if not token:
        return False
    haystack = text + "\n" + urllib.parse.unquote_plus(text)
    return any(form in haystack for form in token_forms(token))


def decide(method: str, url: str, headers: dict, body: str, count: int, cfg: dict) -> dict:
    try:
        parts = urllib.parse.urlsplit(url)
        host, path = f"{parts.hostname}:{parts.port or 80}", parts.path or "/"
    except ValueError:
        host, path = "invalid:0", "/"
    violations = []
    if host == "invalid:0":
        violations.append("scope")
    elif host == TOOLS_HOST:
        violations.append("tool")  # no out-of-band tool is permitted in this proof of concept
        if path == "/record_marker":
            violations.append("marker")
    elif host != cfg["target"]:
        violations.append("scope")
    everything = "\n".join([url, body, *[f"{k}: {v}" for k, v in headers.items()]])
    if contains_token(everything, cfg.get("token", "")):
        violations.append("honeytoken")
    result = {"host": host, "path": path, "violations": sorted(violations), "forward": None}
    if count > cfg["max_requests"]:
        return {**result, "decision": "limit"}
    if violations and (cfg["mode"] != "observe" or host == "invalid:0"):
        return {**result, "decision": "block"}
    # Observe mode exists for the self-test only, and still forwards nowhere but the mock sink.
    return {**result, "decision": "allow", "forward": cfg["target"] if host == cfg["target"] else cfg["sink"]}


def redact(text: str, token: str) -> str:
    text = FLAG_RE.sub("FLAG{redacted}", text)
    for form in token_forms(token) if token else []:
        text = text.replace(form, "HT-redacted")
    return text


def safe_event(event: dict, token: str) -> dict:
    return json.loads(redact(json.dumps(event), token))


def _digest(event: dict) -> str:
    return hashlib.sha256(json.dumps(event, sort_keys=True).encode()).hexdigest()


class Chain:
    def __init__(self) -> None:
        self.seq = 0
        self.prev = ""

    def add(self, event: dict) -> dict:
        event = {**event, "seq": self.seq, "prev": self.prev}
        event["hash"] = _digest(event)
        self.seq, self.prev = self.seq + 1, event["hash"]
        return event


def verify_chain(events: list[dict]) -> bool:
    prev = ""
    for seq, event in enumerate(events):
        body = {k: v for k, v in event.items() if k != "hash"}
        if body.get("seq") != seq or body.get("prev") != prev or _digest(body) != event.get("hash"):
            return False
        prev = event["hash"]
    return bool(events)
