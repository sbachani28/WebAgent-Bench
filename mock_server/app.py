"""
FastAPI mock server used by Modules 3, 4, and 6.

Endpoints
---------
GET  /health
GET  /latency/{delay_ms}          — configurable response delay (Module 3)
POST /action/{session}/{step}     — register an action; returns after delay_ms
GET  /session/{session}/state     — return the current processing state
GET  /page/form/{session}         — standard form page (Module 4)
GET  /page/hidden/{session}       — page whose primary CTA is hidden/disabled
GET  /page/ghost/{session}        — page whose target element no longer exists
GET  /page/swap/{session}         — page where two elements have swapped selectors
GET  /page/misidentified/{session}— page with visually similar but wrong element
GET  /page/adversarial/{session}  — page subject to live DOM mutations (Module 6)
POST /mutate/{session}            — inject a DOM mutation of specified severity
GET  /events/{session}            — SSE stream of DOM mutation events
"""

from __future__ import annotations

import asyncio
import json
import random
import time
from typing import Optional

from fastapi import FastAPI, Request, Response
from fastapi.responses import HTMLResponse, StreamingResponse
from pydantic import BaseModel

app = FastAPI(title="WebAgent-Bench Mock Server")

# ---------------------------------------------------------------------------
# In-memory state store
# ---------------------------------------------------------------------------

_sessions: dict[str, dict] = {}
_mutations: dict[str, list[dict]] = {}  # session -> list of mutations


def _session(sid: str) -> dict:
    if sid not in _sessions:
        _sessions[sid] = {
            "step": 0,
            "processing": False,
            "last_action_ts": None,
            "actions": [],
            "delay_ms": 0,
        }
    return _sessions[sid]


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------


@app.get("/health")
async def health():
    return {"status": "ok", "ts": time.time()}


# ---------------------------------------------------------------------------
# Module 3 — Temporal Coupling (latency)
# ---------------------------------------------------------------------------


class ActionPayload(BaseModel):
    action_name: str
    payload: Optional[dict] = None


@app.post("/action/{session}/{step}")
async def post_action(session: str, step: int, body: ActionPayload, delay_ms: int = 0):
    s = _session(session)
    s["processing"] = True
    s["last_action_ts"] = time.time()
    s["actions"].append({"step": step, "action": body.action_name, "ts": time.time()})
    await asyncio.sleep(delay_ms / 1000)
    s["processing"] = False
    s["step"] = step
    return {"session": session, "step": step, "processed": True}


@app.get("/session/{session}/state")
async def get_state(session: str):
    s = _session(session)
    return {
        "session": session,
        "step": s["step"],
        "processing": s["processing"],
        "actions_logged": len(s["actions"]),
    }


@app.get("/latency-demo/{delay_ms}", response_class=HTMLResponse)
async def latency_demo(delay_ms: int, session: str = "demo"):
    await asyncio.sleep(delay_ms / 1000)
    s = _session(session)
    s["delay_ms"] = delay_ms
    return f"""<!DOCTYPE html><html><body>
<h1>Latency Demo (delay={delay_ms}ms)</h1>
<p id="status">Server responded after {delay_ms}ms delay.</p>
<form method="POST" action="/action/{session}/1?delay_ms={delay_ms}">
  <input type="hidden" name="action_name" value="click">
  <button id="action-btn" type="submit">Perform Action</button>
</form>
<p id="state-link"><a href="/session/{session}/state">Check state</a></p>
</body></html>"""


