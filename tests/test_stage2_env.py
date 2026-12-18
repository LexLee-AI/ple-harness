"""Stage 2 environment-contract tests (offline: no network, no model endpoint).

The evaluator injects the model settings (docs/models.md, "What your server
receives"): `MODEL_NAME` is the model id, and the gateway URL and key arrive in
`MODEL_BASE_URL` / `MODEL_API_KEY` and in `OPENAI_BASE_URL` / `OPENAI_API_KEY`.
serve.py must read them and hard-code nothing; it must bind 0.0.0.0:$PORT and
accept WebSocket connections without delay.

Run:  python tests/test_stage2_env.py
"""

import asyncio
import json
import os
import socket
import subprocess
import sys
import time
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVE = os.path.join(ROOT, "serve.py")

# Variables the evaluator injects (and the optional harness knobs).
STRIP_PREFIXES = ("MODEL_", "OPENAI_")
STRIP_EXACT = {
    "REASONING_EFFORT",
    "MAX_OUTPUT_TOKENS",
    "COMPACT_AT_TOKENS",
    "PORT",
    "NO_PROXY",
    "no_proxy",
}


def clean_env(**overrides):
  """A copy of os.environ without any evaluator/model variables."""
  env = {}
  for k, v in os.environ.items():
    if k.startswith(STRIP_PREFIXES) or k in STRIP_EXACT:
      continue
    env[k] = v
  # never let a developer proxy intercept 127.0.0.1
  env["NO_PROXY"] = env["no_proxy"] = "127.0.0.1,localhost"
  for k, v in overrides.items():
    env[k] = v
  return env


def probe(env):
  """Imports serve.py in a subprocess with `env` and returns its settings."""
  code = (
      "import json, serve\n"
      "print(json.dumps({"
      "'MODEL': serve.MODEL, 'URL': serve.MODEL_BASE_URL,"
      " 'KEY': serve.MODEL_API_KEY, 'EFFORT': serve.EFFORT,"
      " 'CACHE_MARK': serve.CACHE_MARK,"
      " 'base_url': str(serve.client.base_url),"
      " 'api_key': serve.client.api_key}))"
  )
  out = subprocess.run(
      [sys.executable, "-c", code],
      cwd=ROOT,
      env=env,
      capture_output=True,
      text=True,
      timeout=90,
  )
  if out.returncode != 0:
    raise AssertionError("import serve failed:\n" + out.stderr[-3000:])
  return json.loads(out.stdout.strip().splitlines()[-1])


def free_port():
  with socket.socket() as s:
    s.bind(("127.0.0.1", 0))
    return s.getsockname()[1]


