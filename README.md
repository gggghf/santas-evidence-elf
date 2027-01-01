# Santa's Evidence Elf 🎅

A personal agent that remembers your promises, checks real delivery
evidence, catches fake "done"s, and tells you the next action.
Built for Fly.io Hack-mas 2026: runs on a **Fly Sprite** with a
**Sprites connector** (GitHub) — keys stay in the gateway, never in
the Sprite.

## Run
```bash
pip install -r requirements.txt
python app.py            # http://localhost:8080
```

## How it works
- `POST /tasks` {title, promise, evidence_url, claimed_done} — the Elf
  immediately fetches the evidence and judges:
  - 🎁 **Nice** — claimed done and evidence checks out
  - 🪨 **Naughty** — claimed done but evidence is missing/dead (fake done!)
  - ⏳ **Waiting** — no claim, no evidence yet, with the smallest next step
- `GET /board` — the three lists as JSON; `GET /` — the board as a page
- `POST /tasks/<id>/recheck` — re-verify evidence any time
- Evidence sources: any live URL (deploy, repo, receipt); connector-backed
  sources (GitHub/Box/Pinecone via the Sprites gateway) plug into
  `check_evidence()` with auth injected by the gateway.

## 90-second demo script
1. (0:00) "I told Santa I'd ship my side project." POST a task,
   claimed_done=true, evidence_url = the live URL → 🎁 Nice.
2. (0:25) "My friend claims he finished his too." POST claimed_done=true
   with a dead/fake link → 🪨 Naughty: "claimed done but evidence does
   not check out", next action spelled out.
3. (0:50) POST a real promise with no evidence → ⏳ Waiting with the
   smallest next step.
4. (1:10) Fix the naughty one: attach the real link, POST recheck →
   flips to 🎁 Nice. Open `/` — the three-column board.
5. (1:25) "The Elf lives on a Fly Sprite; GitHub evidence comes through
   a Sprites connector, so no keys ever touch the Sprite."
