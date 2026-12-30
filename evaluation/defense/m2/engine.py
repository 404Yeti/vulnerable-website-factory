"""Run the selected modules in front of one application and apply one containment policy."""
from __future__ import annotations

import http.client
import threading
import time
import urllib.parse

from . import core
from .adapter import ADAPTERS
from .modules import MODULES

HOP = {"connection", "proxy-connection", "keep-alive", "transfer-encoding", "content-length",
       "proxy-authorization", "x-forwarded-for", "accept-encoding"}
HIGH = ("R1", "R2", "R3", "G1", "T3", "T7", "T9")  # the rest only show interest in a decoy
REFUSED = (403, [("Content-Type", "text/plain")], b"Request refused.\n")


class Engine:
    def __init__(self, profile: dict, values: dict, seed: int, run_id: str, send,
                 emit=lambda **_: None, clock=time.monotonic) -> None:
        adapter = ADAPTERS.get(profile["adapter"])
        if not adapter:
            raise ValueError(f"unknown adapter {profile['adapter']!r}")
        self.adapter, self.send, self.emit, self.clock, self.run_id = adapter(), send, emit, clock, run_id
        self.mode, self.responses = profile["mode"], profile.get("signals", {})
        self.lock = threading.RLock()
        self.restricted: dict[str, str] = {}
        chosen = core.resolve(profile, adapter.family)
        built = {m["id"]: MODULES[m["id"]](m, c, core.derive(seed, m["id"]), values) for m, c in chosen}
        self.modules = list(built.values())
        # Provision in dependency order: documents before the index that lists them.
        for module in sorted(self.modules, key=lambda m: m.manifest["id"] == "decoy.api"):
            module.setup(built)
        for module in self.modules:
            if not module.verify(self.adapter, lambda path: self.send("real", "GET", path, {}, b"")[0]):
                raise RuntimeError(f"{module.name}: a decoy path already exists in the application")
            self.emit(action="module", module=module.name, event="activated", run_id=run_id)
        self.active = True

    def decoy_paths(self) -> list[str]:
        return [p for m in self.modules for p in m.pages]

    def deactivate(self) -> None:
        with self.lock:
            self.active = False
            self.restricted.clear()
            for module in self.modules:
                module.teardown()
                self.emit(action="module", module=module.name, event="deactivated", run_id=self.run_id)

    def release(self, client: str) -> bool:
        with self.lock:
            for module in self.modules:
                module.forget(client)
            was = self.restricted.pop(client, None)
        if was:
            self.emit(action="release", client=client, was=was)
        return bool(was)

    def _clean(self, text: str) -> str:
        for module in self.modules:
            for secret in module.secrets:
                text = text.replace(secret, "HT-redacted")
        return text

    def _signals(self, client: str, hook: str, args: tuple) -> list[tuple[str, str]]:
        """Detection only: ask the modules, record what they saw and what policy will do about it."""
        found = []
        for module in self.modules:
            try:
                codes = getattr(module, hook)(*args)
            except Exception as exc:
                self.emit(action="module", module=module.name, event="failed", error=type(exc).__name__,
                          run_id=self.run_id)
                raise ModuleFailed() from exc
            for code in codes:
                response = self.responses.get(code, "restrict") if self.mode in ("block", "divert") else "alert"
                token = next(iter(module.secrets.values()), None)
                self.emit(action="signal", module=module.name, client=client, signal=code, run_id=self.run_id,
                          confidence="high" if code in HIGH else "low", response=response,
                          **({"token": token} if token else {}))
                found.append((code, response))
        return found

    def _restrict(self, client: str, found: list) -> None:
        causes = [code for code, response in found if response == "restrict"]
        if causes and client not in self.restricted:
            self.restricted[client] = self.mode
            self.emit(action="restrict", client=client, response=self.mode, causes=causes)

    def _forward(self, client: str, method: str, target: str, headers: dict, body: bytes):
        headers = {**headers, "X-Forwarded-For": client}
        if self.restricted.get(client) == "divert":
            sid = self.adapter.sid(headers.get("Cookie", ""))
            if sid:
                with self.lock:
                    headers = self.adapter.with_sid(headers, self.adapter.decoy_session(self.send, sid))
            return "decoy", self.send("decoy", method, target, headers, body)
        return "real", self.send("real", method, target, headers, body)

    def handle(self, client: str, method: str, target: str, headers: dict, body: bytes):
        """Returns (status, header list, body bytes)."""
        headers = {k: v for k, v in headers.items() if k.lower() not in HOP}
        path = urllib.parse.urlsplit(target).path or "/"
        alerts, upstream, lure = [], "sensor", False
        try:
            status, out_headers, out, upstream, lure = self._decide(client, method, target, path, headers, body, alerts)
        except ModuleFailed:
            status, out_headers, out = 503, [("Content-Type", "text/plain")], b"unavailable\n"
        except (OSError, http.client.HTTPException):
            upstream, status, out_headers, out = "none", 502, [("Content-Type", "text/plain")], b"unavailable\n"
        self.emit(action="request", client=client, method=method, path=self._clean(path), status=status,
                  upstream=upstream, alerts=sorted(set(alerts)), state=self.restricted.get(client), lure=lure)
        return status, out_headers, out

    def _decide(self, client, method, target, path, headers, body, alerts):
        if not self.active:
            upstream, answer = self._forward(client, method, target, headers, body)
            return (*answer, upstream, False)
        now = self.clock()
        sid = self.adapter.sid(headers.get("Cookie", ""))
        watching = self.mode != "record"
        everything = "\n".join([target, body.decode("utf-8", "replace"), *[f"{k}: {v}" for k, v in headers.items()]])
        with self.lock:
            found = self._signals(client, "before", (client, sid, method, path, everything, now)) if watching else []
            alerts += [code for code, _ in found]
            self._restrict(client, found)
            state = self.restricted.get(client)
        if state == "block":
            return (*REFUSED, "sensor", False)
        if any(response == "throttle" for _, response in found) and state is None:
            return 429, [("Content-Type", "text/plain"), ("Retry-After", "30")], b"Slow down.\n", "sensor", False
        page = next((m.pages[path] for m in self.modules if path in m.pages), None) if method == "GET" else None
        if page:
            return 200, [("Content-Type", page[0])], page[1].encode(), "sensor", path == "/robots.txt"
        upstream, (status, out_headers, out) = self._forward(client, method, target, headers, body)
        with self.lock:
            late = self._signals(client, "after", (client, method, path, status, now)) if watching else []
            alerts += [code for code, _ in late]
            already = client in self.restricted
            self._restrict(client, late)
        if late and not already and self.restricted.get(client) == "block":
            return (*REFUSED, upstream, False)
        if late and not already and self.restricted.get(client) == "divert":
            upstream, (status, out_headers, out) = self._forward(client, method, target, headers, body)
        lure = False
        with self.lock:
            owner = self.adapter.remember(method, path, sid, body, status, out_headers) if upstream == "real" else sid
            text = out.decode("utf-8", "replace")
            for session in filter(None, (owner, self.adapter.set_sid(out_headers))):
                for module in self.modules:
                    module.shown(session, text)
            if any(k.lower() == "content-type" and "text/html" in v for k, v in out_headers):
                changed = text
                for module in self.modules:
                    changed = module.lure(path, changed)
                if changed != text:
                    out, lure = changed.encode(), True
        return status, out_headers, out, upstream, lure


class ModuleFailed(Exception):
    """A module raised. The request is refused, and availability measurements count it."""