class EnvContractTest(unittest.TestCase):

  def test_openai_variables_are_read_when_model_variables_are_absent(self):
    # An evaluator that injects only the OpenAI SDK names must still work.
    got = probe(clean_env(
        MODEL_NAME="gemini-4-neon",
        OPENAI_BASE_URL="http://127.0.0.1:18080/v1",
        OPENAI_API_KEY="sk-openai-style",
    ))
    self.assertEqual(got["MODEL"], "gemini-4-neon")
    self.assertEqual(got["URL"], "http://127.0.0.1:18080/v1")
    self.assertEqual(got["KEY"], "sk-openai-style")
    self.assertIn("127.0.0.1:18080", got["base_url"])
    self.assertEqual(got["api_key"], "sk-openai-style")

  def test_model_variables_take_priority_over_openai_variables(self):
    got = probe(clean_env(
        MODEL_NAME="gemini-4-neon",
        MODEL_BASE_URL="http://127.0.0.1:18081/v1",
        MODEL_API_KEY="sk-model-style",
        OPENAI_BASE_URL="http://127.0.0.1:9999/v1",
        OPENAI_API_KEY="sk-openai-style",
    ))
    self.assertEqual(got["URL"], "http://127.0.0.1:18081/v1")
    self.assertEqual(got["KEY"], "sk-model-style")
    self.assertIn("127.0.0.1:18081", got["base_url"])
    self.assertEqual(got["api_key"], "sk-model-style")

  def test_empty_variables_fall_through(self):
    got = probe(clean_env(
        MODEL_NAME="gemini-4-neon",
        MODEL_BASE_URL="",
        MODEL_API_KEY="  ",
        OPENAI_BASE_URL="http://127.0.0.1:18082/v1",
        OPENAI_API_KEY="sk-only-openai",
    ))
    self.assertEqual(got["URL"], "http://127.0.0.1:18082/v1")
    self.assertEqual(got["KEY"], "sk-only-openai")

  def test_gemini_4_neon_defaults(self):
    got = probe(clean_env(
        MODEL_NAME="gemini-4-neon",
        OPENAI_BASE_URL="http://127.0.0.1:18083/v1",
        OPENAI_API_KEY="x",
    ))
    # Gemini's highest thinking level is high (max is mapped/refused), and
    # Gemini caches prompts on its own: no Claude cache_control marks.
    self.assertEqual(got["EFFORT"], "high")
    self.assertFalse(got["CACHE_MARK"])

  def test_claude_5_5_defaults(self):
    got = probe(clean_env(
        MODEL_NAME="claude-opus-5-5",
        OPENAI_BASE_URL="http://127.0.0.1:18084/v1",
        OPENAI_API_KEY="x",
    ))
    self.assertEqual(got["EFFORT"], "max")
    self.assertTrue(got["CACHE_MARK"])


class ServerStartupTest(unittest.TestCase):
  """serve.py listens on 0.0.0.0:$PORT and speaks WebSocket quickly."""

  def test_binds_all_interfaces_and_accepts_websocket(self):
    import websockets

    port = free_port()
    env = clean_env(
        MODEL_NAME="gemini-4-neon",
        OPENAI_BASE_URL="http://127.0.0.1:9/v1",
        OPENAI_API_KEY="not-a-real-key",
        REASONING_EFFORT="high",
        MAX_OUTPUT_TOKENS="65536",
        COMPACT_AT_TOKENS="200000",
        PORT=str(port),
    )
    start = time.time()
    proc = subprocess.Popen(
        [sys.executable, SERVE],
        cwd=ROOT,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )
    try:
      deadline = start + 60
      up = False
      while time.time() < deadline:
        if proc.poll() is not None:
          self.fail("serve.py exited early:\n" + (proc.stderr.read() or "")[-3000:])
        try:
          with socket.create_connection(("127.0.0.1", port), 0.2):
            up = True
            break
        except OSError:
          time.sleep(0.05)
      self.assertTrue(up, "serve.py did not bind $PORT within 60 s")
      elapsed = time.time() - start
      self.assertLess(elapsed, 60.0)
      # Binding is on 0.0.0.0, not only on loopback (the evaluator connects
      # from outside the container).
      tcp = "/proc/net/tcp"
      if os.path.exists(tcp):
        with open(tcp, encoding="utf-8") as f:
          lines = f.read().splitlines()[1:]
        listens = {
            line.split()[1]
            for line in lines
            if len(line.split()) > 3 and line.split()[3] == "0A"
        }
        self.assertIn(f"00000000:{port:04X}", listens)

      # A real WebSocket handshake: the evaluator opens one connection per
      # task. An invalid first message is answered per the protocol.
      async def hello():
        async with websockets.connect(
            f"ws://127.0.0.1:{port}", open_timeout=10
        ) as ws:
          await ws.send(json.dumps({"type": "not-a-task"}))
          return json.loads(await asyncio.wait_for(ws.recv(), 10))

      reply = asyncio.run(hello())
      self.assertEqual(reply.get("type"), "error")
      self.assertIn("task", reply.get("message", ""))
      print(f"\n  serve.py bound 0.0.0.0:{port} and accepted a WebSocket in"
            f" {elapsed:.2f} s")
    finally:
      proc.terminate()
      try:
        proc.wait(timeout=5)
      except subprocess.TimeoutExpired:
        proc.kill()


if __name__ == "__main__":
  unittest.main(verbosity=2)