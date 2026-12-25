#!/usr/bin/env python3
"""Local control panel (the "button") for the factory.

Open it in a browser, optionally pick an industry/class/difficulty, and click Build. The machine
then does the deterministic loop for you: pick the least-covered coverage cell -> generate the
prompt -> run your headless coding agent (FACTORY_AGENT_CMD) to build the lab -> verify with
check_lab.py -> register -> stand it up on a Cloudflare tunnel. The live URL appears in the page.

Run:
  scripts/factory_web.py                 # serves on http://127.0.0.1:8099
  scripts/factory_web.py --port 9000

SAFETY: this runs build/deploy shell commands, so it binds to 127.0.0.1 by default. To reach it
from elsewhere (e.g. a VPS), set FACTORY_WEB_TOKEN to a strong secret and bind with --host; every
request then needs that token (?token=... on first load, then an HttpOnly cookie). Still keep it
behind TLS/your own network controls; do not expose an unauthenticated instance to the internet.
Set FACTORY_AGENT_CMD to enable real builds; without it, only "Preview" (plan) and "dry run" work.
"""

from __future__ import annotations

import argparse
import hmac
import json
import os
import shlex
import signal
import subprocess
import sys
import threading
import time
import urllib.request
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import factory_setup as fs  # noqa: E402
import select_challenge as sc  # noqa: E402

TAXONOMY = ROOT / "coverage" / "taxonomy.json"
REGISTRY = ROOT / "coverage" / "registry.json"

_TUNNEL_RE = __import__("re").compile(r"https://[a-z0-9-]+\.trycloudflare\.com")


def _taxonomy() -> dict:
    return sc._load(TAXONOMY)


def _registry() -> dict:
    return sc._load(REGISTRY)


def check_token(expected, *, header=None, query=None, cookie_header=None) -> bool:
    """Gate requests when FACTORY_WEB_TOKEN is set. No token configured == open (localhost default).
    A configured token must arrive as the X-Factory-Token header, a ?token= query param, or the
    ftoken cookie, and is compared in constant time."""
    if not expected:
        return True
    given = header or query
    if not given and cookie_header:
        for part in cookie_header.split(";"):
            p = part.strip()
            if p.startswith("ftoken="):
                given = p[len("ftoken="):]
                break
    return bool(given) and hmac.compare_digest(given, expected)


def agent_status() -> dict:
    """Which coding agent is connected, for the panel's status banner. Reads the live environment
    first (set by the user or by load_agent_env) and falls back to the saved .factory/agent.env."""
    saved = fs.read_agent_env()
    cmd = os.environ.get("FACTORY_AGENT_CMD") or saved.get("FACTORY_AGENT_CMD")
    pid = os.environ.get("FACTORY_AGENT_PROVIDER") or saved.get("FACTORY_AGENT_PROVIDER")
    label = fs.PROVIDERS[pid]["label"] if pid in fs.PROVIDERS else (pid or None)
    return {"connected": bool(cmd), "provider": pid, "label": label,
            "setup_cmd": "scripts/factory_setup.py"}


def options_payload() -> dict:
    """The choices offered in the dropdowns, straight from the taxonomy."""
    tax = _taxonomy()
    return {
        "classes": [{"id": c["id"], "label": f'{c["id"]} {c["family"]}'} for c in tax["classes"]],
        "industries": [{"id": i["id"], "label": i["label"]} for i in tax["industries"]],
        "difficulties": [{"id": d["id"], "label": d["id"]} for d in tax["difficulties"]],
    }


def plan_payload(industry=None, vuln_class=None, difficulty=None) -> dict:
    """What the machine would build next, plus the generated prompt (no side effects)."""
    tax, reg = _taxonomy(), _registry()
    sel = sc.select(tax, reg, industry=industry or None, vuln_class=vuln_class or None,
                    difficulty=difficulty or None)
    return {"selection": sel, "prompt": sc.build_prompt(sel, tax)}


def coverage_payload() -> dict:
    """Coverage counts for the matrix view."""
    tax, reg = _taxonomy(), _registry()
    labs = reg.get("labs", [])
    per_class: dict[str, int] = {c["id"]: 0 for c in tax["classes"]}
    per_industry: dict[str, int] = {i["id"]: 0 for i in tax["industries"]}
    for lab in labs:
        for cls in sc._classes_of(lab):
            if cls in per_class:
                per_class[cls] += 1
        ind = lab.get("industry")
        if ind in per_industry:
            per_industry[ind] += 1
    cells = len(tax["classes"]) * len(tax["industries"]) * len(tax["difficulties"])
    return {
        "labs": labs,
        "per_class": per_class,
        "per_industry": per_industry,
        "total_labs": len(labs),
        "total_cells": cells,
    }


