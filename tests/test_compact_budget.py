"""Pins serve.py's compaction trigger against the declared model's window.

D-01 declares `google-cloud/gemini-4-neon`: a 1,048,576-token context window
with up to 65,536 output tokens, shared across input, thinking and output
(docs/models.md).  submission.yaml sets MAX_OUTPUT_TOKENS=65536 and
COMPACT_AT_TOKENS=200000.

`COMPACT_AT_TOKENS` is an upper bound.  The old `max(window // 4, ...)` let the
quarter-of-the-window floor override it once a 1M window was learned
(compact_at() returned 262144 instead of 200000), so the entry's 200000 was
silently ignored on the very model it declares.  These tests pin the contract:

  * before the window is known: compact_at() == COMPACT_AT_TOKENS;
  * on the declared 1M window: compact_at() == COMPACT_AT_TOKENS and
    output_limit() == MAX_OUTPUT_TOKENS;
  * on a smaller window: it shrinks so prompt + output fits
    (compact_at + output_ceiling + CONTEXT_MARGIN <= window) and never drops
    below a quarter of that window.

Run: python tests/test_compact_budget.py
"""

import importlib.util
import os
import pathlib
import re
import sys
import types

ROOT = pathlib.Path(__file__).resolve().parents[1]
GEMINI_WINDOW = 1048576  # docs/models.md: Gemini 4 shared context window
LLAMA_WINDOW = 262144  # artifacts_plan/stage2 server: --ctx-size 262144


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

COMPACT = int(env["COMPACT_AT_TOKENS"])
OUTPUT = int(env["MAX_OUTPUT_TOKENS"])


def test_entry_declares_gemini_and_fits_its_window():
  text = (ROOT / "submission.yaml").read_text(encoding="utf-8")
  assert "model_api: google-cloud/gemini-4-neon" in text, "D-01 declared model"
  assert COMPACT == 200000 and OUTPUT == 65536, (COMPACT, OUTPUT)
  budget = COMPACT + OUTPUT + serve.CONTEXT_MARGIN
  assert budget <= GEMINI_WINDOW, f"{budget} > {GEMINI_WINDOW}"
  print(f"     {COMPACT} + {OUTPUT} + {serve.CONTEXT_MARGIN} = {budget}"
        f" <= {GEMINI_WINDOW} (headroom {GEMINI_WINDOW - budget})")


def test_unknown_window_uses_the_configured_trigger():
  agent = stub(context_window=0)
  assert agent.compact_at() == COMPACT, agent.compact_at()
  assert agent.room() is None
  assert agent.output_limit() == OUTPUT


def test_gemini_window_keeps_the_configured_trigger():
  agent = stub(context_window=GEMINI_WINDOW)
  assert agent.compact_at() == COMPACT, agent.compact_at()
  assert agent.output_limit() == OUTPUT, agent.output_limit()
  assert agent.compact_at() + agent.output_ceiling + serve.CONTEXT_MARGIN \
      <= GEMINI_WINDOW


def test_smaller_window_shrinks_but_stays_above_a_quarter():
  agent = stub(context_window=LLAMA_WINDOW)
  assert agent.compact_at() <= LLAMA_WINDOW - OUTPUT - serve.CONTEXT_MARGIN, \
      agent.compact_at()
  assert agent.compact_at() >= LLAMA_WINDOW // 4, agent.compact_at()
  assert agent.compact_at() + agent.output_ceiling + serve.CONTEXT_MARGIN \
      <= LLAMA_WINDOW
  assert agent.output_limit() <= agent.room()


def test_window_smaller_than_output_still_leaves_room():
  agent = stub(context_window=200000)
  assert agent.compact_at() <= 200000 - OUTPUT - serve.CONTEXT_MARGIN
  assert agent.compact_at() >= 200000 // 4
  assert agent.output_limit() <= agent.room()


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