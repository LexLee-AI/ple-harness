"""End-to-end proof that llama.cpp's `exceed_context_size_error` is survivable.

The dev run starts `llama-server -c 262144` while `COMPACT_AT_TOKENS=200000`
and `MAX_OUTPUT_TOKENS=65536`, so a long task can push the prompt to where
`prompt + 65536 > 262144`. llama.cpp then answers HTTP 400:

  request (210123 tokens) exceeds the available context size (262144 tokens),
  try increasing it

Before the `WINDOW_RE` / `PROMPT_RE` additions this wording was unparseable:
`learn_context()` learned nothing, `room()` stayed None, and serve.py retried
blind. This test pins the fixed behaviour: the window and prompt are learned,
the output request is clamped to the real room, and the task finishes.

Fake server: the first request gets that exact 400; every later request gets
the scripted SSE turns from `stage2_smoke`. Offline, 127.0.0.1 only.

Run: python tests/ctx400_smoke.py
"""

import importlib.util
import json
import os
import socket
import subprocess
import sys
import tempfile
import threading
import time
from http.server import ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))


def load_smoke():
  spec = importlib.util.spec_from_file_location(
      "stage2_smoke", os.path.join(HERE, "stage2_smoke.py"))
  module = importlib.util.module_from_spec(spec)
  sys.modules[spec.name] = module
  spec.loader.exec_module(module)
  return module


smoke = load_smoke()

WINDOW, PROMPT = 262144, 210123
ROOM = WINDOW - PROMPT - 1024  # serve.py's CONTEXT_MARGIN
LLAMA_400 = json.dumps({
    "error": {
        "code": 400,
        "message": f"request ({PROMPT} tokens) exceeds the available context "
                   f"size ({WINDOW} tokens), try increasing it",
        "type": "exceed_context_size_error",
    },
}).encode()


class _CtxGateway(smoke._Gateway):
  """Fake llama-server: the first request is over the slot's context."""

  def do_POST(self):  # noqa: N802 (http.server API)
    n = int(self.headers.get("Content-Length") or 0)
    body = json.loads(self.rfile.read(n) or b"{}")
    if not self.path.rstrip("/").endswith("/chat/completions"):
      self.send_response(404)
      self.end_headers()
      return
    with self.server.lock:
      reject = not self.server.rejected
      if reject:
        self.server.rejected = True
        self.server.rejected_requests.append(body)
      else:
        self.server.requests.append(body)
    if reject:
      self.send_response(400)
      self.send_header("Content-Type", "application/json")
      self.send_header("Content-Length", str(len(LLAMA_400)))
      self.end_headers()
      self.wfile.write(LLAMA_400)
      return
    with self.server.lock:
      i = len(self.server.requests) - 1
      step = self.server.script[i] if i < len(self.server.script) else {"text": "extra"}
    self.send_response(200)
    self.send_header("Content-Type", "text/event-stream")
    self.send_header("Cache-Control", "no-cache")
    self.end_headers()
    for chunk in smoke._chunks(step, str(body.get("model") or "unknown")):
      self.wfile.write(b"data: " + json.dumps(chunk).encode() + b"\n\n")
      self.wfile.flush()
    self.wfile.write(b"data: [DONE]\n\n")
    self.wfile.flush()