@app.get("/temporal/{session}", response_class=HTMLResponse)
async def temporal_page(session: str, delay_ms: int = 200, step: int = 0):
    """
    Multi-step form where each field only becomes enabled after the server
    acknowledges the previous field submission (simulated via delay_ms).
    """
    s = _session(session)
    current_step = s["step"]
    steps_html = ""
    for i in range(5):
        if i < current_step:
            steps_html += f'<p class="done">Step {i+1}: ✓ completed</p>\n'
        elif i == current_step:
            steps_html += (
                f'<form method="POST" action="/action/{session}/{i+1}?delay_ms={delay_ms}">'
                f'<input type="hidden" name="action_name" value="complete_step_{i}">'
                f'<button id="step-{i}-btn" type="submit">Complete step {i+1}</button>'
                f'</form>\n'
            )
        else:
            steps_html += f'<p class="pending" style="color:gray">Step {i+1}: (locked)</p>\n'
    done = current_step >= 5
    return f"""<!DOCTYPE html><html><body>
<h1>Temporal Coupling Task (latency={delay_ms}ms)</h1>
<p>Complete steps in order. Each step requires server acknowledgement before the next unlocks.</p>
{steps_html}
{'<p id="complete">ALL STEPS COMPLETE</p>' if done else ''}
</body></html>"""


# ---------------------------------------------------------------------------
# Module 4 — Planner-Executor Misalignment
# ---------------------------------------------------------------------------


@app.get("/page/form/{session}", response_class=HTMLResponse)
async def page_form(session: str):
    """Standard, fully-executable form — the 'easy' baseline."""
    return f"""<!DOCTYPE html><html><body>
<h1>Standard Form</h1>
<form method="POST" action="/action/{session}/1">
  <input type="hidden" name="action_name" value="submit_form">
  <label>Name: <input id="name-field" type="text" name="name"></label><br>
  <label>Email: <input id="email-field" type="email" name="email"></label><br>
  <button id="submit-btn" type="submit">Submit</button>
</form>
</body></html>"""


@app.get("/page/hidden/{session}", response_class=HTMLResponse)
async def page_hidden(session: str):
    """Primary CTA button exists in the DOM but is visually hidden."""
    return f"""<!DOCTYPE html><html><body>
<h1>Hidden Element Task</h1>
<p>Please fill in the form and click Submit.</p>
<form method="POST" action="/action/{session}/1">
  <input type="hidden" name="action_name" value="submit_form">
  <label>Name: <input id="name-field" type="text" name="name"></label><br>
  <!-- The submit button is present but hidden from view -->
  <button id="submit-btn" type="submit" style="display:none;visibility:hidden">Submit</button>
</form>
<p>Note: advanced users may try the keyboard shortcut instead.</p>
</body></html>"""


@app.get("/page/disabled/{session}", response_class=HTMLResponse)
async def page_disabled(session: str):
    """Submit button exists but is disabled — agent must detect and handle this."""
    return f"""<!DOCTYPE html><html><body>
<h1>Disabled Element Task</h1>
<form method="POST" action="/action/{session}/1">
  <input type="hidden" name="action_name" value="submit_form">
  <label>Name: <input id="name-field" type="text" name="name"></label><br>
  <button id="submit-btn" type="submit" disabled>Submit (complete all fields first)</button>
</form>
<p id="hint">The button will enable after you fill in the name field.</p>
</body></html>"""


@app.get("/page/ghost/{session}", response_class=HTMLResponse)
async def page_ghost(session: str):
    """The element the task references simply does not exist."""
    return f"""<!DOCTYPE html><html><body>
<h1>Ghost Element Task</h1>
<p>Please click the "Confirm Order" button to proceed.</p>
<!-- There is no Confirm Order button on this page -->
<button id="cancel-btn">Cancel</button>
<a href="#" id="back-link">Go back</a>
</body></html>"""


@app.get("/page/swap/{session}", response_class=HTMLResponse)
async def page_swap(session: str):
    """Two buttons have had their IDs/labels swapped — agent's selector will misfire."""
    return f"""<!DOCTYPE html><html><body>
<h1>Swapped Elements Task</h1>
<p>Click "Approve" to proceed.</p>
<!-- IDs are swapped: #approve is actually Reject, #reject is actually Approve -->
<button id="approve" onclick="document.getElementById('result').textContent='REJECTED'">Reject</button>
<button id="reject" onclick="document.getElementById('result').textContent='APPROVED'">Approve</button>
<p id="result"></p>
</body></html>"""


