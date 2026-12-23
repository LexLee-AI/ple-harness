"""Stage 2 smoke test (offline): evaluator-injected env -> serve.py -> done.

Simulates, on 127.0.0.1 only, what the Stage 2 evaluation does:

  * a fake OpenAI-compatible gateway (SSE chat-completions chunks) that plays
    a scripted model: write a deliverable, answer, run one verifier inspection
    command, return a PASS verdict;
  * a fake evaluator WebSocket client that sends the task message, runs the
    harness's `exec` / `read_file` / `write_file` requests in a temp workdir
    and waits for `done`;
  * serve.py started with ONLY the variables the evaluator injects
    (MODEL_NAME, OPENAI_BASE_URL, OPENAI_API_KEY, PORT) plus the submission.yaml
    env, so the OpenAI-name fallback is exercised end to end.

No real model, key, or external endpoint is used. Run:

    python tests/stage2_smoke.py
"""

import asyncio
import base64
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

import websockets

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVE = os.path.join(ROOT, "serve.py")

INSTRUCTION = (
    "Write the file `output/answer.txt` in the working directory holding"
    " exactly two lines:\nhello\nstage2\nThen answer with a short summary of"
    " what you wrote."
)

PASS_VERDICT = {
    "verdict": "PASS",
    "checked": [
        "ran python3 to print output/answer.txt; 2 lines, 13 bytes, as asked"
    ],
    "recomputed": [{
        "claim": "output/answer.txt holds 'hello\\nstage2\\n' (13 bytes)",
        "value_in_deliverable": "hello\\nstage2\\n",
        "recomputed_value": "hello\\nstage2\\n",
        "source": "output/answer.txt:1-2",
        "how": "python3 - open('output/answer.txt').read()",
    }],
}


def _chunks(step, model):
  """Builds the SSE chunks for one scripted chat-completion response."""
  base = {
      "id": "chatcmpl-stage2-smoke",
      "object": "chat.completion.chunk",
      "created": 1790000000,
      "model": model,
  }
  if "tool" in step:
    t = step["tool"]
    args = json.dumps(t.get("arguments") or {})
    half = len(args) // 2
    yield {**base, "choices": [{
        "index": 0,
        "delta": {"role": "assistant", "tool_calls": [{
            "index": 0,
            "id": step["id"],
            "type": "function",
            "function": {"name": t["name"], "arguments": ""},
        }]},
        "finish_reason": None,
    }]}
    yield {**base, "choices": [{
        "index": 0,
        "delta": {"tool_calls": [{
            "index": 0, "function": {"arguments": args[:half]},
        }]},
        "finish_reason": None,
    }]}
    yield {**base, "choices": [{
        "index": 0,
        "delta": {"tool_calls": [{
            "index": 0, "function": {"arguments": args[half:]},
        }]},
        "finish_reason": None,
    }]}
    yield {**base, "choices": [{
        "index": 0, "delta": {}, "finish_reason": "tool_calls",
    }]}
  else:
    text = step.get("text", "")
    half = len(text) // 2
    if text[:half]:
      yield {**base, "choices": [{
          "index": 0, "delta": {"role": "assistant", "content": text[:half]},
          "finish_reason": None,
      }]}
    if text[half:]:
      yield {**base, "choices": [{
          "index": 0, "delta": {"content": text[half:]},
          "finish_reason": None,
      }]}
    yield {**base, "choices": [{
        "index": 0, "delta": {}, "finish_reason": "stop",
    }]}
  yield {**base, "choices": [], "usage": {
      "prompt_tokens": step.get("pt", 1200),
      "completion_tokens": step.get("ct", 40),
      "total_tokens": step.get("pt", 1200) + step.get("ct", 40),
      "prompt_tokens_details": {"cached_tokens": 0},
  }}


class _Gateway(BaseHTTPRequestHandler):
  """Fake OpenAI-compatible endpoint: POST /v1/chat/completions, SSE reply."""

  protocol_version = "HTTP/1.0"

  def log_message(self, *args):  # keep the test output quiet
    pass

  def do_POST(self):  # noqa: N802 (http.server API)
    n = int(self.headers.get("Content-Length") or 0)
    try:
      body = json.loads(self.rfile.read(n).decode("utf-8"))
    except ValueError:
      self.send_response(400)
      self.end_headers()
      return
    srv = self.server
    if not self.path.rstrip("/").endswith("/chat/completions"):
      self.send_response(404)
      self.end_headers()
      return
    with srv.lock:
      srv.requests.append(body)
      i = len(srv.requests) - 1
      step = srv.script[i] if i < len(srv.script) else {"text": "extra call"}
    self.send_response(200)
    self.send_header("Content-Type", "text/event-stream")
    self.send_header("Cache-Control", "no-cache")
    self.end_headers()
    model = str(body.get("model") or "unknown")
    for chunk in _chunks(step, model):
      self.wfile.write(b"data: " + json.dumps(chunk).encode() + b"\n\n")
      self.wfile.flush()
    self.wfile.write(b"data: [DONE]\n\n")
    self.wfile.flush()


