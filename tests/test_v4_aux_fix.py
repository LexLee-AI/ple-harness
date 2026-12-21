#!/usr/bin/env python3
"""Tests for the v4 aux-call fixes (2026-12-19 paired-run post-mortem).

Covers:
  * reasoning_effort="none" is sent with every aux call, with a 400 fallback
    that drops the parameter (an endpoint that refuses it still works);
  * a 429 on an aux call is retried with back-off instead of failing the layer;
  * an empty-content reply (finish=length: reasoning ate max_tokens) is
    surfaced in the harness log with finish/raw_len/completion/reasoning;
  * LEDGER/AUDIT token caps default to 6000;
  * v4_gate skips without calling the auditor when the ledger is empty;
  * insert_memo_block(tag="re-inserted") restores a Direct answers block that
    a worker rewrite dropped (idempotent when the block is already there).
"""
import asyncio
import json
import os
import pathlib
import sys
import tempfile
import threading
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import openai
import serve
from test_v4_rubric import FakeSession, make_reply


def _stub_gateway(script):
  """Starts a stub OpenAI-compatible HTTP server.

  `script` is either a callable (body, call_index) -> (status, payload) or
  a list of such callables (the last entry repeats).  Returns (srv, bodies).
  """
  from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

  bodies = []

  class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
      pass

    def do_POST(self):
      n = int(self.headers.get("Content-Length") or 0)
      body = json.loads(self.rfile.read(n) or b"{}")
      idx = len(bodies)
      bodies.append(body)
      if callable(script):
        fn = script
      else:
        fn = script[min(idx, len(script) - 1)]
      status, payload = fn(body, idx)
      data = json.dumps(payload).encode()
      self.send_response(status)
      self.send_header("Content-Type", "application/json")
      self.send_header("Content-Length", str(len(data)))
      self.end_headers()
      try:
        self.wfile.write(data)
      except OSError:     # client already gave up (timeout test)
        pass

  srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
  threading.Thread(target=srv.serve_forever, daemon=True).start()
  return srv, bodies


def _ok(content, finish="stop", completion=7, reasoning=0):
  return (200, {
      "id": "c1", "object": "chat.completion", "created": 0,
      "model": "m",
      "choices": [{"index": 0, "finish_reason": finish, "message": {
          "role": "assistant", "content": content}}],
      "usage": {"prompt_tokens": 11, "completion_tokens": completion,
                "total_tokens": 11 + completion,
                "completion_tokens_details": {
                    "reasoning_tokens": reasoning}},
  })


def _with_gateway(script, go):
  srv, bodies = _stub_gateway(script)
  old_client = serve.client
  serve.client = openai.AsyncOpenAI(
      base_url=f"http://127.0.0.1:{srv.server_address[1]}/v1",
      api_key="sk-test", max_retries=0, timeout=30)
  try:
    return go(bodies)
  finally:
    serve.client = old_client
    srv.shutdown()


def test_aux_defaults_and_contract():
  assert serve.LEDGER_MAX_TOKENS == 8000, serve.LEDGER_MAX_TOKENS
  assert serve.AUDIT_MAX_TOKENS == 6000, serve.AUDIT_MAX_TOKENS
  assert "does not exist yet" in serve.DIRECT_ANSWERS_CONTRACT
  # lead 14:50Z a) two generic rules in the contract; b) ledger cap 16
  assert serve.LEDGER_MAX_ITEMS == 16, serve.LEDGER_MAX_ITEMS
  assert "Carry out any check the record leaves undone" in serve.DIRECT_ANSWERS_CONTRACT
  assert ("A verified / approved disposition needs every component closed"
          in serve.DIRECT_ANSWERS_CONTRACT)
  assert "5 to 16 items" in serve.EXTRACT_LEDGER_SYSTEM
  print("  aux defaults / contract ok")


