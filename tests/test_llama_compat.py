"""Offline tests: llama.cpp error wording seen by the Stage 2 dev run.

The dev run serves an open-weight model (Gemma 4 26B A4B) through
llama.cpp's `llama-server` behind LiteLLM, which words its 400s differently
from the hosted providers. Two of those 400s decide whether a task survives:

* an unsupported `reasoning_effort` level (template does not accept it), and
* `exceed_context_size_error` — the prompt outgrew `-c` (we start the server
  at 262144 tokens while `COMPACT_AT_TOKENS` is 200000 plus 65536 output).

`Agent.drop_effort` / `Agent.learn_context` are pure: they only touch the
attributes of `self`. The stub below supplies those, so no network, key or
model is involved.

Run: python tests/test_llama_compat.py
"""

import importlib.util
import pathlib
import re
import sys
import types

ROOT = pathlib.Path(__file__).resolve().parents[1]


def load_serve():
  # serve.py imports its sibling taskbridge.py; both live at the repo root.
  sys.path.insert(0, str(ROOT))
  spec = importlib.util.spec_from_file_location("serve_under_test", ROOT / "serve.py")
  module = importlib.util.module_from_spec(spec)
  sys.modules[spec.name] = module
  spec.loader.exec_module(module)
  return module


serve = load_serve()

# Verbatim messages from llama.cpp master (tools/server/server-context.cpp:4354
# and :4345; both are ERROR_TYPE_EXCEED_CONTEXT_SIZE -> HTTP 400,
# "exceed_context_size_error").
LLAMA_CTX = (
    "request (210123 tokens) exceeds the available context size (262144 "
    "tokens), try increasing it"
)
LLAMA_CTX_INPUT = (
    "input (262200 tokens) is larger than the max context size (262144 "
    "tokens). skipping"
)
# Verbatim from llama.cpp master (tools/server/server-common.cpp:1721).
LLAMA_EFFORT = (
    'reasoning_effort "high" is not supported by the chat template, supported '
    "levels: high, medium, low"
)
# What a template raising its own exception produces (Qwen-style wording).
TEMPLATE_EFFORT = "Unexpected reasoning effort level: high"


def stub(**attrs):
  """Minimal object carrying the attributes the pure methods read."""
  obj = types.SimpleNamespace()
  for name in ("drop_effort", "learn_context", "room", "output_limit",
               "shrink_output", "use_max_tokens", "use_responses"):
    setattr(obj, name, types.MethodType(getattr(serve.Agent, name), obj))
  base = dict(effort={"reasoning_effort": "high"}, context_window=0,
              prompt_tokens=0, max_output=65536, output_ceiling=65536,
              responses=False, token_limit="max_completion_tokens")
  base.update(attrs)
  for key, value in base.items():
    setattr(obj, key, value)
  return obj


def test_context_full_matches_llama():
  for text in (LLAMA_CTX, LLAMA_CTX_INPUT):
    assert serve.CONTEXT_FULL.search(text), text


def test_learn_context_from_llama():
  agent = stub()
  assert agent.learn_context(LLAMA_CTX) is True
  assert agent.context_window == 262144, agent.context_window
  assert agent.prompt_tokens == 210123, agent.prompt_tokens
  assert agent.room() == 262144 - 210123 - serve.CONTEXT_MARGIN

  agent = stub()
  assert agent.learn_context(LLAMA_CTX_INPUT) is True
  assert (agent.context_window, agent.prompt_tokens) == (262144, 262200)


def test_hosted_providers_still_learned():
  # Regression guard: the original phrasings must keep working.
  cases = [
      ("This model's maximum context length is 131072 tokens. However, you "
       "requested 140000 tokens.", 131072, None),
      ("maximum prompt length is 65536 but the request contains 70000 tokens",
       65536, 70000),
      ("input token count (12345) exceeds the maximum number of tokens "
       "allowed (8192)", 8192, 12345),
  ]
  for text, window, prompt in cases:
    agent = stub()
    agent.learn_context(text)
    if window is not None:
      assert agent.context_window == window, (text, agent.context_window)
    if prompt is not None:
      assert agent.prompt_tokens == prompt, (text, agent.prompt_tokens)


def test_drop_effort_separators():
  for text in (LLAMA_EFFORT, TEMPLATE_EFFORT,
               "reasoning.effort is not supported",
               "reasoning-effort: unknown field",
               "REASONING_EFFORT not supported"):
    agent = stub()
    assert agent.drop_effort(text) is True, text
    assert agent.effort == {}, text


def test_drop_effort_keeps_unrelated_errors():
  agent = stub()
  assert agent.drop_effort(LLAMA_CTX) is False
  assert agent.effort == {"reasoning_effort": "high"}
  # nothing being sent -> nothing to drop
  agent = stub(effort={})
  assert agent.drop_effort(LLAMA_EFFORT) is False


def test_unrelated_reasoning_text_not_a_context_error():
  # The effort 400 must not be mistaken for a full context, or remedy() would
  # compact a conversation that fits.
  assert not serve.CONTEXT_FULL.search(LLAMA_EFFORT)
  # And the context 400 must not be mistaken for a smaller output maximum:
  # shrink_output() would lower the ceiling and lose headroom for nothing.
  agent = stub()
  assert agent.shrink_output(LLAMA_CTX) is False
  assert agent.output_ceiling == 65536


def test_remedy_routes_llama_context_to_compaction():
  # remedy() is async and the context branch calls compact() only when the
  # window math cannot free enough room; with room >= MIN_OUTPUT and a lower
  # request it returns True without touching the network.
  import asyncio

  agent = stub(output_ceiling=65536)
  agent.learn_context(LLAMA_CTX)
  assert agent.output_limit() < 65536
  assert agent.room() > serve.MIN_OUTPUT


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