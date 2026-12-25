"""Offline end-to-end smoke of the v4 rubric layer (stub gateway, no live model).

serve.py is started the way Stage 2 starts it (MODEL_NAME / OPENAI_BASE_URL /
OPENAI_API_KEY / PORT) with the v4 layer ON (defaults: LEDGER_ENABLED=1,
AUDIT_ROUNDS=2).  A local stub gateway answers:

  * streaming worker/verifier calls from a scripted list (SSE chunks);
  * non-streaming v4 calls (ledger clerk, blind auditor, reconcile) with
    canned JSON keyed by the system prompt.

The fake evaluator is stage2_smoke.run_evaluator (same WebSocket protocol).
It pins the whole v4 path end to end: ledger extraction + contract appended
to the first user message, direct_answers.md checked, the memo block skipped
for a strict-format .txt, one blind audit call that passes, the ledger state
written, then the v3.8 verifier.

Run:  python tests/v4_smoke.py
"""

import asyncio
import json
import os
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

INSTRUCTION = (
    "Write the file `output/answer.txt` in the working directory: two lines,"
    " hello and stage2, then one sentence stating which words the task asks"
    " for. Answer with a short summary of what you wrote."
)
ANSWER = (
    "hello\nstage2\n"
    "The task asks for the words hello and stage2: two lines, hello and"
    " stage2, in that order.\n"
)
QUOTE = (
    "The task asks for the words hello and stage2: two lines, hello and"
    " stage2, in that order."
)
DA = (
    "# Direct answers\n"
    "A1: The file holds two lines: hello and stage2, in that order. | Basis:"
    " output/answer.txt lines 1-2 | Confidence: high\n"
    "A2: The task asks for the words hello and stage2, stated in one sentence."
    " | Basis: output/answer.txt line 3 | Confidence: high\n"
    "A3: The summary says the file output/answer.txt was written with two"
    " lines. | Basis: output/answer.txt final paragraph | Confidence: med\n"
    "# Criterion conclusions\n"
    "C1: Criterion: \"Write the file output/answer.txt in the working"
    " directory\" | Conclusion: met | Basis: answer.txt lines 1-2 ="
    " hello and stage2\n"
    "C2: Criterion: \"two lines, hello and stage2\" | Conclusion: met |"
    " Basis: answer.txt lines 1-2 = hello / stage2\n"
    "C3: Criterion: \"one sentence stating which words the task asks for\""
    " | Conclusion: met | Basis: answer.txt line 3 = hello and stage2\n"
    "C4: Criterion: \"Answer with a short summary of what you wrote.\" |"
    " Conclusion: met | Basis: answer.txt line 3 = 2-line summary\n"
    "C5: Criterion: \"The file holds two lines: hello and stage2, in that"
    " order.\" | Conclusion: met | Basis: answer.txt lines 1-2 = hello and"
    " stage2\n"
    "C6: Criterion: \"The task asks for the words hello and stage2\" |"
    " Conclusion: met | Basis: answer.txt line 3 = hello and stage2\n"
    "C7: Criterion: \"then one sentence stating which words the task asks"
    " for\" | Conclusion: met | Basis: answer.txt line 3 = hello and stage2\n"
    "C8: Criterion: \"two lines, hello and stage2, then one sentence\" |"
    " Conclusion: met | Basis: answer.txt line 2 = stage2\n"
    "C9: Criterion: \"short summary of what you wrote\" | Conclusion: met |"
    " Basis: answer.txt line 3 = summary in 2 lines\n"
    "C10: Criterion: \"in the working directory: two lines, hello and"
    " stage2\" | Conclusion: met | Basis: answer.txt line 1 = hello (2 lines total)\n"
    "C11: Criterion: \"The task asks for the words hello and stage2,"
    " stated\" | Conclusion: met | Basis: answer.txt line 3 = 2 words hello and stage2\n"
    "C12: Criterion: \"The summary says the file output/answer.txt was"
    " written with two lines.\" | Conclusion: met |"
    " Basis: answer.txt line 3 = written 2 lines\n"
)
LEDGER_JSON = json.dumps({"items": [
    {"id": "A1", "kind": "deliverable",
     "text": "Write the file output/answer.txt with two lines hello and stage2",
     "check": "two lines: hello then stage2", "source_quote": "two lines, hello and stage2",
     "hint": ""},
    {"id": "A2", "kind": "question",
     "text": "State which words the task asks for", "check": "names hello and stage2",
     "source_quote": "which words the task asks for", "hint": ""},
    {"id": "A3", "kind": "deliverable", "text": "Answer with a short summary",
     "check": "a short summary", "source_quote": "Answer with a short summary of what you wrote",
     "hint": ""},
]})
AUDIT_JSON = json.dumps({
    "requirements": [
        {"id": "R1", "kind": "deliverable",
         "asks": "Write the file output/answer.txt with two lines hello and stage2",
         "source": "two lines, hello and stage2", "status": "answered",
         "quote": "hello\nstage2\n" + QUOTE, "where": "lines 1-3",
         "why": "the file holds the two lines"},
        {"id": "R2", "kind": "question",
         "asks": "State which words the task asks for",
         "source": "which words the task asks for", "status": "answered",
         "quote": QUOTE, "where": "line 3", "why": "names both words"},
        {"id": "R3", "kind": "deliverable", "asks": "Answer with a short summary",
         "source": "Answer with a short summary of what you wrote",
         "status": "answered", "quote": QUOTE, "where": "line 3",
         "why": "summarises the file"},
    ],
    "missing": [],
    "likely_failed_criteria": [],
})