def test_aux_sends_reasoning_effort_none_and_falls_back():
  tmp = tempfile.mkdtemp(prefix="ple_v4_auxfix_")
  box = {}

  def script(body, idx):
    if idx == 0:
      return (400, {"error": {
          "message": "Unknown parameter: 'reasoning_effort'.",
          "type": "invalid_request_error"}})
    return _ok("{\"items\": []}")

  async def go(bodies):
    sess = FakeSession(tmp, "x")
    agent = serve.Agent(sess)
    text, usage = await agent.aux_complete(
        [{"role": "system", "content": "s"},
         {"role": "user", "content": "u"}], 120, 20)
    box["bodies"] = list(bodies)
    return agent, text, usage

  agent, text, usage = _with_gateway(
      script, lambda bodies: asyncio.run(go(bodies)))
  assert json.loads(text) == {"items": []}, text
  assert usage is not None and usage.completion_tokens == 7
  # first request carried reasoning_effort="none"; the 400 fallback dropped it
  b0, b1 = box["bodies"][0], box["bodies"][1]
  assert b0.get("reasoning_effort") == "none", b0
  assert "reasoning_effort" not in b1, b1
  assert b1.get("max_tokens") == 120, b1
  print("  aux reasoning_effort fallback ok")


def test_aux_allowed_openai_params_through_proxy():
  """The in-job LiteLLM proxy drops reasoning_effort (drop_params:true,
  openai/ backend does not list it) unless the request body also carries
  allowed_openai_params; a direct endpoint may reject that key with 400 and
  the fallback must then drop only extra_body and keep reasoning_effort."""
  tmp = tempfile.mkdtemp(prefix="ple_v4_auxfix_")
  box = {}

  async def go(bodies):
    sess = FakeSession(tmp, "x")
    agent = serve.Agent(sess)
    text, _ = await agent.aux_complete(
        [{"role": "user", "content": "u"}], 120, 20)
    box["ok_body"] = bodies[0]
    return text

  _with_gateway(lambda b, i: _ok("{\"ok\": 1}"),
                lambda bodies: asyncio.run(go(bodies)))
  b = box["ok_body"]
  assert b.get("reasoning_effort") == "none", b
  assert b.get("allowed_openai_params") == ["reasoning_effort"], b

  def script(body, idx):
    if idx == 0:
      return (400, {"error": {
          "message": "Unrecognized request argument supplied: allowed_openai_params",
          "type": "invalid_request_error"}})
    return _ok("{\"ok\": 2}")

  async def go2(bodies):
    sess = FakeSession(tmp, "y")
    agent = serve.Agent(sess)
    text, _ = await agent.aux_complete(
        [{"role": "user", "content": "u"}], 120, 20)
    box["fb"] = list(bodies)
    return text

  text = _with_gateway(script, lambda bodies: asyncio.run(go2(bodies)))
  assert json.loads(text) == {"ok": 2}, text
  c0, c1 = box["fb"][0], box["fb"][1]
  assert c0.get("allowed_openai_params") == ["reasoning_effort"], c0
  assert "allowed_openai_params" not in c1, c1
  assert c1.get("reasoning_effort") == "none", c1
  print("  aux allowed_openai_params escape hatch ok")


def test_aux_generic_400_drops_extra_body_once():
  """Official Gemini gateway: generic 400 that names neither key -> drop
  extra_body once (keeping reasoning_effort) and retry; env switch can turn
  the generic fallback off (targeted fallbacks above still apply)."""
  tmp = tempfile.mkdtemp(prefix="ple_v4_auxfix_")
  box = {}

  def script(body, idx):
    if idx == 0:
      return (400, {"error": {
          "message": "Invalid JSON payload received. Request contains an "
                     "invalid argument.",
          "type": "invalid_request_error"}})
    return _ok("{\"ok\": 3}")

  async def go(bodies):
    sess = FakeSession(tmp, "x")
    agent = serve.Agent(sess)
    text, _ = await agent.aux_complete(
        [{"role": "user", "content": "u"}], 120, 20)
    box["bodies"] = list(bodies)
    return text

  text = _with_gateway(script, lambda bodies: asyncio.run(go(bodies)))
  assert json.loads(text) == {"ok": 3}, text
  assert len(box["bodies"]) == 2, box["bodies"]
  b0, b1 = box["bodies"]
  assert b0.get("allowed_openai_params") == ["reasoning_effort"], b0
  assert b0.get("reasoning_effort") == "none", b0
  assert "allowed_openai_params" not in b1, b1
  assert b1.get("reasoning_effort") == "none", b1
  assert b1.get("max_tokens") == 120, b1

  # env-gated off: generic 400 surfaces immediately after one call
  old_flag = serve.AUX_DROP_EXTRA_BODY_ON_400
  serve.AUX_DROP_EXTRA_BODY_ON_400 = False
  box2 = {}

  def always_generic(body, idx):
    return (400, {"error": {
        "message": "Invalid JSON payload received. Request contains an "
                   "invalid argument.",
        "type": "invalid_request_error"}})

  async def go_off(bodies):
    sess = FakeSession(tmp, "y")
    agent = serve.Agent(sess)
    try:
      await agent.aux_complete(
          [{"role": "user", "content": "u"}], 120, 20)
      return "ok"
    except Exception as exc:  # noqa: BLE001
      box2["exc"] = exc
      return "err"

  try:
    kind = _with_gateway(always_generic,
                         lambda bodies: asyncio.run(go_off(bodies)))
  finally:
    serve.AUX_DROP_EXTRA_BODY_ON_400 = old_flag
    box2["calls"] = None
  assert kind == "err" and isinstance(box2["exc"], openai.BadRequestError), box2
  print("  aux generic 400 extra_body fallback ok")


