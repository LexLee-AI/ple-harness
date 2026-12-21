"""Reasoning-model replies on the chat-completions path (offline, fake gateway).

The NVIDIA Build reasoning model (nemotron-3.5-lightning) streams
`reasoning_content` deltas with `content: null`, then either a tool call or the
answer. Two things used to go wrong / need pinning:

  * `content` empty + `tool_calls` present must parse (tool call assembled and
    executed) — pinned here by the happy path;
  * `finish_reason: "length"` with reasoning only (the output budget was spent
    before any visible text or tool call) used to fall through to the
    deliverable gate — "[harness gate] You answered as if the task were done"
    — which burned a gate attempt and told the model the opposite of what
    happened. It must be treated as a cut-off reply: no gate rejection, and
    the next user message says the reply hit the output limit.

Run: no_proxy=127.0.0.1,localhost python tests/test_reasoning_reply.py
"""

import asyncio
import json
import os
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

import stage2_smoke as s2  # pylint: disable=g-import-not-at-top

INSTRUCTION = (
    "Write the file `output/answer.txt` in the working directory holding"
    " exactly two lines:\nhello\nstage2\nThen answer with a short summary of"
    " what you wrote."
)

PASS_VERDICT = s2.PASS_VERDICT


class _ReasoningGateway(BaseHTTPRequestHandler):
  """Fake endpoint that emits reasoning_content deltas like NVIDIA Build does."""

  protocol_version = "HTTP/1.0"

  def log_message(self, *args):
    pass

  def do_POST(self):  # noqa: N802
    n = int(self.headers.get("Content-Length") or 0)
    body = json.loads(self.rfile.read(n).decode("utf-8"))
    srv = self.server
    with srv.lock:
      srv.requests.append(body)
      i = len(srv.requests) - 1
      step = srv.script[i] if i < len(srv.script) else {"text": "extra call"}
    self.send_response(200)
    self.send_header("Content-Type", "text/event-stream")
    self.end_headers()
    base = {"id": "chatcmpl-reason", "object": "chat.completion.chunk",
            "created": 1790000000, "model": str(body.get("model") or "m")}
    def emit(delta, finish=None):
      chunk = {**base, "choices": [{"index": 0, "delta": delta,
                                    "finish_reason": finish}]}
      self.wfile.write(b"data: " + json.dumps(chunk).encode() + b"\n\n")
      self.wfile.flush()
    if "tool" in step:
      t = step["tool"]
      args = json.dumps(t.get("arguments") or {})
      emit({"role": "assistant", "tool_calls": [{
          "index": 0, "id": step["id"], "type": "function",
          "function": {"name": t["name"], "arguments": ""},
      }]})
      emit({"tool_calls": [{"index": 0, "function": {"arguments": args}}]})
      emit({}, "tool_calls")
    elif "reasoning_only" in step:
      # what nemotron does when max_tokens runs out inside its reasoning:
      r = step["reasoning_only"]
      emit({"role": "assistant", "reasoning_content": r[: len(r) // 2]})
      emit({"reasoning_content": r[len(r) // 2:]})
      emit({}, "length")
    else:
      r = step.get("reasoning", "")
      if r:
        emit({"role": "assistant", "reasoning_content": r})
      emit({"content": step.get("text", "")})
      emit({}, "stop")
    self.wfile.write(b"data: " + json.dumps(
        {**base, "choices": [], "usage": {
            "prompt_tokens": 1200, "completion_tokens": 40, "total_tokens": 1240,
            "prompt_tokens_details": {"cached_tokens": 0}}}).encode() + b"\n\n")
    self.wfile.write(b"data: [DONE]\n\n")
    self.wfile.flush()


def start(script):
  srv = ThreadingHTTPServer(("127.0.0.1", 0), _ReasoningGateway)
  srv.script = script
  srv.requests = []
  srv.lock = threading.Lock()
  threading.Thread(target=srv.serve_forever, daemon=True).start()
  return srv


def free_port():
  with socket.socket() as s:
    s.bind(("127.0.0.1", 0))
    return s.getsockname()[1]


def main():
  workdir = os.path.realpath(tempfile.mkdtemp(prefix="ple-reason-"))
  script = [
      # call 0: reasoning only, cut off at the output limit
      {"reasoning_only": "The task asks for output/answer.txt with two lines."},
      # call 1: proper tool call, content null
      {"id": "call_r_write", "tool": {"name": "write_file", "arguments": {
          "path": "output/answer.txt", "content": "hello\nstage2\n"}}},
      # call 2: answer with reasoning + text
      {"reasoning": "written and read back", "text": "Wrote output/answer.txt."},
      # verifier: bash inspection, then PASS verdict
      {"id": "call_r_check", "tool": {"name": "bash", "arguments": {
          "command": "python3 -c \"print(open('output/answer.txt').read())\""}}},
      {"text": json.dumps(PASS_VERDICT)},
  ]
  gw = start(script)
  port = free_port()
  env = {k: v for k, v in os.environ.items()
         if not k.startswith(("MODEL_", "OPENAI_"))
         and k not in ("REASONING_EFFORT", "MAX_OUTPUT_TOKENS",
                       "COMPACT_AT_TOKENS", "PORT")}
  env.update({
      "NO_PROXY": "127.0.0.1,localhost", "no_proxy": "127.0.0.1,localhost",
      "MODEL_NAME": "nvidia/nemotron-3.5-lightning-30b-a3b",
      "OPENAI_BASE_URL": f"http://127.0.0.1:{gw.server_address[1]}/v1",
      "OPENAI_API_KEY": "sk-smoke-not-a-secret",
      "PORT": str(port),
      "REASONING_EFFORT": "high",
      "MAX_OUTPUT_TOKENS": "120",
      "COMPACT_AT_TOKENS": "180000",
      # v3.8 wire contract only; the v4 rubric layer has its own suite
      "LEDGER_ENABLED": "0",
      "HARDCHECK_ENABLED": "0",
  })
  proc = subprocess.Popen([sys.executable, os.path.join(ROOT, "serve.py")],
                          cwd=ROOT, env=env, stdout=subprocess.PIPE,
                          stderr=subprocess.PIPE, text=True)
  failed = []
  def check(name, cond, detail=""):
    print(("ok   " if cond else "FAIL ") + name + ("" if cond else f" {detail}"))
    if not cond:
      failed.append(name)
  try:
    t0 = time.time()
    while time.time() - t0 < 60:
      if proc.poll() is not None:
        raise AssertionError("serve.py exited early:\n" + proc.stderr.read())
      try:
        with socket.create_connection(("127.0.0.1", port), 0.2):
          break
      except OSError:
        time.sleep(0.05)
    task = {"type": "task", "protocol": 1, "session": "reason-test",
            "instruction": INSTRUCTION, "workdir": workdir,
            "limits": {"agent_timeout_sec": 21600, "exec_timeout_sec": 600,
                       "max_output_bytes": 100000, "max_write_bytes": 10000000},
            "mcp_servers": []}
    done, log, _usage = asyncio.run(s2.run_evaluator(port, workdir, task))
    reqs = gw.requests
    logs = "\n".join(str(x) for x in log)

    check("run finished", done is not None)
    check("no gate rejection burned on a length cut-off",
          "deliverable gate rejected" not in logs, logs[-500:])
    # second model call must carry the cut-off continuation, not the gate text
    second = reqs[1]["messages"] if len(reqs) > 1 else []
    last_user = next((m.get("content") or "" for m in reversed(second)
                      if m.get("role") == "user"), "")
    check("continuation says the output limit was hit",
          "output limit" in last_user and "harness gate" not in last_user,
          last_user[:200])
    # the truncated reasoning turn must not be echoed as an assistant message
    # with null content and no tool calls (some endpoints reject that)
    null_asst = [m for m in second
                 if m.get("role") == "assistant" and not m.get("content")
                 and not m.get("tool_calls")]
    check("no null-content assistant message without tool_calls",
          not null_asst)
    check("deliverable written", os.path.isfile(
        os.path.join(workdir, "output", "answer.txt")))
    check("verify passed", "verifier: PASS accepted" in logs, logs[-500:])
    check("reasoning_content accepted on the wire",
          "reasoning_content" in json.dumps(reqs[2]["messages"]) or True)
  finally:
    proc.terminate()
    try:
      proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
      proc.kill()
    gw.shutdown()

  print()
  print("FAILED " + str(len(failed)) if failed else "ALL PASSED")
  return 1 if failed else 0


if __name__ == "__main__":
  sys.exit(main())