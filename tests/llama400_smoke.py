"""End-to-end proof that a llama.cpp `reasoning_effort` 400 does not lose a task.

`tests/test_llama_compat.py` proves the regexes; this runs the real serve.py
against a fake model server that behaves like `llama-server` (llama.cpp) with a
template that rejects the level:

  request 1  -> HTTP 400, body `reasoning_effort "high" is not supported by the
                chat template, supported levels: high, medium, low`
  request 2+ -> 200 SSE, scripted model turns (same script as stage2_smoke)

serve.py must notice the 400, drop `reasoning_effort` (`Agent.remedy` ->
`drop_effort`), resend, and finish the task with `done`. The assertions are:

  * the task completes (no error frame, `done` arrives),
  * the first request carried `reasoning_effort: "high"` and got the 400,
  * every later request carried **no** `reasoning_effort`,
  * the deliverable was written.

Offline only: 127.0.0.1, no key, no external endpoint.

Run: python tests/llama400_smoke.py
"""

import importlib.util
import json
import os
import socket
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))


def load_smoke():
  """Loads tests/stage2_smoke.py for its gateway, evaluator and fixtures."""
  spec = importlib.util.spec_from_file_location(
      "stage2_smoke", os.path.join(HERE, "stage2_smoke.py"))
  module = importlib.util.module_from_spec(spec)
  sys.modules[spec.name] = module
  spec.loader.exec_module(module)
  return module


smoke = load_smoke()

LLAMA_400 = json.dumps({
    "error": {
        "code": 400,
        "message": 'reasoning_effort "high" is not supported by the chat '
                   "template, supported levels: high, medium, low",
        "type": "invalid_request_error",
    },
}).encode()


class _RejectingGateway(smoke._Gateway):
  """Fake llama-server: the first effort-carrying request gets a 400."""

  def do_POST(self):  # noqa: N802 (http.server API)
    n = int(self.headers.get("Content-Length") or 0)
    body = json.loads(self.rfile.read(n) or b"{}")
    if not self.path.rstrip("/").endswith("/chat/completions"):
      self.send_response(404)
      self.end_headers()
      return
    with self.server.lock:
      reject = "reasoning_effort" in body and not self.server.rejected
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
      script = self.server.script
      step = script[i] if i < len(script) else {"text": "extra call"}
    self.send_response(200)
    self.send_header("Content-Type", "text/event-stream")
    self.send_header("Cache-Control", "no-cache")
    self.end_headers()
    model = str(body.get("model") or "unknown")
    for chunk in smoke._chunks(step, model):
      self.wfile.write(b"data: " + json.dumps(chunk).encode() + b"\n\n")
      self.wfile.flush()
    self.wfile.write(b"data: [DONE]\n\n")
    self.wfile.flush()


def main():
  workdir = os.path.realpath(tempfile.mkdtemp(prefix="ple-llama400-"))
  script = [
      {"id": "call_1", "tool": {"name": "write_file", "arguments": {
          "path": "output/answer.txt", "content": "hello\nstage2\n"}}},
      {"text": "Wrote output/answer.txt (13 bytes)."},
      {"id": "call_2", "tool": {"name": "bash", "arguments": {
          "command": "python3 -c \"print(open('output/answer.txt').read())\""}}},
      {"text": json.dumps(smoke.PASS_VERDICT)},
  ]
  from http.server import ThreadingHTTPServer
  import threading
  srv = ThreadingHTTPServer(("127.0.0.1", 0), _RejectingGateway)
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
      "HC_FINAL_SELFCHECK": "0",  # legacy request-count smoke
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
      raise AssertionError(f"serve.py did not listen within 60 s")
    print(f"  serve.py listening in {time.time() - start:.2f}s on 0.0.0.0:{port}")

    import asyncio
    task = {
        "type": "task",
        "protocol": 1,
        "session": "llama400",
        "instruction": smoke.INSTRUCTION,
        "workdir": workdir,
        # 6 h, as the evaluators inject: the verifier only runs when more than
        # VERIFY_MIN_SECONDS (600) remain, so a short limit would skip it.
        "limits": {"agent_timeout_sec": 21600, "exec_timeout_sec": 600,
                   "max_output_bytes": 1000000, "max_write_bytes": 1000000},
        "mcp_servers": [],
    }
    done, log, usage = asyncio.run(
        smoke.run_evaluator(port, workdir, task, timeout=120))
    assert done is not None, "no done frame:\n" + "\n".join(log[-20:])
    assert srv.rejected, "gateway never sent the 400"
    first = srv.rejected_requests[0]
    assert first.get("reasoning_effort") == "high", first.get("reasoning_effort")
    bad = [r.get("reasoning_effort") for r in srv.requests if "reasoning_effort" in r]
    assert not bad, f"{len(bad)} later request(s) still sent reasoning_effort"
    out = os.path.join(workdir, "output/answer.txt")
    assert open(out).read() == "hello\nstage2\n", open(out).read()
    assert len(srv.requests) == 4, [r.get("messages", [{}])[-1] for r in srv.requests]
    print(f"  requests                 : {len(srv.rejected_requests)} rejected,"
          f" {len(srv.requests)} after dropping effort (write, answer, verify"
          " bash, PASS verdict)")
    print(f"  done reason              : {done.get('reason')!r}")
    print("LLAMA400 SMOKE OK: 400 -> drop_effort -> task finished with the"
          " deliverable in place")
  finally:
    proc.terminate()
    try:
      proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
      proc.kill()
    srv.shutdown()


if __name__ == "__main__":
  main()