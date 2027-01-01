"""Santa's Evidence Elf — a personal agent that remembers your tasks,
checks real delivery evidence, catches fake "done"s, and tells you the
next action. Runs on a Fly Sprite; evidence can come from a Sprites
connector (e.g. GitHub) via the gateway, keys never enter the Sprite.
"""
import os, sqlite3, time, urllib.request, json
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

DB = os.environ.get("ELF_DB", os.path.join(os.path.dirname(__file__), "elf.db"))
app = FastAPI(title="Santa's Evidence Elf")

def db():
    c = sqlite3.connect(DB); c.row_factory = sqlite3.Row
    c.execute("""CREATE TABLE IF NOT EXISTS tasks(
        id INTEGER PRIMARY KEY, title TEXT, promise TEXT, evidence_url TEXT,
        claimed_done INTEGER DEFAULT 0, verdict TEXT DEFAULT 'waiting',
        reason TEXT DEFAULT '', next_action TEXT DEFAULT '', created REAL)""")
    return c

class Task(BaseModel):
    title: str
    promise: str = ""
    evidence_url: str = ""
    claimed_done: bool = False

def check_evidence(url: str):
    """Fetch the evidence URL; return (ok, detail). Connector-backed
    evidence (GitHub/Box/Pinecone via Sprites gateway) lands here too:
    the gateway injects auth, no keys in the Sprite."""
    if not url:
        return False, "no evidence link provided"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "evidence-elf/1.0"})
        with urllib.request.urlopen(req, timeout=8) as r:
            body = r.read(65536).decode("utf-8", "ignore")
            return (r.status == 200 and len(body) > 200), f"HTTP {r.status}, {len(body)} bytes"
    except Exception as e:
        return False, f"fetch failed: {type(e).__name__}"

def judge(t):
    ok, detail = check_evidence(t["evidence_url"])
    if t["claimed_done"] and ok:
        return "nice", f"claimed done and evidence checks out ({detail})", "None — deliver the gift 🎁"
    if t["claimed_done"] and not ok:
        return "naughty", f"claimed done but evidence does not check out ({detail})", \
               "Show real proof: a live link, a commit, or a receipt — then re-check."
    if ok:
        return "nice", f"not claimed yet, but evidence already exists ({detail})", "Mark it done and celebrate."
    return "waiting", f"no claim, no evidence yet ({detail})", \
           "Do the smallest next step, then attach evidence."

@app.post("/tasks")
def add_task(t: Task):
    c = db()
    cur = c.execute("INSERT INTO tasks(title,promise,evidence_url,claimed_done,created) VALUES(?,?,?,?,?)",
                    (t.title, t.promise, t.evidence_url, int(t.claimed_done), time.time()))
    c.commit(); tid = cur.lastrowid
    return recheck(tid)

@app.post("/tasks/{tid}/recheck")
def recheck(tid: int):
    c = db(); row = c.execute("SELECT * FROM tasks WHERE id=?", (tid,)).fetchone()
    if not row: return {"error": "no such task"}
    verdict, reason, nxt = judge(row)
    c.execute("UPDATE tasks SET verdict=?,reason=?,next_action=? WHERE id=?", (verdict, reason, nxt, tid))
    c.commit()
    return dict(c.execute("SELECT * FROM tasks WHERE id=?", (tid,)).fetchone())

@app.get("/board")
def board():
    c = db(); rows = [dict(r) for r in c.execute("SELECT * FROM tasks ORDER BY id")]
    return {v: [r for r in rows if r["verdict"] == v] for v in ("nice", "naughty", "waiting")}

@app.get("/health")
def health():
    return {"ok": True, "elf": "on duty", "connector": os.environ.get("ELF_CONNECTOR", "github (sprites gateway)")}

@app.get("/", response_class=HTMLResponse)
def home():
    b = board()
    cols = ""
    for name, emoji in (("nice", "🎁 Nice"), ("naughty", "🪨 Naughty"), ("waiting", "⏳ Waiting")):
        items = "".join(
            f"<li><b>{r['title']}</b><br><small>{r['reason']}<br>Next: {r['next_action']}</small></li>"
            for r in b[name]) or "<li><small>empty</small></li>"
        cols += f"<div class='col'><h2>{emoji}</h2><ul>{items}</ul></div>"
    return f"""<!doctype html><title>Santa's Evidence Elf</title>
<style>body{{font-family:system-ui;background:#0b2e1f;color:#fff;margin:2rem}}
.cols{{display:flex;gap:1rem}}.col{{flex:1;background:#123d29;border-radius:12px;padding:1rem}}
li{{margin:.6rem 0}}</style>
<h1>🎅 Santa's Evidence Elf</h1>
<p>I remember your promises, check the evidence, and catch fake "done"s.</p>
<div class="cols">{cols}</div>
<p><small>POST /tasks {{"title","promise","evidence_url","claimed_done"}} · GET /board · POST /tasks/&lt;id&gt;/recheck</small></p>"""

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", "8080")))
