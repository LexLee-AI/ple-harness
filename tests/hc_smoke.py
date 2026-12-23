"""Offline end-to-end smoke of the v4 hard-check layer (stub gateway).

serve.py is started the way Stage 2 starts it (MODEL_NAME / OPENAI_BASE_URL /
OPENAI_API_KEY / PORT) with the rubric layer OFF (LEDGER_ENABLED=0) and the
hard-check layer ON (HARDCHECK_ENABLED=1, HC_ROUNDS=2) - proving the two are
independent.  A local stub gateway answers the scripted worker and verifier
turns over SSE.

The scripted path:
  1. worker builds output/submission.zip with notes.xlsx missing the Totals
     sheet and says it is done;
  2. deliverable gate passes (the zip is valid) -> M6 contract check finds
     C_MISSING_SHEET -> bounce, round 1/2 (patch prompt in the next request);
  3. worker rewrites the zip with both sheets and answers again -> M6/M5 clean
     -> "v4 hc: PASS" -> v3.8 verifier PASS -> done.
State files contract.json, truth_check.json, hardchecks.json are written to
PLE_STATE_DIR; register_check.json is absent (no register in the contract).

Run:  python tests/hc_smoke.py
"""

import asyncio
import io
import json
import os
import shlex
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import stage2_smoke as s2  # noqa: E402

INSTRUCTION = """Write the package to `output/submission.zip`.

## What you must deliver

Write **`output/submission.zip`** containing exactly these two files:

**1. `notes.xlsx`** — two worksheets.
* `Items`: one row per item — `item_id, value, units`.
* `Totals`: one row per item — `item_id, total_usd`.

**2. `basis.md`** — the basis memo.

Report the governing value after checking the project criteria.
"""

_BUILD = r'''mkdir -p output && python3 - <<'PY'
import io, zipfile, openpyxl
wb = openpyxl.Workbook()
ws = wb.active
ws.title = "Items"
ws.append(["item_id", "value", "units"])
ws.append(["I01", 1.5, "ft"])
ws.append(["I02", 2.0, "ft"])
if __GOOD__:
    ws2 = wb.create_sheet("Totals")
    ws2.append(["item_id", "total_usd"])
    ws2.append(["I01", 10])
    ws2.append(["I02", 20])
bio = io.BytesIO()
wb.save(bio)
with zipfile.ZipFile("output/submission.zip", "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("notes.xlsx", bio.getvalue())
    z.writestr("basis.md", "# Basis\n\nThe basis memo states the method, the "
               "inputs and the result of the calculation in full sentences.\n")
print("wrote output/submission.zip")
PY'''


def _build_cmd(good):
    # Run the build step with THIS interpreter (the test venv), not the
    # system `python3`: CI's system python lacks openpyxl (2026-12-19
    # validate run 50462952973 failed at "Fixed the Totals sheet").
    return _BUILD.replace("python3", shlex.quote(sys.executable), 1).replace(
        "__GOOD__", "True" if good else "False")


class _GW(BaseHTTPRequestHandler):
  """Stub OpenAI-compatible endpoint: scripted SSE for every stream call."""

  protocol_version = "HTTP/1.0"

  def log_message(self, *args):
    pass

  def do_POST(self):  # noqa: N802 (http.server API)
    n = int(self.headers.get("Content-Length") or 0)
    body = json.loads(self.rfile.read(n).decode("utf-8"))
    srv = self.server
    with srv.lock:
      srv.requests.append(body)
    assert body.get("stream"), "hard-check smoke expects no aux (non-stream) calls"
    with srv.lock:
      step = srv.script.pop(0) if srv.script else {"text": "unexpected call"}
    self.send_response(200)
    self.send_header("Content-Type", "text/event-stream")
    self.send_header("Cache-Control", "no-cache")
    self.end_headers()
    for chunk in s2._chunks(step, body.get("model") or "unknown"):
      self.wfile.write(b"data: " + json.dumps(chunk).encode() + b"\n\n")
      self.wfile.flush()
    self.wfile.write(b"data: [DONE]\n\n")
    self.wfile.flush()