def test_aux_reasoning_effort_body_and_meta():
  tmp = tempfile.mkdtemp(prefix="ple_v4_auxfix_")
  box = {}

  def script(body, idx):
    return _ok("{\"ok\": 1}")

  async def go(bodies):
    sess = FakeSession(tmp, "x")
    agent = serve.Agent(sess)
    text, usage = await agent.aux_complete(
        [{"role": "system", "content": "s"},
         {"role": "user", "content": "u"}], 120, 20)
    box["agent"] = agent
    box["text"] = text
    box["bodies"] = bodies
    return text, usage

  _with_gateway(script, lambda bodies: asyncio.run(go(bodies)))
  body = box["bodies"][0]
  assert body.get("reasoning_effort") == "none", body
  assert body.get("max_tokens") == 120, body
  assert box["agent"].aux_last["finish"] == "stop"
  assert box["agent"].aux_last["raw_len"] == len(box["text"])
  assert "finish=stop" in box["agent"].aux_meta()
  print("  aux reasoning_effort body / aux_meta ok")


def test_aux_429_retried():
  tmp = tempfile.mkdtemp(prefix="ple_v4_auxfix_")
  old_waits = serve.AUX_RETRY_WAITS
  serve.AUX_RETRY_WAITS = (0.01, 0.01)
  box = {}

  def script(body, idx):
    if idx < 2:
      return (429, {"error": {"message": "Too Many Requests",
                              "type": "throttling_error"}})
    return _ok("{\"ok\": 2}")

  async def go(bodies):
    sess = FakeSession(tmp, "x")
    agent = serve.Agent(sess)
    out = await agent.aux_complete(
        [{"role": "system", "content": "s"},
         {"role": "user", "content": "u"}], 120, 20)
    box["calls"] = len(bodies)
    return out

  try:
    text, _ = _with_gateway(script, lambda bodies: asyncio.run(go(bodies)))
  finally:
    serve.AUX_RETRY_WAITS = old_waits
  assert json.loads(text) == {"ok": 2}, text
  assert box["calls"] == 3, box
  print("  aux 429 retry ok")


def test_empty_content_is_logged_and_fallback_used():
  tmp = tempfile.mkdtemp(prefix="ple_v4_auxfix_")
  inst = "State the acceptance basis for the slab compaction."
  old_state = serve.STATE_DIR
  serve.STATE_DIR = os.path.join(tmp, "ple_state")

  def script(body, idx):
    # reasoning ate the whole max_tokens budget -> content empty
    return _ok("", finish="length", completion=2400, reasoning=2400)

  async def go(bodies):
    sess = FakeSession(tmp, inst)
    agent = serve.Agent(sess)
    agent.messages = [{"role": "user", "content": inst}]
    led = await agent.extract_ledger()
    return agent, led, sess

  try:
    agent, led, sess = _with_gateway(script, lambda b: asyncio.run(go(b)))
  finally:
    serve.STATE_DIR = old_state
  assert led and led.get("source") == "code", led
  logs = "\n".join(sess.logs)
  assert "extraction returned empty content" in logs, logs
  assert "finish=length" in logs and "raw_len=0" in logs, logs
  assert "reasoning=2400" in logs, logs
  assert "ledger_fallback" in logs, logs
  print("  empty content logged + fallback ok")