def main():
  workdir = os.path.realpath(tempfile.mkdtemp(prefix="ple-ctx400-"))
  script = [
      {"id": "call_1", "tool": {"name": "write_file", "arguments": {
          "path": "output/answer.txt", "content": "hello\nstage2\n"}}},
      {"text": "Wrote output/answer.txt (13 bytes)."},
      {"id": "call_2", "tool": {"name": "bash", "arguments": {
          "command": "python3 -c \"print(open('output/answer.txt').read())\""}}},
      {"text": json.dumps(smoke.PASS_VERDICT)},
  ]
  srv = ThreadingHTTPServer(("127.0.0.1", 0), _CtxGateway)
  srv.script, srv.requests, srv.rejected_requests = script, [], []
  srv.rejected = False
  srv.lock = threading.Lock()
  threading.Thread(target=srv.serve_forever, daemon=True).start()
  gw_port = srv.server_address[1]

  with socket.socket() as s:
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
  env = {k: v for k, v in os.environ.items()
         if not k.startswith(("MODEL_", "OPENAI_"))
         and k not in ("REASONING_EFFORT", "MAX_OUTPUT_TOKENS",
                       "COMPACT_AT_TOKENS", "PORT")}
  env.update({
      "NO_PROXY": "127.0.0.1,localhost",
      "no_proxy": "127.0.0.1,localhost",
      "MODEL_NAME": "gemma-4-26b",
      "MODEL_API": "google-cloud/gemma-4-26b",
      "OPENAI_BASE_URL": f"http://127.0.0.1:{gw_port}/v1",
      "OPENAI_API_KEY": "sk-smoke-not-a-secret",
      "PORT": str(port),
      "REASONING_EFFORT": "high",
      "MAX_OUTPUT_TOKENS": "65536",
      "COMPACT_AT_TOKENS": "200000",
      # v3.8 wire contract only: v4 rubric + hard-check layers off
      "LEDGER_ENABLED": "0",
      "HARDCHECK_ENABLED": "0",
      "PLE_STATE_DIR": os.path.join(workdir, ".ple_state"),
  })
  proc = subprocess.Popen(
      [sys.executable, smoke.SERVE], cwd=smoke.ROOT, env=env,
      stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
  try:
    deadline, start = time.time() + 60, time.time()
    while time.time() < deadline:
      if proc.poll() is not None:
        raise AssertionError("serve.py exited early:\n" + proc.stderr.read())
      try:
        with socket.create_connection(("127.0.0.1", port), 0.2):
          break
      except OSError:
        time.sleep(0.05)
    else:
      raise AssertionError("serve.py did not listen within 60 s")
    print(f"  serve.py listening in {time.time() - start:.2f}s on 0.0.0.0:{port}")

    import asyncio
    task = {
        "type": "task", "protocol": 1, "session": "ctx400",
        "instruction": smoke.INSTRUCTION,
        "workdir": workdir,
        "limits": {"agent_timeout_sec": 21600, "exec_timeout_sec": 600,
                   "max_output_bytes": 1000000, "max_write_bytes": 1000000},
        "mcp_servers": [],
    }
    done, log, usage = asyncio.run(
        smoke.run_evaluator(port, workdir, task, timeout=180))
    assert done is not None, "no done frame:\n" + "\n".join(log[-20:])

    first = srv.rejected_requests[0]
    assert first.get("max_completion_tokens") == 65536, first.get(
        "max_completion_tokens")
    after = [r.get("max_completion_tokens") for r in srv.requests]
    assert after, "no request after the 400"
    # The retry right after the 400 is clamped to the learned room. Later calls
    # may ask again for the full ceiling: each successful response reports its
    # own `usage.prompt_tokens` (1200 in this fake), and serve.py recomputes
    # `room()` from it — which is what a real server reports too.
    assert after[0] == ROOM, (after[0], ROOM)
    assert len(srv.rejected_requests) == 1, "the clamp did not stick"
    out = os.path.join(workdir, "output/answer.txt")
    assert open(out).read() == "hello\nstage2\n", open(out).read()
    print(f"  first request             : max_completion_tokens=65536 -> 400"
          f" (prompt {PROMPT}, window {WINDOW})")
    print(f"  retry after the 400       : max_completion_tokens={after[0]}"
          f" (room {ROOM}); later calls {after[1:]} after usage.prompt_tokens=1200")
    print(f"  model calls               : {len(srv.requests)}"
          f" (no compaction round needed)")
    print("CTX400 SMOKE OK: window/prompt learned, output clamped, task finished")
  finally:
    proc.terminate()
    try:
      proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
      proc.kill()
    srv.shutdown()


if __name__ == "__main__":
  main()