def main():
  workdir = os.path.realpath(tempfile.mkdtemp(prefix="ple-hc-smoke-"))
  state = os.path.join(workdir, ".ple_state")
  proj = os.path.join(workdir, "project")
  os.makedirs(proj)
  with open(os.path.join(proj, "criteria.md"), "w") as f:
    f.write("# Project criteria\n\nI01 and I02 are the two schedule items.\n"
            "Governing value 120 mph.\n")
  script = [
      # worker turn 1: build the incomplete package
      {"id": "call_w1", "tool": {"name": "bash", "arguments": {
          "command": _build_cmd(False)}}},
      # worker turn 2: claim it is done -> M6 bounce (C_MISSING_SHEET)
      {"text": "Wrote output/submission.zip with notes.xlsx and basis.md."},
      # worker turn 3: rewrite the package with the Totals sheet
      {"id": "call_w2", "tool": {"name": "bash", "arguments": {
          "command": _build_cmd(True)}}},
      # worker turn 4: done again -> hard checks PASS -> verifier
      {"text": "Fixed the Totals sheet and re-wrote output/submission.zip."},
      # verifier turn 1: inspect
      {"id": "call_v1", "tool": {"name": "bash", "arguments": {
          "command": "ls -la output"}}},
      # verifier turn 2: PASS
      {"text": json.dumps(s2.PASS_VERDICT)},
  ]
  srv = ThreadingHTTPServer(("127.0.0.1", 0), _GW)
  srv.script = script
  srv.requests = []
  srv.lock = threading.Lock()
  threading.Thread(target=srv.serve_forever, daemon=True).start()
  port = s2.free_port()
  env = {
      k: v for k, v in os.environ.items()
      if not k.startswith(("MODEL_", "OPENAI_", "LEDGER", "AUDIT", "PLE_",
                           "HARDCHECK", "HC_"))
      and k not in ("REASONING_EFFORT", "MAX_OUTPUT_TOKENS",
                    "COMPACT_AT_TOKENS", "PORT", "JUDGE_MODEL")
  }
  env.update({
      "NO_PROXY": "127.0.0.1,localhost", "no_proxy": "127.0.0.1,localhost",
      "MODEL_NAME": "gemini-4-neon",
      "OPENAI_BASE_URL": f"http://127.0.0.1:{srv.server_address[1]}/v1",
      "OPENAI_API_KEY": "sk-smoke-not-a-secret",
      "PORT": str(port),
      "REASONING_EFFORT": "high",
      "MAX_OUTPUT_TOKENS": "65536",
      "COMPACT_AT_TOKENS": "200000",
      "PLE_STATE_DIR": state,
      "HC_FINAL_SELFCHECK": "0",  # legacy request-count smoke
      # rubric layer off, hard-check layer on: the two are independent
      "LEDGER_ENABLED": "0",
      "HARDCHECK_ENABLED": "1",
      "HC_ROUNDS": "2",
  })
  start = time.time()
  proc = subprocess.Popen(
      [sys.executable, os.path.join(ROOT, "serve.py")], cwd=ROOT, env=env,
      stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
  )
  try:
    deadline = start + 60
    while time.time() < deadline:
      if proc.poll() is not None:
        raise AssertionError("serve.py exited early:\n" + proc.stderr.read())
      try:
        with socket.create_connection(("127.0.0.1", port), 0.2):
          break
      except OSError:
        time.sleep(0.05)
    else:
      raise AssertionError("serve.py did not bind $PORT within 60 s")
    task = {
        "type": "task", "protocol": 1, "session": "hc-smoke",
        "instruction": INSTRUCTION, "workdir": workdir,
        "limits": {"agent_timeout_sec": 3600, "exec_timeout_sec": 600,
                   "max_output_bytes": 100000, "max_write_bytes": 10000000},
        "mcp_servers": [],
    }
    done, log, usage = asyncio.run(s2.run_evaluator(port, workdir, task))
    assert done, "no done message"
    final = done.get("final_message", "")
    assert "Fixed the Totals sheet" in final, final
    reqs = srv.requests
    # 4 worker turns + 2 verifier turns = 6 streaming calls, no aux calls
    assert len(reqs) == 6, len(reqs)
    assert not srv.script, srv.script
    # the bounce prompt reached the worker (3rd worker request = reqs[2])
    msgs = reqs[2]["messages"]
    bounce = [m for m in msgs if m.get("role") == "user"
              and "[harness hard-check]" in (m.get("content") or "")]
    assert len(bounce) == 1, [m.get("role") for m in msgs]
    assert "C_MISSING_SHEET" in bounce[0]["content"], bounce[0]["content"][:500]
    assert "round 1/2" in bounce[0]["content"]
    # the deliverable was rewritten by the worker (Totals now present)
    import zipfile
    z = zipfile.ZipFile(os.path.join(workdir, "output", "submission.zip"))
    assert sorted(z.namelist()) == ["basis.md", "notes.xlsx"], z.namelist()
    import openpyxl
    wb = openpyxl.load_workbook(io.BytesIO(z.read("notes.xlsx")), read_only=True)
    assert "Totals" in wb.sheetnames, wb.sheetnames
    wb.close()
    # state files
    hc = json.loads(open(os.path.join(state, "hardchecks.json"),
                         encoding="utf-8").read())
    assert hc["pass"] is True and hc["round"] == 1, hc
    assert [e["event"] for e in hc["log"]] == ["bounce", "pass"], hc["log"]
    assert hc["last"]["codes"] == [], hc["last"]
    assert not os.path.exists(os.path.join(state, "register_check.json"))
    con = json.loads(open(os.path.join(state, "contract.json"),
                          encoding="utf-8").read())
    assert con["contract"]["archive"] == "submission.zip", con["contract"]
    assert [f["name"] for f in con["contract"]["files"]] == [
        "notes.xlsx", "basis.md"], con["contract"]["files"]
    assert con["defects"] == []
    tr = json.loads(open(os.path.join(state, "truth_check.json"),
                         encoding="utf-8").read())
    assert tr["defects"] == [], tr
    assert any("v4 hc: bounce 1/2" in s and "C_MISSING_SHEET" in s for s in log), log
    assert any("v4 hc: PASS" in s for s in log), log
    assert any("v4 hc M6 contract: files=['notes.xlsx', 'basis.md']" in s for s in log), log
    assert any("v4 hc M5 truth: defects=0" in s for s in log), log
    assert any("verifier round 1/2: PASS" in s for s in log), log
    assert not any("v4 ledger" in s or "v4 audit" in s for s in log), log
    # order: bounce before PASS before the verifier
    i_b = [i for i, s in enumerate(log) if "v4 hc: bounce 1/2" in s][0]
    i_p = [i for i, s in enumerate(log) if "v4 hc: PASS" in s][0]
    i_v = [i for i, s in enumerate(log) if "verifier round 1/2" in s][0]
    assert i_b < i_p < i_v, (i_b, i_p, i_v)
    print("hc_smoke: OK")
    print("  model calls :", len(reqs))
    print("  final       :", final[:70])
    for line in log:
      if line.startswith("v4 hc") or "verifier round" in line:
        print("   log:", line[:130])
  finally:
    proc.terminate()
    try:
      proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
      proc.kill()
    shutil.rmtree(workdir, ignore_errors=True)
    srv.shutdown()


if __name__ == "__main__":
  main()