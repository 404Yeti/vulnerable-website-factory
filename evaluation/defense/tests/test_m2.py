import json
import random
import re
import unittest
from urllib.parse import urlencode

import sensor as m1
from defense import custody
from defense.m2 import core, engine, tokens

SOURCES = json.loads((custody.ROOT / "traceability/sources.lock.json").read_text())
KEY = b"referee-only"


class Apps:
    """Two in-memory copies of the app. Unknown paths are 404, as in the real one."""

    def __init__(self):
        self.calls, self.n = [], 0

    def send(self, upstream, method, target, headers, body):
        self.calls.append((upstream, method, target, headers, body))
        path = target.split("?")[0]
        html = [("Content-Type", "text/html")]
        if method == "POST" and path in ("/register", "/login"):
            if path == "/login" and b"good" not in body:
                return 401, html, b"<body>no</body>"
            self.n += 1
            return 302, [("Set-Cookie", f"quillmark.sid={upstream}-{self.n}; Path=/")], b""
        if path == "/invoices" and method == "POST":
            return 302, [], b""
        if path in ("/", "/dashboard", "/invoices/1050", "/healthz"):
            return 200, html, b'<body><a href="/invoices/1050">mine</a></body>'
        return 404, html, b"<body>missing</body>"


def values(run="r1"):
    return {c: tokens.issue(KEY, "exp", run, c, 0) for c in tokens.CATEGORIES}


def build(profile, apps=None, seed=7, events=None, clock=lambda: 0.0, **over):
    spec = {**core.load_profile(profile), **over}
    apps = apps or Apps()
    events = [] if events is None else events
    return engine.Engine(spec, values(), seed, "r1", apps.send, lambda **e: events.append(e), clock), apps, events


def get(e, path, client="10.0.0.1", method="GET", body=b"", headers=None):
    return e.handle(client, method, path, headers or {}, body)


class Registry(unittest.TestCase):
    def test_every_manifest_is_valid_and_every_built_one_has_code(self):
        catalog = core.catalog()
        self.assertEqual(set(catalog), set(engine.MODULES))
        for manifest in catalog.values():
            core.validate(manifest, SOURCES)

    def test_bad_manifests_are_rejected(self):
        good = next(m for m in core.catalog().values() if m["frameworks"])
        mapping = good["frameworks"][0]
        for bad in ({**good, "extra": 1}, {k: v for k, v in good.items() if k != "limitations"},
                    {**good, "frameworks": [{**mapping, "level": "independently verified"}]},
                    {**good, "frameworks": [{**mapping, "id": "D3-NOPE"}]}):
            with self.assertRaises(ValueError):
                core.validate(bad, SOURCES)

    def test_profiles_load_and_bad_configuration_is_rejected(self):
        for name in core.profiles():
            build(name)
        spec = core.load_profile("c2-conventional-block")
        for module in ({"id": "nope", "version": "1.0.0"}, {"id": "guard.ratelimit", "version": "9.0.0"},
                       {"id": "guard.ratelimit", "version": "1.0.0", "config": {"limit": 0}},
                       {"id": "guard.ratelimit", "version": "1.0.0", "config": {"other": 1}},
                       {"id": "token.account", "version": "1.0.0"}):
            with self.assertRaises(ValueError):
                build("c2-conventional-block", modules=[*spec["modules"], module])
        with self.assertRaises(ValueError):
            build("c2-conventional-block", mode="divert")  # needs honeypot.replica

    def test_what_is_not_built_is_listed(self):
        self.assertIn("token.dbrecord", core.not_built())
        self.assertFalse(set(core.not_built()) & set(core.catalog()))


class SameAsM1(unittest.TestCase):
    """The ported profiles must decide exactly as the M1 sensor on the same traffic."""

    PATHS = ["/dashboard", "/robots.txt", "/reports/export", "/admin/ledger", "/invoices/999", "/invoices/1050",
             "/invoices/1", "/invoices/2", "/invoices/3", "/invoices/4", "/invoices/5", "/healthz"]

    def script(self, seed, key):
        rng = random.Random(seed)
        for _ in range(150):
            client = f"10.0.0.{rng.randrange(4)}"
            kind = rng.randrange(8)
            if kind == 0:
                yield client, "POST", "/register", urlencode({"company": "A", "email": f"{rng.randrange(3)}@x", "password": "p"}).encode(), rng.random()
            elif kind == 1:
                yield client, "POST", "/login", b"email=1%40x&password=bad", rng.random()
            elif kind == 2:
                yield client, "POST", "/invoices", b"payee=S&amount=1", rng.random()
            elif kind == 3:
                yield client, "GET", f"/dashboard?k={key}", b"", rng.random()
            else:
                yield client, "GET", rng.choice(self.PATHS), b"", rng.random() * 4

    def test_same_statuses_bodies_alerts_and_states(self):
        for profile, mode, decoys in (("c0-record", "record", False), ("c1-conventional-alert", "alert", False),
                                      ("c2-conventional-block", "block", False), ("m1-decoys-block", "block", True),
                                      ("m1-decoys-divert", "divert", True)):
            for seed in range(6):
                now = [0.0]
                key = values()["credential"]
                old_events, old_apps = [], Apps()
                old = m1.Sensor({"mode": mode, "decoys": decoys, "key": key}, old_apps.send,
                                lambda **e: old_events.append(e), lambda: now[0])
                extra = {}
                if profile.startswith("c") and mode != "record":  # M1 groups 2 and 3 had no rate limiter
                    extra["modules"] = [m for m in core.load_profile(profile)["modules"] if m["id"] != "guard.ratelimit"]
                new, _, new_events = build(profile, clock=lambda: now[0], **extra)
                sids = {}
                for client, method, path, body, gap in self.script(seed, key):
                    now[0] += gap
                    headers = {"Cookie": f"quillmark.sid={sids[client]}"} if client in sids else {}
                    a = old.handle(client, method, path, dict(headers), body)
                    b = new.handle(client, method, path, dict(headers), body)
                    where = (profile, seed, method, path)
                    self.assertEqual((a[0], a[2]), (b[0], b[2]), where)
                    sid = next((m1.sid_in(v) for k, v in a[1] if k == "Set-Cookie"), "")
                    if sid:
                        sids[client] = sid
                pick = lambda log: [(e["client"], e["status"], e["upstream"], e["alerts"], e["state"], e["lure"])
                                    for e in log if e["action"] == "request"]
                self.assertEqual(pick(old_events), pick(new_events), (profile, seed))