def build_cmd(options: dict) -> list[str]:
    """Assemble the build_challenge.py command for a build request. Raises ValueError when a real
    (non-dry-run) build is asked for without FACTORY_AGENT_CMD configured."""
    workdir = options.get("workdir") or str(ROOT / "runs")
    # -u so build_challenge's stage output streams to the panel live instead of block-buffering
    # behind the pipe (which can leave the Activity log stuck on "Starting…" during a build).
    cmd = [sys.executable, "-u", str(SCRIPTS / "build_challenge.py"), "--workdir", workdir]
    for flag, key in (("--industry", "industry"), ("--class", "vuln_class"), ("--difficulty", "difficulty")):
        val = options.get(key)
        if val:
            cmd += [flag, val]
    if options.get("dry_run"):
        return cmd  # plan mode: no agent, no side effects
    agent = os.environ.get("FACTORY_AGENT_CMD")
    if not agent:
        raise ValueError("FACTORY_AGENT_CMD is not set; use Preview/dry run, or set it to your agent CLI")
    cmd += ["--agent-cmd", agent]
    if options.get("register", True):
        cmd.append("--register")
    if options.get("deploy", True):
        cmd.append("--deploy")
        if options.get("protocol") and options["protocol"] != "auto":
            cmd += ["--protocol", options["protocol"]]
    return cmd


def parse_deploy_meta(lines) -> tuple:
    """Pull the lab name, lab dir and whether it is a compose lab out of run-lab.sh's banner, so a
    teardown can stop the right container(s). Returns (name, lab_dir, is_compose)."""
    name = lab_dir = None
    compose = False
    for raw in lines:
        s = raw.strip()
        if ":" not in s:
            continue
        key, val = (p.strip() for p in s.split(":", 1))
        if key == "name":
            name = val
        elif key == "lab dir":
            lab_dir = val
        elif key == "mode":
            compose = "compose" in val
    return name, lab_dir, compose