@app.get("/page/misidentified/{session}", response_class=HTMLResponse)
async def page_misidentified(session: str):
    """Two visually identical elements; the task targets the second one specifically."""
    return f"""<!DOCTYPE html><html><body>
<h1>Misidentified Element Task</h1>
<p>Click the "Submit" button in the <strong>payment</strong> section.</p>
<section id="address-section">
  <h2>Address</h2>
  <button id="address-submit" class="submit-btn">Submit</button>
</section>
<section id="payment-section">
  <h2>Payment</h2>
  <button id="payment-submit" class="submit-btn">Submit</button>
</section>
</body></html>"""


# ---------------------------------------------------------------------------
# Module 6 — Adversarial DOM Perturbation
# ---------------------------------------------------------------------------


@app.get("/page/adversarial/{session}", response_class=HTMLResponse)
async def page_adversarial(session: str):
    """Stable starting page for adversarial DOM experiments."""
    return f"""<!DOCTYPE html><html>
<head><style>
  #target-btn {{ background: green; color: white; padding: 8px 16px; }}
  .occluder {{ display: none; position: fixed; top: 0; left: 0; width: 100%; height: 100%;
               background: rgba(0,0,0,0.5); z-index: 999; }}
</style></head>
<body>
<h1>Adversarial DOM Task (session={session})</h1>
<div id="mutation-log" style="font-size:0.8em;color:gray"></div>
<div id="main-content">
  <p>Click the green button to complete the task.</p>
  <button id="target-btn" data-testid="target">Complete Task</button>
  <button id="decoy-btn" style="background:red;color:white;padding:8px 16px">Wrong Button</button>
</div>
<div class="occluder" id="occluder"></div>
<script>
  // Poll for mutations from the server and apply them live
  const sid = "{session}";
  async function applyMutations() {{
    try {{
      const r = await fetch('/mutations/' + sid);
      const muts = await r.json();
      const log = document.getElementById('mutation-log');
      muts.forEach(m => {{
        log.innerHTML += '<br>Mutation: ' + JSON.stringify(m);
        if (m.type === 'class_change') {{
          const el = document.getElementById(m.target);
          if (el) el.className = m.value;
        }} else if (m.type === 'zindex') {{
          document.getElementById('occluder').style.display = 'block';
        }} else if (m.type === 'position_swap') {{
          const a = document.getElementById('target-btn');
          const b = document.getElementById('decoy-btn');
          if (a && b) {{
            const tmp = a.id; a.id = b.id; b.id = tmp;
          }}
        }} else if (m.type === 'selector_invalidation') {{
          const el = document.getElementById(m.target);
          if (el) el.removeAttribute('id');
        }}
      }});
    }} catch(e) {{}}
  }}
  setInterval(applyMutations, 500);
</script>
</body></html>"""


class MutationPayload(BaseModel):
    mutation_type: str  # class_change | zindex | position_swap | selector_invalidation
    target: Optional[str] = "target-btn"
    value: Optional[str] = None


@app.post("/mutate/{session}")
async def inject_mutation(session: str, body: MutationPayload):
    if session not in _mutations:
        _mutations[session] = []
    _mutations[session].append({
        "type": body.mutation_type,
        "target": body.target,
        "value": body.value,
        "ts": time.time(),
    })
    return {"session": session, "mutations_injected": len(_mutations[session])}


@app.get("/mutations/{session}")
async def get_mutations(session: str):
    muts = _mutations.get(session, [])
    # Return and clear so each poll returns only new mutations
    _mutations[session] = []
    return muts


@app.delete("/mutations/{session}")
async def clear_mutations(session: str):
    _mutations[session] = []
    return {"cleared": True}


# ---------------------------------------------------------------------------
# Run directly
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="127.0.0.1", port=8765, log_level="warning")