def test_v4_gate_no_ledger_skips_audit():
  tmp = tempfile.mkdtemp(prefix="ple_v4_auxfix_")
  old_state = serve.STATE_DIR
  serve.STATE_DIR = os.path.join(tmp, "ple_state")
  calls = {"aux": 0}

  async def fake_aux(self, messages, max_tokens, timeout_sec, model=None):
    calls["aux"] += 1
    return "{}", None

  async def go():
    sess = FakeSession(tmp, "State the acceptance basis.")
    agent = serve.Agent(sess)
    orig = serve.Agent.aux_complete
    serve.Agent.aux_complete = fake_aux
    try:
      out = await agent.v4_gate()
    finally:
      serve.Agent.aux_complete = orig
    return out, sess

  try:
    out, sess = asyncio.run(go())
  finally:
    serve.STATE_DIR = old_state
  assert out == "skip", out
  assert calls["aux"] == 0, calls
  assert any("no ledger" in s for s in sess.logs), sess.logs
  print("  v4_gate no-ledger skip ok")


def test_memo_block_reinserted_after_rewrite():
  tmp = tempfile.mkdtemp(prefix="ple_v4_auxfix_")
  outdir = os.path.join(tmp, "output")
  os.makedirs(outdir, exist_ok=True)
  memo = os.path.join(outdir, "memo.md")
  inst = f"Write a verification memo to `{memo}`. State the acceptance basis."
  pathlib.Path(memo).write_text("# Verification memo\n\nBody text.\n")
  state = os.path.join(tmp, "ple_state")
  os.makedirs(state, exist_ok=True)
  pathlib.Path(state, "direct_answers.md").write_text(
      "# Direct answers\n"
      "A1: The slab meets acceptance. | Basis: R-1 3.2 | Confidence: high\n"
  )
  old_state = serve.STATE_DIR
  serve.STATE_DIR = state

  async def go():
    sess = FakeSession(tmp, inst)
    agent = serve.Agent(sess)
    agent.ledger = {"items": [{"id": "A1"}]}
    agent.bits |= serve.BIT_LEDGER
    r1 = await agent.insert_memo_block()
    r2 = await agent.insert_memo_block()             # idempotent: no-op
    # the worker rewrites the memo after a verifier FAIL -> block is gone
    pathlib.Path(memo).write_text("# Verification memo\n\nRewritten body.\n")
    r3 = await agent.insert_memo_block(tag="re-inserted")
    text = pathlib.Path(memo).read_text()
    return r1, r2, r3, text, sess

  try:
    r1, r2, r3, text, sess = asyncio.run(go())
  finally:
    serve.STATE_DIR = old_state
  assert r1 is True and r2 is False and r3 is True, (r1, r2, r3)
  assert "## Direct answers" in text and text.index("## Direct answers") < text.index("Rewritten body.")
  logs = "\n".join(sess.logs)
  assert "inserted after the title" in logs, logs
  assert "re-inserted after the title" in logs, logs
  print("  memo block re-insert ok")


