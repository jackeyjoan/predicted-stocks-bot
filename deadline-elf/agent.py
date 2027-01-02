#!/usr/bin/env python3
"""Deadline Elf — personal bounty/deadline chief-of-staff for Fly.io Hack-mas.

Lives on a Sprite, keeps tasks on its persistent disk, and pulls a GitHub
pulse through a Sprites connector (gateway attaches the credential outside
the Sprite; no token ever enters here). Stdlib only.
"""
import json, os, subprocess, urllib.request, urllib.error
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).parent
DATA = ROOT / "data.json"
DEFAULT = {"tasks": [
    {"title": "Check bounty submissions for results", "due": "2027-01-04", "kind": "bounty", "reward": "varies", "done": False},
    {"title": "Review prize announcements", "due": "2027-01-08", "kind": "prize", "reward": "-", "done": False},
    {"title": "Patrol for new free bounties", "due": "2027-01-02", "kind": "patrol", "reward": "-", "done": False},
], "income": 0}

def load():
    try: return json.loads(DATA.read_text())
    except Exception: return json.loads(json.dumps(DEFAULT))
def save(d): DATA.write_text(json.dumps(d, indent=1))

def connector():
    """Discover GitHub connector via sprite-env; graceful local fallback."""
    try:
        out = subprocess.run(["sprite-env", "connectors", "find", "github", "--json"],
                             capture_output=True, text=True, timeout=8)
        info = json.loads(out.stdout or "{}")
        match = info.get("match", "unavailable")
        conn = info.get("connector") or {}
        return {"match": match, "gateway": conn.get("gateway_base_url"),
                "next_step": info.get("next_step", "")}
    except Exception as e:
        return {"match": "unavailable", "gateway": None,
                "next_step": "Run on a Sprite and connect GitHub in the Fly dashboard (org > Connectors)."}

def github_pulse():
    c = connector()
    if c["match"] != "connected" or not c["gateway"]:
        return {"mode": "local-fallback", "connector": c, "repos": []}
    try:
        req = urllib.request.Request(c["gateway"].rstrip("/") + "/user/repos?sort=updated&per_page=5",
                                     headers={"Accept": "application/vnd.github+json", "User-Agent": "deadline-elf"})
        with urllib.request.urlopen(req, timeout=10) as r:
            repos = json.loads(r.read())
        return {"mode": "live-connector", "connector": {"match": "connected"},
                "repos": [{"name": x.get("full_name"), "updated": x.get("updated_at"),
                           "open_issues": x.get("open_issues_count")} for x in repos]}
    except Exception as e:
        return {"mode": "connector-error", "error": str(e)[:200], "repos": []}

def briefing(d):
    today = datetime.now(timezone.utc).date().isoformat()
    open_t = [t for t in d["tasks"] if not t.get("done")]
    overdue = [t for t in open_t if t["due"] < today]
    soon = sorted(open_t, key=lambda t: t["due"])[:3]
    nxt = soon[0]["title"] if soon else "Nothing due — patrol for new free work."
    return {"date": today, "income": d.get("income", 0), "open": len(open_t),
            "overdue": len(overdue), "next_move": nxt, "soon": soon}

PAGE = """<!doctype html><html><head><meta charset=utf-8><title>Deadline Elf</title>
<style>body{font-family:system-ui;background:#14532d;color:#fff;margin:0;padding:24px}
.card{background:#7f1d1d;border:6px dashed #fbbf24;border-radius:18px;padding:20px;max-width:760px;margin:auto}
h1{margin:0}.blink{animation:b 1s infinite alternate}@keyframes b{from{opacity:.4}to{opacity:1}}
li{margin:8px 0}input,button{padding:8px;border-radius:8px;border:0}button{background:#fbbf24;font-weight:700}
pre{background:#052e16;padding:12px;border-radius:10px;overflow:auto}</style></head><body>
<div class=card><h1>🎄 Deadline Elf <span class=blink>🧦</span></h1>
<p>Your bounty &amp; deadline chief-of-staff, living on a Fly.io Sprite.
GitHub pulse arrives via a Sprites connector — the token never enters the Sprite.</p>
<div id=brief>loading…</div><h3>Tasks</h3><ul id=tasks></ul>
<input id=t placeholder="New task"> <input id=due type=date> <button onclick=add()>Add</button>
<h3>GitHub pulse (connector)</h3><pre id=pulse>loading…</pre></div>
<script>
async function load(){let b=await(await fetch('/api/briefing')).json();
brief.innerHTML=`<b>${b.date}</b> · Income so far: <b>$${b.income}</b> · Open: ${b.open} · Overdue: ${b.overdue}<br>▶ Next move: <b>${b.next_move}</b>`;
let d=await(await fetch('/api/tasks')).json();
tasks.innerHTML=d.tasks.map((t,i)=>`<li>${t.done?'✅':'⬜'} ${t.title} — due ${t.due} (${t.kind}) <button onclick="done(${i})">done</button></li>`).join('');
pulse.textContent=JSON.stringify(await(await fetch('/api/github')).json(),null,1);}
async function add(){await fetch('/api/tasks',{method:'POST',body:JSON.stringify({title:t.value,due:due.value||'2027-01-10',kind:'task'})});load();}
async function done(i){await fetch('/api/done',{method:'POST',body:JSON.stringify({i})});load();}
load();</script></body></html>"""

class H(BaseHTTPRequestHandler):
    def send_json(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        if self.path == "/": 
            body = PAGE.encode(); self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
        elif self.path == "/api/briefing": self.send_json(briefing(load()))
        elif self.path == "/api/tasks": self.send_json(load())
        elif self.path == "/api/github": self.send_json(github_pulse())
        elif self.path == "/health": self.send_json({"ok": True, "agent": "deadline-elf"})
        else: self.send_json({"error": "not found"}, 404)
    def do_POST(self):
        n = int(self.headers.get("Content-Length", 0)); raw = self.rfile.read(n) if n else b"{}"
        try: body = json.loads(raw or b"{}")
        except Exception: body = {}
        d = load()
        if self.path == "/api/tasks" and body.get("title"):
            d["tasks"].append({"title": str(body["title"])[:120], "due": str(body.get("due", "2027-01-10"))[:10],
                               "kind": str(body.get("kind", "task"))[:20], "reward": "-", "done": False})
            save(d); self.send_json({"ok": True})
        elif self.path == "/api/done":
            i = body.get("i")
            if isinstance(i, int) and 0 <= i < len(d["tasks"]): d["tasks"][i]["done"] = True; save(d)
            self.send_json({"ok": True})
        else: self.send_json({"error": "not found"}, 404)
    def log_message(self, *a): pass

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    print(f"Deadline Elf on :{port} connector={connector()['match']}")
    HTTPServer(("0.0.0.0", port), H).serve_forever()