class _GW(BaseHTTPRequestHandler):
  """Stub OpenAI-compatible endpoint: SSE for stream=true, JSON otherwise."""

  protocol_version = "HTTP/1.0"

  def log_message(self, *args):
    pass

  def do_POST(self):  # noqa: N802 (http.server API)
    n = int(self.headers.get("Content-Length") or 0)
    body = json.loads(self.rfile.read(n).decode("utf-8"))
    srv = self.server
    with srv.lock:
      srv.requests.append(body)
    if not body.get("stream"):
      sysmsg = ((body.get("messages") or [{}])[0] or {}).get("content", "")
      if "requirements clerk" in sysmsg:
        text, kind = LEDGER_JSON, "ledger"
      elif "completeness auditor" in sysmsg:
        text, kind = AUDIT_JSON, "audit"
      elif "reconcile two checklists" in sysmsg:
        text, kind = '{"map": [], "new": []}', "reconcile"
      else:
        text, kind = "{}", "other"
      with srv.lock:
        srv.aux.append(kind)
      data = json.dumps({
          "id": "aux-1", "object": "chat.completion", "created": 0,
          "model": body.get("model"),
          "choices": [{"index": 0, "finish_reason": "stop", "message": {
              "role": "assistant", "content": text}}],
          "usage": {"prompt_tokens": 900, "completion_tokens": 120,
                    "total_tokens": 1020},
      }).encode()
      self.send_response(200)
      self.send_header("Content-Type", "application/json")
      self.send_header("Content-Length", str(len(data)))
      self.end_headers()
      self.wfile.write(data)
      return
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
  workdir = os.path.realpath(tempfile.mkdtemp(prefix="ple-v4-smoke-"))
  state = os.path.join(workdir, ".ple_state")
  script = [
      # worker turn 1: write the deliverable
      {"id": "call_w1", "tool": {"name": "write_file", "arguments": {
          "path": "output/answer.txt", "content": ANSWER}}},
      # worker turn 2: write the direct answers file into the state dir
      {"id": "call_w2", "tool": {"name": "write_file", "arguments": {
          "path": os.path.join(state, "direct_answers.md"), "content": DA}}},
      # worker turn 3: final answer
      {"text": "Wrote output/answer.txt and the direct answers file."},
      # verifier turn 1: inspect
      {"id": "call_v1", "tool": {"name": "bash", "arguments": {
          "command": "python3 -c \"print(open('output/answer.txt').read())\""}}},
      # verifier turn 2: PASS
      {"text": json.dumps(s2.PASS_VERDICT)},
  ]
  srv = ThreadingHTTPServer(("127.0.0.1", 0), _GW)
  srv.script = script
  srv.requests = []
  srv.aux = []
  srv.lock = threading.Lock()
  threading.Thread(target=srv.serve_forever, daemon=True).start()
  port = s2.free_port()
  env = {
      k: v for k, v in os.environ.items()
      if not k.startswith(("MODEL_", "OPENAI_", "LEDGER", "AUDIT", "PLE_"))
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
      "HC_FINAL_SELFCHECK": "0",  # legacy turn-count smoke; P1-12 covered by test_fixes_p1_12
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
        "type": "task", "protocol": 1, "session": "v4-smoke",
        "instruction": INSTRUCTION, "workdir": workdir,
        "limits": {"agent_timeout_sec": 3600, "exec_timeout_sec": 600,
                   "max_output_bytes": 100000, "max_write_bytes": 10000000},
        "mcp_servers": [],
    }
    done, log, usage = asyncio.run(s2.run_evaluator(port, workdir, task))
    assert done, "no done message"
    assert done.get("final_message", "").strip(), done
    assert srv.aux == ["ledger", "audit"], srv.aux
    reqs = srv.requests
    # 1 ledger + 3 worker + 1 audit + 2 verifier = 7 model calls
    assert len(reqs) == 7, [r.get("stream") for r in reqs]
    ledger_req = reqs[0]
    assert ledger_req.get("stream") in (None, False), ledger_req.get("stream")
    assert ledger_req.get("temperature") == 0, ledger_req.get("temperature")
    assert ledger_req.get("model") == "gemini-4-neon", ledger_req.get("model")
    # the contract is appended once to the first user message
    first_user = [m for m in reqs[1]["messages"] if m["role"] == "user"][0]
    assert "Direct-answers contract" in first_user["content"], first_user["content"][-300:]
    assert first_user["content"].count("Direct-answers contract") == 1
    # the blind auditor sees only the instruction + deliverable text
    audit_req = [r for r in reqs if r.get("stream") in (None, False)][1]
    assert [m["role"] for m in audit_req["messages"]] == ["system", "user"]
    assert "tools" not in audit_req or not audit_req.get("tools")
    assert "=== direct_answers.md ===" in audit_req["messages"][1]["content"]
    # the strict-format .txt was NOT modified with a memo block
    answer = open(os.path.join(workdir, "output", "answer.txt"),
                  encoding="utf-8").read()
    assert answer == ANSWER, answer
    # state files: ledger.json (with the audit state) + direct_answers.md
    led = json.loads(open(os.path.join(state, "ledger.json"), encoding="utf-8").read())
    assert len(led["items"]) == 3 and led["state"]["audit_pass"] is True, led.get("state")
    assert led["state"]["audit_calls"] == 1 and led["state"]["da_ok"] is True
    assert os.path.exists(os.path.join(state, "direct_answers.md"))
    # usage: the v4 calls were reported too (aux 900+120 each, plus the model id)
    aux_usage = [u for u in usage if u.get("input_tokens") == 900]
    assert len(aux_usage) == 2, usage
    assert all(u.get("model") == "gemini-4-neon" for u in aux_usage), aux_usage
    assert any("v4 ledger: n=3 source=llm" in s for s in log), log
    assert any("v4 direct answers: ok" in s for s in log), log
    assert any("v4 audit round 0: PASS" in s for s in log), log
    assert any("verifier round 1/2: PASS" in s for s in log), log
    print("v4_smoke: OK")
    print("  model calls        :", len(reqs), "aux:", srv.aux)
    print("  ledger items       :", len(led["items"]), "audit_pass:", led["state"]["audit_pass"])
    print("  answer.txt intact  :", repr(answer[:40]), "...")
    for line in log:
      if line.startswith("v4 ") or "verifier round" in line:
        print("   log:", line[:120])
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