def test_aux_retry_policy_and_timeout_retry():
  # defaults: <=3 retries, 10s / 30s waits
  assert serve.AUX_MAX_RETRIES == 3, serve.AUX_MAX_RETRIES
  assert serve.AUX_RETRY_WAITS == (10.0, 30.0, 30.0), serve.AUX_RETRY_WAITS
  # 429 always -> 3 retries (4 calls) then the RateLimitError surfaces
  tmp = tempfile.mkdtemp(prefix="ple_v4_auxfix_")
  old_waits = serve.AUX_RETRY_WAITS
  serve.AUX_RETRY_WAITS = (0.01, 0.01, 0.01)
  box = {}

  def always_429(body, idx):
    return (429, {"error": {"message": "Too Many Requests",
                            "type": "throttling_error"}})

  async def go_429(bodies):
    sess = FakeSession(tmp, "x")
    agent = serve.Agent(sess)
    try:
      await agent.aux_complete(
          [{"role": "system", "content": "s"},
           {"role": "user", "content": "u"}], 120, 30)
      return "ok", sess
    except Exception as exc:  # noqa: BLE001
      box["exc"] = exc
      return "err", sess

  try:
    kind, sess = _with_gateway(always_429, lambda b: asyncio.run(go_429(b)))
  finally:
    serve.AUX_RETRY_WAITS = old_waits
  assert kind == "err" and isinstance(box["exc"], openai.RateLimitError), box
  logs = [x for x in sess.logs if "retry" in x]
  assert len(logs) == 3 and "retry 3/3" in logs[-1], logs
  # budget guard: with the real 10s wait, a 8s budget cannot retry at all
  box2 = {}

  async def go_budget(bodies):
    sess = FakeSession(tmp, "x")
    agent = serve.Agent(sess)
    try:
      await agent.aux_complete(
          [{"role": "system", "content": "s"},
           {"role": "user", "content": "u"}], 120, 8.0)
      return "ok", sess, len(bodies)
    except Exception as exc:  # noqa: BLE001
      box2["exc"] = exc
      return "err", sess, len(bodies)

  kind, sess, calls = _with_gateway(always_429, lambda b: asyncio.run(go_budget(b)))
  assert kind == "err" and isinstance(box2["exc"], openai.RateLimitError), box2
  assert calls == 1, calls
  assert not [x for x in sess.logs if "retry" in x]
  # a timeout is retried too (no budget left here: one call, TimeoutError)
  def slow(body, idx):
    time.sleep(1.5)
    return _ok("{}")

  box3 = {}

  async def go_slow(bodies):
    sess = FakeSession(tmp, "x")
    sess.time_left = lambda: None      # no 5.0s floor: budget = 1.2s exactly
    agent = serve.Agent(sess)
    try:
      await agent.aux_complete(
          [{"role": "system", "content": "s"},
           {"role": "user", "content": "u"}], 120, 1.2)
      return "ok", sess, len(bodies)
    except Exception as exc:  # noqa: BLE001
      box3["exc"] = exc
      return "err", sess, len(bodies)

  kind, sess, calls = _with_gateway(slow, lambda b: asyncio.run(go_slow(b)))
  assert kind == "err" and isinstance(
      box3["exc"], (asyncio.TimeoutError, TimeoutError)), box3
  assert calls == 1, calls
  print("  aux retry policy / timeout ok")


def test_finish_reinserts_memo_block():
  tmp = tempfile.mkdtemp(prefix="ple_v4_auxfix_fin_")
  outdir = os.path.join(tmp, "output")
  os.makedirs(outdir, exist_ok=True)
  memo = os.path.join(outdir, "memo.md")
  inst = f"Write a verification memo to `{memo}`. State the acceptance basis."
  state = os.path.join(tmp, "ple_state")
  os.makedirs(state, exist_ok=True)
  pathlib.Path(state, "direct_answers.md").write_text(
      "# Direct answers\n"
      "A1: The slab meets acceptance. | Basis: R-1 3.2 | Confidence: high\n"
  )
  # the worker rewrote the memo after the block was inserted -> block gone
  pathlib.Path(memo).write_text(
      "# Verification memo\n\nRewritten body without the block.\n")
  old_state = serve.STATE_DIR
  serve.STATE_DIR = state

  async def go():
    sess = FakeSession(tmp, inst)
    agent = serve.Agent(sess)
    agent.ledger = {"items": [{"id": "A1"}]}
    agent.bits |= serve.BIT_LEDGER
    agent._da_cache = {"ok": True}

    async def fake_complete(self, tool_choice="auto", reserve=None, head=None):
      return make_reply("Final summary of the memo.")

    orig = serve.Agent.complete
    serve.Agent.complete = fake_complete
    try:
      out = await agent.finish("Time is almost up.")
    finally:
      serve.Agent.complete = orig
    return out, sess

  try:
    out, sess = asyncio.run(go())
  finally:
    serve.STATE_DIR = old_state
  text = pathlib.Path(memo).read_text()
  assert "## Direct answers" in text, text[:300]
  assert text.index("## Direct answers") < text.index("Rewritten body")
  assert "re-inserted after the title" in "\n".join(sess.logs), sess.logs
  assert out == "Final summary of the memo.", out
  print("  finish() memo re-insert ok")


