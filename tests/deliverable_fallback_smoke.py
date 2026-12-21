"""Offline smoke test for the deliverable fallback in serve.py.

Plays a model that answers "done" three times and never writes a file, against
a fake gateway and a fake evaluator (both on 127.0.0.1, no real model). What
must happen:

  * the deliverable gate rejects the first two answers;
  * with the gate budget used up, the harness writes the last answer to the
    requested path itself, reads it back, and only then lets the run end;
  * the file exists, is non-empty, and carries the fallback header.

The verifier is skipped on purpose (agent_timeout_sec below VERIFY_MIN_SECONDS).

Run: no_proxy=127.0.0.1,localhost python tests/deliverable_fallback_smoke.py
"""

import asyncio
import os
import socket
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

import stage2_smoke as s2  # pylint: disable=g-import-not-at-top

INSTRUCTION = (
    "Write the file `output/answer.txt` in the working directory holding the"
    " final result, then answer with a short summary."
)


def main():
  workdir = os.path.realpath(tempfile.mkdtemp(prefix="ple-fallback-"))
  script = [
      {"text": "Done. I wrote output/answer.txt."},
      {"text": "Everything is complete; output/answer.txt is in place."},
      {"text": "FINAL: the result is 42, written to output/answer.txt."},
  ]
  gateway = s2.start_gateway(script)
  gw_port = gateway.server_address[1]
  port = s2.free_port()
  env = {
      k: v for k, v in os.environ.items()
      if not k.startswith(("MODEL_", "OPENAI_"))
      and k not in ("REASONING_EFFORT", "MAX_OUTPUT_TOKENS",
                    "COMPACT_AT_TOKENS", "PORT", "DELIVERABLE_GATE_ATTEMPTS")
  }
  env.update({
      "NO_PROXY": "127.0.0.1,localhost",
      "no_proxy": "127.0.0.1,localhost",
      "MODEL_NAME": "gemma-4-26b",
      "OPENAI_BASE_URL": f"http://127.0.0.1:{gw_port}/v1",
      "OPENAI_API_KEY": "sk-smoke-not-a-secret",
      "PORT": str(port),
      "REASONING_EFFORT": "high",
      "MAX_OUTPUT_TOKENS": "8192",
      "COMPACT_AT_TOKENS": "180000",
      "DELIVERABLE_GATE_ATTEMPTS": "2",
      # v3.8 wire contract only: v4 rubric + hard-check layers off
      "LEDGER_ENABLED": "0",
      "HARDCHECK_ENABLED": "0",
      "PLE_STATE_DIR": os.path.join(workdir, ".ple_state"),
  })
  proc = subprocess.Popen(
      [sys.executable, s2.SERVE], cwd=ROOT, env=env,
      stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
  )
  try:
    deadline = time.time() + 60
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
        "type": "task", "protocol": 1, "session": "fallback-smoke",
        "instruction": INSTRUCTION, "workdir": workdir,
        "limits": {"agent_timeout_sec": 300, "exec_timeout_sec": 120,
                   "max_output_bytes": 100000, "max_write_bytes": 10000000},
        "mcp_servers": [],
    }
    done, log, _usage = asyncio.run(s2.run_evaluator(port, workdir, task))
    assert done, "no done message"
    path = os.path.join(workdir, "output", "answer.txt")
    assert os.path.isfile(path), "fallback did not write output/answer.txt"
    body = open(path, encoding="utf-8").read()
    assert "harness fallback" in body, body[:200]
    assert "the result is 42" in body, body[-300:]
    assert done.get("final_message", "").strip(), "empty final_message"

    logs = "\n".join(str(m) for m in log)
    assert "deliverable gate rejected final answer #2" in logs, logs[-1500:]
    assert "deliverable fallback: wrote" in logs and "verified" in logs, logs[-1500:]

    calls = len(gateway.requests)
    print("deliverable_fallback_smoke: OK")
    print(f"  model calls            : {calls} (2 gate rejections + 1 final)")
    print(f"  fallback bytes         : {len(body.encode())}")
    print(f"  file                   : output/answer.txt")
  finally:
    proc.terminate()
    try:
      proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
      proc.kill()
  return 0


if __name__ == "__main__":
  sys.exit(main())