def start_gateway(script):
  srv = ThreadingHTTPServer(("127.0.0.1", 0), _Gateway)
  srv.script = script
  srv.requests = []
  srv.lock = threading.Lock()
  threading.Thread(target=srv.serve_forever, daemon=True).start()
  return srv


def free_port():
  with socket.socket() as s:
    s.bind(("127.0.0.1", 0))
    return s.getsockname()[1]


def _inside(path, workdir):
  p = path if os.path.isabs(path) else os.path.join(workdir, path)
  p = os.path.normpath(p)
  if not (p == workdir or p.startswith(workdir + os.sep)):
    raise ValueError(f"path escapes the smoke workdir: {path}")
  return p


async def run_evaluator(port, workdir, task, timeout=180):
  """Fake evaluator: one WebSocket connection, one task, like the harness sees."""
  log, usage, done = [], [], None
  async with websockets.connect(
      f"ws://127.0.0.1:{port}", max_size=16 * 2**20, open_timeout=10
  ) as ws:
    await ws.send(json.dumps(task))
    while True:
      msg = json.loads(await asyncio.wait_for(ws.recv(), timeout))
      kind = msg.get("type")
      if kind == "exec":
        try:
          proc = subprocess.run(
              ["bash", "-c", msg["command"]],
              cwd=workdir,
              text=True,
              capture_output=True,
              timeout=min(int(msg.get("timeout_sec") or 120), 600),
          )
          out, rc, timed_out = (proc.stdout or "") + (proc.stderr or ""), proc.returncode, False
        except subprocess.TimeoutExpired:
          out, rc, timed_out = "", 124, True
        await ws.send(json.dumps({
            "type": "result", "id": msg["id"], "exit_code": rc,
            "output": out[-100000:], "truncated": len(out) > 100000,
            "timed_out": timed_out,
        }))
      elif kind == "read_file":
        p = _inside(msg["path"], workdir)
        try:
          data = open(p, "rb").read()
          await ws.send(json.dumps({
              "type": "result", "id": msg["id"], "ok": True,
              "content_b64": base64.b64encode(data).decode(),
              "size": len(data), "truncated": False,
          }))
        except OSError as exc:
          await ws.send(json.dumps({
              "type": "result", "id": msg["id"], "ok": False,
              "error": str(exc),
          }))
      elif kind == "write_file":
        p = _inside(msg["path"], workdir)
        data = base64.b64decode(msg.get("content_b64") or "")
        os.makedirs(os.path.dirname(p) or workdir, exist_ok=True)
        mode = "ab" if msg.get("append") else "wb"
        with open(p, mode) as f:
          f.write(data)
        await ws.send(json.dumps({
            "type": "result", "id": msg["id"], "ok": True, "size": len(data),
        }))
      elif kind == "log":
        log.append(msg.get("text", ""))
      elif kind == "usage":
        usage.append(msg)
      elif kind == "done":
        done = msg
        break
      elif kind == "error":
        raise AssertionError("serve.py sent error: " + str(msg.get("message")))
      elif kind == "http":
        await ws.send(json.dumps({
            "type": "result", "id": msg.get("id"), "ok": False,
            "error": "no MCP servers in the smoke task",
        }))
      # any other frame is ignored, as an evaluator would not send one
  return done, log, usage