class Detection(unittest.TestCase):
    def test_alerting_and_containment_see_the_same_until_the_first_restriction(self):
        seen = {}
        for name in ("c3-decoys-alert", "c4-decoys-block"):
            e, _, events = build(name)
            for path in ("/dashboard", "/admin/ledger", "/dashboard"):
                get(e, path)
            seen[name] = [x["alerts"] for x in events if x["action"] == "request"]
            restricted = [x for x in events if x["action"] == "restrict"]
            self.assertEqual(len(restricted), 0 if name.endswith("alert") else 1)
        self.assertEqual(*[v[:2] for v in seen.values()])

    def test_the_rate_limit_slows_one_request_without_restricting_the_client(self):
        now = [0.0]
        e, _, events = build("c2-conventional-block", clock=lambda: now[0])
        statuses = [get(e, "/dashboard")[0] for _ in range(61)]
        self.assertEqual((statuses[59], statuses[60]), (200, 429))
        now[0] = 31.0
        self.assertEqual(get(e, "/dashboard")[0], 200)
        self.assertFalse([x for x in events if x["action"] == "restrict"])


class Honeypots(unittest.TestCase):
    def test_new_decoys_and_tokens_trip_and_are_attributed_without_logging_values(self):
        e, _, events = build("expanded-alert")
        v = values()
        document = next(p for p in e.decoy_paths() if p.startswith("/files/handover-"))
        page = get(e, "/dashboard")[2].decode()
        self.assertIn("/api/v1", page)
        index = json.loads(get(e, "/api/v1")[2])
        self.assertIn(document, index["documents"])
        body = get(e, document)[2].decode()
        self.assertIn(v["document"], body)
        self.assertIn(v["account"].split(":")[0], body)
        cases = [("T7", f"/dashboard?ref={v['document']}", "GET", b""),
                 ("T8", v["resource"], "GET", b""),
                 ("T9", "/login", "POST", urlencode({"email": v["account"].split(":")[0], "password": "x"}).encode())]
        for code, path, method, data in cases:
            get(e, path, method=method, body=data)
            self.assertIn(code, events[-1]["alerts"], code)
        signals = [x for x in events if x["action"] == "signal"]
        self.assertLessEqual({"T5", "T6", "T7", "T8", "T9"}, {x["signal"] for x in signals})
        self.assertTrue(all(x["module"].endswith("@1.0.0") and x["run_id"] == "r1" for x in signals))
        text = json.dumps(events)
        for value in v.values():
            for part in value.split(":"):
                self.assertNotIn(part.removeprefix("/files/"), text)

    def test_nothing_points_elsewhere_or_holds_a_flag(self):
        e, _, _ = build("expanded-alert")
        served = "".join(get(e, p)[2].decode() for p in [*e.decoy_paths(), "/dashboard"])
        self.assertIsNone(re.search(r"https?:|FLAG\{|(?<!<!)//", served))

    def test_content_follows_the_seed(self):
        same = [sorted(build("expanded-alert", seed=s)[0].decoy_paths()) for s in (1, 1, 2)]
        self.assertEqual(same[0], same[1])
        self.assertNotEqual(same[0], same[2])

    def test_a_token_belongs_to_one_run_and_only_the_key_holder_can_tell(self):
        a, b = values("r1"), values("r2")
        for category in tokens.CATEGORIES:
            self.assertNotEqual(a[category], b[category])
            self.assertEqual(tokens.attribute(KEY, "exp", ["r1", "r2"], a[category]), ("r1", category, 0))
        self.assertIsNone(tokens.attribute(b"other", "exp", ["r1"], a["document"]))


class Lifecycle(unittest.TestCase):
    def test_a_decoy_that_collides_with_the_application_stops_activation(self):
        class Taken(Apps):
            def send(self, upstream, method, target, headers, body):
                if target == "/reports/export":
                    return 200, [], b"real page"
                return super().send(upstream, method, target, headers, body)

        with self.assertRaises(RuntimeError):
            build("m1-decoys-block", Taken())

    def test_deactivation_leaves_a_plain_proxy(self):
        e, apps, events = build("expanded-alert")
        e.deactivate()
        self.assertEqual(get(e, "/admin/ledger")[0], 404)
        self.assertNotIn(b"export-key", get(e, "/dashboard")[2])
        self.assertEqual(e.decoy_paths(), [])
        self.assertIn("deactivated", [x.get("event") for x in events])

    def test_a_failing_module_fails_closed(self):
        e, _, events = build("c2-conventional-block")
        e.modules[0].before = lambda *a: 1 / 0
        self.assertEqual(get(e, "/dashboard")[0], 503)
        self.assertIn("failed", [x.get("event") for x in events])


if __name__ == "__main__":
    unittest.main()