def test_zip_deliverable_text_for_audit_and_m3():
  """A zip-only deliverable (checks-style task) gives the auditor and M3 the
  memo inside the archive instead of "no text deliverable" / final_message."""
  import zipfile
  tmp = tempfile.mkdtemp(prefix="ple_v4_zip_")
  outdir = os.path.join(tmp, "output")
  os.makedirs(outdir, exist_ok=True)
  state = os.path.join(tmp, "ple_state")
  os.makedirs(state, exist_ok=True)
  zpath = os.path.join(outdir, "submission.zip")

  def write_zip(basis: str) -> None:
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
      z.writestr("lateral_schedule.xlsx", b"PK\x03\x04 not really a workbook")
      z.writestr("notes.csv", "item,value\nA,1\n")
      z.writestr("diaphragm_plan.dxf",
                 "0\nSECTION\n2\nENTITIES\n" + "x" * 500)
      z.writestr("design_basis.md", basis)

  inst = ("Write `output/submission.zip` containing design_basis.md, the "
          "drawing and the schedule.")
  bad_basis = ("# Design basis\n\nTable 4-1 (115 mph) conflicts with "
               "Section 4.2 (120 mph); we adopt 120 mph.\n")
  good_basis = ("# Design basis\n\nTable 4-1 (115 mph) and Section 4.2 "
                "(120 mph) conflict; the 2026 as-built survey governs and "
                "supersedes Table 4-1, so 120 mph is adopted.\n")
  items = [{"id": "A7", "kind": "conflict",
            "text": "Table 4-1 gives 115 mph, Section 4.2 gives 120 mph",
            "check": "", "hint": ""}]
  old_state = serve.STATE_DIR
  serve.STATE_DIR = state
  write_zip(bad_basis)

  async def go():
    sess = FakeSession(tmp, inst)              # final_message stays empty
    agent = serve.Agent(sess)
    agent.deliverables = serve.parse_deliverables(inst)
    agent.ledger = {"items": items}
    text, used = await agent.collect_audit_text(include_da=False)
    d_bad, info_bad = await agent.hc_conflict_check()
    write_zip(good_basis)
    agent2 = serve.Agent(sess)
    agent2.deliverables = agent.deliverables
    agent2.ledger = {"items": items}
    d_good, info_good = await agent2.hc_conflict_check()
    return text, used, d_bad, info_bad, d_good, info_good, sess

  try:
    text, used, d_bad, info_bad, d_good, info_good, sess = asyncio.run(go())
  finally:
    serve.STATE_DIR = old_state
  assert used and used[0].endswith("submission.zip"), used
  assert "--- design_basis.md ---" in text, text[:300]
  assert "Table 4-1" in text
  # memo-like members come before the other text members; binary members skipped
  assert text.index("design_basis.md") < text.index("notes.csv"), text[:400]
  assert "ENTITIES" not in text
  # M3 read the zip memo (not the empty final message): the bad memo is flagged
  assert any(x.startswith("CF_NO_GOVERNING") for x in d_bad), d_bad
  assert info_bad.get("changed") is True, info_bad
  # ... and the resolved memo passes
  assert d_good == [], d_good
  assert info_good.get("changed") is True, info_good
  print("  zip deliverable text for audit + M3 ok")


def main():
  tests = [
      test_aux_defaults_and_contract,
      test_aux_sends_reasoning_effort_none_and_falls_back,
      test_aux_allowed_openai_params_through_proxy,
      test_aux_generic_400_drops_extra_body_once,
      test_aux_reasoning_effort_body_and_meta,
      test_aux_429_retried,
      test_empty_content_is_logged_and_fallback_used,
      test_v4_gate_no_ledger_skips_audit,
      test_memo_block_reinserted_after_rewrite,
      test_aux_retry_policy_and_timeout_retry,
      test_finish_reinserts_memo_block,
      test_zip_deliverable_text_for_audit_and_m3,
  ]
  for t in tests:
    print(t.__name__)
    t()
  print("all v4 aux-fix tests passed")


if __name__ == "__main__":
  main()