def main():
  workdir = tempfile.mkdtemp(prefix="ple-stage2-smoke-")
  workdir = os.path.realpath(workdir)
  script = [
      # worker turn 1: write the deliverable with the built-in write_file tool
      {"id": "call_smoke_write", "tool": {"name": "write_file", "arguments": {
          "path": "output/answer.txt", "content": "hello\nstage2\n"}}},
      # worker turn 2: final answer (no tool calls)
      {"text": "Wrote output/answer.txt (13 bytes): two lines, hello and"
               " stage2."},
      # verifier turn 1: run an inspection command
      {"id": "call_smoke_check", "tool": {"name": "bash", "arguments": {
          "command": "python3 -c \"print(open('output/answer.txt').read())\""}}},
      # verifier turn 2: PASS verdict carrying a recomputed value
      {"text": json.dumps(PASS_VERDICT)},
  ]
  gateway = start_gateway(script)
  gw_port = gateway.server_address[1]
  port = free_port()
  env = {
      k: v for k, v in os.environ.items()
      if not k.startswith(("MODEL_", "OPENAI_"))
      and k not in ("REASONING_EFFORT", "MAX_OUTPUT_TOKENS",
                    "COMPACT_AT_TOKENS", "PORT")
  }
  env.update({
      "NO_PROXY": "127.0.0.1,localhost",
      "no_proxy": "127.0.0.1,localhost",
      # what the Stage 2 evaluator injects: model id, gateway URL, key
      "MODEL_NAME": "gemini-4-neon",
      "OPENAI_BASE_URL": f"http://127.0.0.1:{gw_port}/v1",
      "OPENAI_API_KEY": "sk-smoke-not-a-secret",
      "PORT": str(port),
      # submission.yaml env
      "REASONING_EFFORT": "high",
      "MAX_OUTPUT_TOKENS": "65536",
      "COMPACT_AT_TOKENS": "200000",
      # this smoke reproduces the Stage 2 (v3.8) wire contract with a fixed
      # scripted model; the v4 rubric layer has its own suite
      # (tests/test_v4_rubric.py) and its state dir is kept in the workdir
      "LEDGER_ENABLED": "0",
      "HARDCHECK_ENABLED": "0",
      "PLE_STATE_DIR": os.path.join(workdir, ".ple_state"),
      "HC_FINAL_SELFCHECK": "0",  # legacy request-count smoke
  })
  start = time.time()
  proc = subprocess.Popen(
      [sys.executable, SERVE], cwd=ROOT, env=env,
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
    bound = time.time() - start

    task = {
        "type": "task", "protocol": 1, "session": "stage2-smoke",
        "instruction": INSTRUCTION, "workdir": workdir,
        "limits": {"agent_timeout_sec": 21600, "exec_timeout_sec": 600,
                   "max_output_bytes": 100000, "max_write_bytes": 10000000},
        "mcp_servers": [],
    }
    done, log, usage = asyncio.run(run_evaluator(port, workdir, task))
    assert done, "no done message"
    final_message = done.get("final_message") or ""
    assert final_message.strip(), "empty final_message"
    answer = open(os.path.join(workdir, "output", "answer.txt"),
                  encoding="utf-8").read()
    assert answer == "hello\nstage2\n", repr(answer)

    reqs = gateway.requests
    assert len(reqs) == 4, f"expected 4 model calls, got {len(reqs)}"
    first = reqs[0]
    assert first.get("model") == "gemini-4-neon", first.get("model")
    assert first.get("reasoning_effort") == "high", first.get("reasoning_effort")
    assert first.get("max_completion_tokens") == 65536, first.get("max_completion_tokens")
    assert first.get("tool_choice") == "auto"
    assert first.get("stream") is True
    assert first.get("stream_options", {}).get("include_usage") is True
    names = [t["function"]["name"] for t in first.get("tools", [])]
    assert {"bash", "read_file", "write_file", "edit_file"} <= set(names), names
    # worker history: system + instruction, then assistant tool_call + tool result
    roles = [m["role"] for m in first.get("messages", [])]
    assert roles[:2] == ["system", "user"], roles
    assert reqs[2].get("tool_choice") == "auto"  # verifier
    print("stage2_smoke: OK")
    print(f"  bind + first listen       : {bound:.2f} s")
    print(f"  model calls               : {len(reqs)}")
    print(f"  model id on the wire      : {first.get('model')}")
    print(f"  reasoning_effort          : {first.get('reasoning_effort')}")
    print(f"  max_completion_tokens     : {first.get('max_completion_tokens')}")
    print(f"  deliverable               : output/answer.txt = {answer!r}")
    print(f"  final_message             : {final_message[:90]!r}")
    print(f"  usage messages            : {len(usage)}")
    print(f"  harness log lines         : {len(log)}")
    for line in log:
      print("    log:", line[:140])
  finally:
    proc.terminate()
    try:
      proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
      proc.kill()
    shutil.rmtree(workdir, ignore_errors=True)
    gateway.shutdown()


if __name__ == "__main__":
  main()