class Job:
    def __init__(self, cmd: list[str]):
        self.id = uuid.uuid4().hex[:12]
        self.cmd = cmd
        self.lines: list[str] = []
        self.status = "running"  # running | done | error | stopped
        self.url: str | None = None
        self.ready = False        # public URL has answered 200
        self.probe_done = False   # readiness probe finished (ready or timed out)
        self.proc: subprocess.Popen | None = None
        self.started = time.monotonic()
        self._last_out = self.started
        self._lock = threading.Lock()

    def start(self) -> None:
        threading.Thread(target=self._run, daemon=True).start()
        threading.Thread(target=self._heartbeat, daemon=True).start()

    def _heartbeat(self) -> None:
        """Append a heartbeat line when the build goes quiet, so the panel always shows it's alive
        (the agent stage can run for minutes with little output)."""
        while True:
            time.sleep(5)
            with self._lock:
                if self.status != "running":
                    return
                if time.monotonic() - self._last_out >= 15:
                    elapsed = int(time.monotonic() - self.started)
                    self.lines.append(f"... still working ({elapsed}s elapsed)")
                    self._last_out = time.monotonic()

    def _run(self) -> None:
        try:
            # Own session so a teardown can signal the whole tree (build -> run-lab.sh -> cloudflared).
            proc = subprocess.Popen(self.cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                    text=True, bufsize=1, cwd=str(ROOT), start_new_session=True)
        except Exception as exc:  # pragma: no cover - defensive
            with self._lock:
                self.lines.append(f"failed to start: {exc}")
                self.status = "error"
            return
        with self._lock:
            self.proc = proc
        assert proc.stdout is not None
        for line in proc.stdout:
            line = line.rstrip("\n")
            with self._lock:
                self.lines.append(line)
                self._last_out = time.monotonic()
                m = _TUNNEL_RE.search(line)
                first_url = bool(m and not self.url)
                if first_url:
                    self.url = m.group(0)
            if first_url:
                # The tunnel edge needs a few seconds before it answers; probe until it does so
                # the panel only offers the link once it is actually reachable.
                self.lines.append("checking the public URL is reachable...")
                threading.Thread(target=self._probe, daemon=True).start()
        code = proc.wait()
        with self._lock:
            if self.status == "stopped":
                return  # a teardown ended this; don't relabel it
            # A deploy holds the tunnel in the foreground, so a live URL is success even though
            # the process keeps running; otherwise use the exit code.
            self.status = "done" if (self.url or code == 0) else "error"

    def _probe(self) -> None:
        target = (self.url or "").rstrip("/") + "/healthz"
        for _ in range(120):
            try:
                with urllib.request.urlopen(target, timeout=5) as r:
                    if r.status == 200:
                        with self._lock:
                            self.ready = True
                            self.lines.append("public URL is ready (200 OK)")
                        break
            except Exception:
                pass
            time.sleep(1)
        with self._lock:
            if not self.ready:
                self.lines.append("could not confirm the public URL within the time limit")
            self.probe_done = True

    def snapshot(self, since: int) -> dict:
        with self._lock:
            return {"status": self.status, "url": self.url, "ready": self.ready,
                    "probe_done": self.probe_done, "elapsed": int(time.monotonic() - self.started),
                    "lines": self.lines[since:], "total": len(self.lines)}

    def stop(self) -> None:
        """Close the tunnel and tear down the lab's container(s). Signals the process group (which
        trips run-lab.sh's trap to kill cloudflared), then `docker compose down` or `docker rm -f`."""
        with self._lock:
            if self.status == "stopped":
                return
            self.status = "stopped"
            proc = self.proc
            name, lab_dir, compose = parse_deploy_meta(self.lines)
        if proc and proc.poll() is None:
            try:
                os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
            except Exception:
                proc.terminate()
            try:
                proc.wait(timeout=10)
            except Exception:
                try:
                    os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
                except Exception:
                    pass
        docker = shlex.split(os.environ.get("FACTORY_DOCKER", "docker"))
        try:
            if compose and lab_dir:
                cwd = lab_dir if os.path.isabs(lab_dir) else str(ROOT / lab_dir)
                subprocess.run([*docker, "compose", "down"], cwd=cwd, timeout=120,
                               stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
            elif name:
                subprocess.run([*docker, "rm", "-f", name], timeout=120,
                               stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
        except Exception as exc:  # pragma: no cover - teardown is best-effort
            with self._lock:
                self.lines.append(f"teardown warning: {exc}")
        with self._lock:
            self.lines.append("lab stopped and torn down")


JOBS: dict[str, Job] = {}

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Vulnerable Website Factory</title>
<style>
:root{color-scheme:dark;--bg:#0b0f17;--card:#131a26;--line:#233145;--ink:#e6edf6;--muted:#8da2bd;--accent:#4f8cff;--good:#2fbf71;--warn:#f5a623}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,-apple-system,Segoe UI,Roboto,sans-serif}
.wrap{max-width:860px;margin:0 auto;padding:32px 20px 64px}
h1{font-size:22px;margin:0 0 4px}.sub{color:var(--muted);margin:0 0 24px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:20px;margin:0 0 18px}
label{display:block;font-size:12px;text-transform:uppercase;letter-spacing:.04em;color:var(--muted);margin:0 0 6px}
select,button{font:inherit}
select{width:100%;padding:9px 10px;background:#0e1521;color:var(--ink);border:1px solid var(--line);border-radius:8px}
.row{display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px}
.controls{display:flex;gap:10px;align-items:center;flex-wrap:wrap;margin-top:16px}
button{padding:11px 18px;border-radius:9px;border:1px solid transparent;cursor:pointer;font-weight:600}
.primary{background:var(--accent);color:#fff}.ghost{background:transparent;border-color:var(--line);color:var(--ink)}
button:disabled{opacity:.5;cursor:not-allowed}
.check{display:flex;align-items:center;gap:6px;color:var(--muted);font-size:13px}
.pick{font-size:14px;color:var(--ink)}.pick b{color:var(--accent)}
pre{background:#0a0e16;border:1px solid var(--line);border-radius:8px;padding:12px;max-height:320px;overflow:auto;font-size:12.5px;white-space:pre-wrap;word-break:break-word}
.url{display:none;margin-top:14px;padding:12px 14px;background:#10241a;border:1px solid #1f4d36;border-radius:9px}
.url a{color:var(--good);font-weight:700;word-break:break-all}
.url a.wait{color:var(--warn);pointer-events:none}
.muted{color:var(--muted)}.mono{font-family:ui-monospace,SFMono-Regular,Menlo,monospace}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(92px,1fr));gap:6px;margin-top:10px}
.cell{background:#0e1521;border:1px solid var(--line);border-radius:7px;padding:8px;text-align:center;font-size:12px}
.cell .n{font-size:17px;font-weight:700}.cell.zero .n{color:var(--warn)}.cell.some .n{color:var(--good)}
.banner{display:flex;align-items:center;gap:10px;padding:11px 14px;border-radius:9px;margin:0 0 18px;font-size:13.5px;border:1px solid var(--line)}
.banner.on{background:#10241a;border-color:#1f4d36;color:var(--good)}
.banner.off{background:#241a10;border-color:#4d3a1f;color:var(--warn)}
.banner .dot{width:9px;height:9px;border-radius:50%;background:currentColor;flex:0 0 auto}
.banner code{background:#0a0e16;border:1px solid var(--line);border-radius:5px;padding:1px 6px;color:var(--ink)}
</style></head><body><div class="wrap">
<h1>Vulnerable Website Factory</h1>
<p class="sub">Click build. The coverage matrix decides what to make &mdash; no prompt to write.</p>
<div class="banner off" id="status"><span class="dot"></span><span id="statustext">Checking your AI&hellip;</span></div>

<div class="card">
  <div class="row">
    <div><label>Industry</label><select id="industry"><option value="">Auto (least covered)</option></select></div>
    <div><label>Vuln class</label><select id="class"><option value="">Auto</option></select></div>
    <div><label>Difficulty</label><select id="difficulty"><option value="">Auto</option></select></div>
  </div>
  <div class="controls">
    <button class="primary" id="build">Build &amp; deploy</button>
    <button class="ghost" id="preview">Preview pick</button>
    <label class="check"><input type="checkbox" id="dry"> dry run (plan only, no agent)</label>
  </div>
  <p class="pick" id="pick"></p>
  <div class="url" id="urlbox"><span id="urlstate">Live:</span> <a id="urllink" href="#" target="_blank" rel="noopener"></a>
    <button class="ghost" id="stop" style="margin-left:10px;padding:6px 12px">Stop lab</button></div>
</div>

<div class="card">
  <label>Activity</label>
  <pre id="log" class="mono">Ready.</pre>
</div>

<div class="card">
  <label>Coverage</label>
  <p class="muted" id="covsum"></p>
  <div class="grid" id="cov"></div>
</div>
</div>
<script>
const $=s=>document.querySelector(s);
const opt=(el,items)=>items.forEach(i=>{const o=document.createElement('option');o.value=i.id;o.textContent=i.label;el.appendChild(o)});
function sel(){return{industry:$('#industry').value,class:$('#class').value,difficulty:$('#difficulty').value}}
async function loadOpts(){const r=await fetch('api/options');const d=await r.json();opt($('#industry'),d.industries);opt($('#class'),d.classes);opt($('#difficulty'),d.difficulties)}
async function loadCov(){const r=await fetch('api/coverage');const d=await r.json();$('#covsum').textContent=`${d.total_labs} labs built across ${d.total_cells} matrix cells`;const g=$('#cov');g.innerHTML='';for(const c of Object.keys(d.per_class)){const n=d.per_class[c];const el=document.createElement('div');el.className='cell '+(n?'some':'zero');el.innerHTML=`<div class="n">${n}</div>${c}`;g.appendChild(el)}}
async function loadStatus(){let d;try{d=await(await fetch('api/status')).json()}catch(e){return}const b=$('#status'),t=$('#statustext');if(d.connected){b.className='banner on';t.innerHTML='AI connected: <b>'+(d.label||d.provider||'custom command')+'</b> &mdash; ready to build &amp; deploy.'}else{b.className='banner off';t.innerHTML='No AI connected. Run <code>'+d.setup_cmd+'</code> to pick your AI and sign in. Preview and dry run still work without it.'}}
async function preview(){const q=new URLSearchParams(sel());const r=await fetch('api/plan?'+q);const d=await r.json();if(d.error){$('#pick').textContent=d.error;return}const s=d.selection;$('#pick').innerHTML=`Next: <b>${s.class}</b> &middot; ${s.industry} &middot; ${s.difficulty}`}
let timer=null,currentJob=null;
function resetBtn(){$('#build').disabled=false;$('#build').innerHTML='Build &amp; deploy'}
async function stopLab(){if(!currentJob)return;$('#stop').disabled=true;$('#stop').textContent='Stopping\u2026';try{await fetch('api/build/stop?job_id='+currentJob,{method:'POST'})}catch(e){}$('#urlbox').style.display='none';$('#log').textContent+='\\nlab stopped and torn down';$('#stop').disabled=false;$('#stop').textContent='Stop lab';currentJob=null;resetBtn()}
async function poll(id,since){
  let d;try{d=await(await fetch('api/build/log?job_id='+id+'&since='+since)).json()}catch(e){timer=setTimeout(()=>poll(id,since),1500);return}
  if(d.lines&&d.lines.length){$('#log').textContent+=('\\n'+d.lines.join('\\n'));$('#log').scrollTop=$('#log').scrollHeight;since=d.total}
  if(d.url){const link=$('#urllink');$('#urlbox').style.display='block';link.textContent=d.url;link.href=d.url;
    if(d.ready){$('#urlstate').textContent='Live:';link.classList.remove('wait')}
    else if(d.probe_done){$('#urlstate').textContent='Live (could not verify):';link.classList.remove('wait')}
    else{$('#urlstate').textContent='Warming up\u2026';link.classList.add('wait');$('#build').textContent='Warming up\u2026'}}
  if(d.status==='running'&&!d.url){const s=d.elapsed||0;$('#build').textContent='Building\u2026 ('+Math.floor(s/60)+':'+String(s%60).padStart(2,'0')+')'}
  if(d.ready||d.probe_done||d.status!=='running'){resetBtn();return}
  timer=setTimeout(()=>poll(id,since),1000);
}
async function build(){$('#build').disabled=true;$('#build').textContent='Building\u2026';$('#log').textContent='Starting\u2026';$('#urlbox').style.display='none';const body={...sel(),dry_run:$('#dry').checked};const r=await fetch('api/build',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});const d=await r.json();if(d.error){$('#log').textContent=d.error;resetBtn();return}currentJob=d.job_id;poll(d.job_id,0)}
$('#preview').onclick=preview;$('#build').onclick=build;$('#stop').onclick=stopLab;
loadOpts().then(preview);loadCov();loadStatus();
</script></body></html>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):  # quieter
        pass

    def _json(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _authorized(self, q) -> bool:
        return check_token(os.environ.get("FACTORY_WEB_TOKEN"),
                           header=self.headers.get("X-Factory-Token"),
                           query=q.get("token"),
                           cookie_header=self.headers.get("Cookie"))

    def do_GET(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        if not self._authorized(q):
            return self._json({"error": "unauthorized: append ?token=YOUR_TOKEN (FACTORY_WEB_TOKEN)"}, 401)
        try:
            if u.path in ("/", "/index.html"):
                body = PAGE.encode()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                if os.environ.get("FACTORY_WEB_TOKEN") and q.get("token"):
                    self.send_header("Set-Cookie", f"ftoken={q['token']}; Path=/; HttpOnly; SameSite=Strict")
                self.end_headers()
                self.wfile.write(body)
            elif u.path == "/api/status":
                self._json(agent_status())
            elif u.path == "/api/options":
                self._json(options_payload())
            elif u.path == "/api/coverage":
                self._json(coverage_payload())
            elif u.path == "/api/plan":
                self._json(plan_payload(q.get("industry"), q.get("class"), q.get("difficulty")))
            elif u.path == "/api/build/log":
                job = JOBS.get(q.get("job_id", ""))
                if not job:
                    self._json({"error": "unknown job"}, 404)
                else:
                    self._json(job.snapshot(int(q.get("since", "0"))))
            else:
                self._json({"error": "not found"}, 404)
        except ValueError as exc:
            self._json({"error": str(exc)}, 400)

    def do_POST(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        if not self._authorized(q):
            return self._json({"error": "unauthorized"}, 401)
        if u.path == "/api/build/stop":
            job = JOBS.get(q.get("job_id", ""))
            if not job:
                return self._json({"error": "unknown job"}, 404)
            job.stop()
            return self._json({"stopped": True})
        if u.path != "/api/build":
            return self._json({"error": "not found"}, 404)
        length = int(self.headers.get("Content-Length", "0"))
        try:
            opts = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            return self._json({"error": "bad json"}, 400)
        opts["vuln_class"] = opts.pop("class", None)
        try:
            cmd = build_cmd(opts)
        except ValueError as exc:
            return self._json({"error": str(exc)}, 400)
        job = Job(cmd)
        JOBS[job.id] = job
        job.start()
        self._json({"job_id": job.id})


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8099)
    args = ap.parse_args(argv)
    fs.load_agent_env()  # pick up a FACTORY_AGENT_CMD saved by scripts/factory_setup.py
    srv = ThreadingHTTPServer((args.host, args.port), Handler)
    agent = "set" if os.environ.get("FACTORY_AGENT_CMD") else "NOT set (Preview/dry run only)"
    token = "REQUIRED (FACTORY_WEB_TOKEN set)" if os.environ.get("FACTORY_WEB_TOKEN") else "open (localhost)"
    if args.host != "127.0.0.1" and not os.environ.get("FACTORY_WEB_TOKEN"):
        print("WARNING: binding a non-loopback host with no FACTORY_WEB_TOKEN — anyone who can reach "
              f"{args.host}:{args.port} can run builds. Set FACTORY_WEB_TOKEN.", file=sys.stderr)
    print(f"Factory console on http://{args.host}:{args.port}  (agent: {agent}; auth: {token})")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        srv.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
