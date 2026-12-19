"""Gemini thought signatures survive a tool-call round trip (offline).

Gemini 4 models on the OpenAI Chat Completions endpoint attach
`extra_content.google.thought_signature` to each streamed tool-call delta and
require it back on the assistant tool_call when the result is sent (else 400).
serve.py keeps any delta field outside CALL_FIELDS as `extra` on the call and
re-emits it in `Reply.message()`. This pins that behaviour on the real SDK
types, so a refactor that narrows CALL_FIELDS or drops `extra` fails here.

Run: ../.venv/bin/python tests/test_thought_signature.py
"""

import importlib.util
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]


def load_serve():
  # serve.py imports its sibling taskbridge.py; both live at the repo root.
  sys.path.insert(0, str(ROOT))
  spec = importlib.util.spec_from_file_location("serve_sig", ROOT / "serve.py")
  module = importlib.util.module_from_spec(spec)
  sys.modules[spec.name] = module
  spec.loader.exec_module(module)
  return module


serve = load_serve()
SIGNATURE = "SIG-123=="


def chunk(delta, finish=None, index=0):
  return {
      "id": "chatcmpl-1",
      "object": "chat.completion.chunk",
      "created": 1,
      "model": "gemini-4-neon",
      "choices": [{"index": index, "delta": delta, "finish_reason": finish}],
  }


def test_signature_comes_back_on_the_assistant_tool_call():
  from openai.types.chat import ChatCompletionChunk

  first = ChatCompletionChunk.model_validate(chunk({
      "role": "assistant",
      "content": None,
      "tool_calls": [{
          "index": 0,
          "id": "call_1",
          "type": "function",
          "function": {"name": "read_file", "arguments": ""},
          "extra_content": {"google": {"thought_signature": SIGNATURE}},
      }],
  }))
  second = ChatCompletionChunk.model_validate(chunk({
      "tool_calls": [{
          "index": 0,
          "function": {"arguments": "{\"path\": \"a.txt\"}"},
      }],
  }))
  end = ChatCompletionChunk.model_validate(chunk({}, finish="tool_calls"))

  reply = serve.Reply()
  for c in (first, second, end):
    choice = c.choices[0]
    if choice.delta.tool_calls:
      for part in choice.delta.tool_calls:
        reply.add_call(part)
    if choice.finish_reason:
      reply.finish = choice.finish_reason

  msg = reply.message()
  assert reply.finish == "tool_calls"
  calls = msg["tool_calls"]
  assert len(calls) == 1, calls
  call = calls[0]
  assert call["id"] == "call_1" and call["function"]["name"] == "read_file"
  assert json.loads(call["function"]["arguments"]) == {"path": "a.txt"}
  assert call["extra_content"] == {"google": {
      "thought_signature": SIGNATURE}}, call
  # the dict round-trips through JSON as the request body will
  assert json.loads(json.dumps(msg))["tool_calls"][0]["extra_content"][
      "google"]["thought_signature"] == SIGNATURE


def test_signature_on_a_later_delta_is_kept_and_first_wins():
  """A signature sent on a later delta of the same call still lands on it.

  When an endpoint re-sends a different signature later, the first one wins
  (`merged` never overwrites); the call keeps exactly one signature.
  """
  from openai.types.chat import ChatCompletionChunk

  reply = serve.Reply()
  a = ChatCompletionChunk.model_validate(chunk({
      "tool_calls": [{
          "index": 0,
          "id": "call_7",
          "type": "function",
          "function": {"name": "read_file", "arguments": "{"},
      }],
  }))
  b = ChatCompletionChunk.model_validate(chunk({
      "tool_calls": [{
          "index": 0,
          "function": {"arguments": "}"},
          "extra_content": {"google": {"thought_signature": SIGNATURE}},
      }],
  }))
  for c in (a, b):
    for part in c.choices[0].delta.tool_calls:
      reply.add_call(part)
  call = reply.message()["tool_calls"][0]
  assert call["extra_content"] == {"google": {
      "thought_signature": SIGNATURE}}, call
  assert call["function"]["arguments"] == "{}"


def test_signature_only_on_first_delta_is_not_duplicated():
  from openai.types.chat import ChatCompletionChunk

  reply = serve.Reply()
  a = ChatCompletionChunk.model_validate(chunk({
      "tool_calls": [{
          "index": 0,
          "id": "call_9",
          "type": "function",
          "function": {"name": "write_file", "arguments": "{\"x\":"},
          "extra_content": {"google": {"thought_signature": SIGNATURE}},
      }],
  }))
  b = ChatCompletionChunk.model_validate(chunk({
      "tool_calls": [{
          "index": 0,
          "function": {"arguments": " 1}"},
      }],
  }))
  for c in (a, b):
    for part in c.choices[0].delta.tool_calls:
      reply.add_call(part)
  msg = reply.message()
  assert msg["tool_calls"][0]["extra_content"] == {"google": {
      "thought_signature": SIGNATURE}}
  assert json.loads(msg["tool_calls"][0]["function"]["arguments"]) == {"x": 1}


def test_plain_openai_tool_call_has_no_extra_content():
  from openai.types.chat import ChatCompletionChunk

  reply = serve.Reply()
  c = ChatCompletionChunk.model_validate(chunk({
      "tool_calls": [{
          "index": 0,
          "id": "call_2",
          "type": "function",
          "function": {"name": "ls", "arguments": "{}"},
      }],
  }))
  reply.add_call(c.choices[0].delta.tool_calls[0])
  call = reply.message()["tool_calls"][0]
  assert "extra_content" not in call, call


if __name__ == "__main__":
  test_signature_comes_back_on_the_assistant_tool_call()
  print("ok   test_signature_comes_back_on_the_assistant_tool_call")
  test_signature_only_on_first_delta_is_not_duplicated()
  print("ok   test_signature_only_on_first_delta_is_not_duplicated")
  test_signature_on_a_later_delta_is_kept_and_first_wins()
  print("ok   test_signature_on_a_later_delta_is_kept_and_first_wins")
  test_plain_openai_tool_call_has_no_extra_content()
  print("ok   test_plain_openai_tool_call_has_no_extra_content")
  print("\nPASSED")