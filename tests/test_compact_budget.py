"""Pins the token budget in submission.yaml and serve.py's compaction trigger.

The dev run serves Gemma 4 through `llama-server -c 262144`. A prompt plus the
requested output must fit inside that window, or llama.cpp answers 400
(`request (N tokens) exceeds the available context size (262144 tokens)`) and
the round is wasted:

    COMPACT_AT_TOKENS + MAX_OUTPUT_TOKENS + CONTEXT_MARGIN <= 262144

With 200000 + 65536 + 1024 = 266560 this fails by 4416 tokens, which is what
`tests/ctx400_smoke.py` reproduces. This test keeps the entry honest: it reads
the numbers from `submission.yaml` and checks `Agent.compact_at()` against the
windows we actually run on (262144 locally, 1048576 for Gemini 4).

Run: python tests/test_compact_budget.py
"""

import importlib.util
import os
import pathlib
import re
import sys
import types

ROOT = pathlib.Path(__file__).resolve().parents[1]
DEV_WINDOW = 262144  # llama-server -c in artifacts_plan/stage2/kaggle_gemma4_server.sh
GEMINI_WINDOW = 1048576


def load_serve(**env):
  """Imports serve.py with `env` applied first (the module reads it at import)."""
  saved = {k: os.environ.get(k) for k in env}
  os.environ.update(env)
  try:
    spec = importlib.util.spec_from_file_location("serve_budget", ROOT / "serve.py")
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(ROOT))
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module
  finally:
    for key, value in saved.items():
      if value is None:
        os.environ.pop(key, None)
      else:
        os.environ[key] = value


def entry_env():
  """Reads env: from submission.yaml without a YAML dependency."""
  text = (ROOT / "submission.yaml").read_text(encoding="utf-8")
  block = text.split("\nenv:", 1)[1]
  out = {}
  for line in block.splitlines():
    m = re.match(r"\s{2}([A-Z_]+):\s*\"?([^\"\n]+)\"?\s*$", line)
    if m:
      out[m.group(1)] = m.group(2).strip()
  return out


def stub(**attrs):
  obj = types.SimpleNamespace()
  for name in ("compact_at", "room", "output_limit"):
    setattr(obj, name, types.MethodType(getattr(serve.Agent, name), obj))
  base = dict(context_window=0, prompt_tokens=0, max_output=65536,
              output_ceiling=65536)
  base.update(attrs)
  for key, value in base.items():
    setattr(obj, key, value)
  return obj


env = entry_env()
serve = load_serve(**{k: v for k, v in env.items()
                      if k in ("MAX_OUTPUT_TOKENS", "COMPACT_AT_TOKENS",
                               "REASONING_EFFORT")})


def test_entry_fits_the_dev_window():
  compact = int(env["COMPACT_AT_TOKENS"])
  output = int(env["MAX_OUTPUT_TOKENS"])
  budget = compact + output + serve.CONTEXT_MARGIN
  assert budget <= DEV_WINDOW, (
      f"COMPACT_AT_TOKENS {compact} + MAX_OUTPUT_TOKENS {output}"
      f" + {serve.CONTEXT_MARGIN} = {budget} > {DEV_WINDOW}")
  print(f"     budget {compact}+{output}+{serve.CONTEXT_MARGIN} = {budget}"
        f" <= {DEV_WINDOW} (headroom {DEV_WINDOW - budget})")


def test_compact_at_with_known_dev_window():
  agent = stub(context_window=DEV_WINDOW)
  assert agent.compact_at() == int(env["COMPACT_AT_TOKENS"]), agent.compact_at()
  # The learned window must never let the trigger rise past what fits.
  assert agent.compact_at() + agent.output_ceiling + serve.CONTEXT_MARGIN <= DEV_WINDOW


def test_compact_at_shrinks_for_a_smaller_window():
  agent = stub(context_window=200000)
  assert agent.compact_at() <= 200000 - agent.output_ceiling - serve.CONTEXT_MARGIN
  assert agent.compact_at() >= 200000 // 4  # never below a quarter of the window
  assert agent.output_limit() <= agent.room()


def test_gemini_window_keeps_the_configured_trigger():
  agent = stub(context_window=GEMINI_WINDOW)
  assert agent.compact_at() == int(env["COMPACT_AT_TOKENS"]), agent.compact_at()
  assert agent.output_limit() == int(env["MAX_OUTPUT_TOKENS"])


def test_unknown_window_uses_the_configured_trigger():
  agent = stub(context_window=0)
  assert agent.compact_at() == int(env["COMPACT_AT_TOKENS"])
  assert agent.room() is None
  assert agent.output_limit() == int(env["MAX_OUTPUT_TOKENS"])


if __name__ == "__main__":
  failures = 0
  for name, fn in sorted(globals().items()):
    if name.startswith("test_") and callable(fn):
      try:
        fn()
        print(f"ok   {name}")
      except AssertionError as exc:
        failures += 1
        print(f"FAIL {name}: {exc}")
  print(f"\n{'PASSED' if not failures else f'{failures} FAILED'}")
  sys.exit(1 if failures else 0)