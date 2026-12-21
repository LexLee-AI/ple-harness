#!/usr/bin/env python3
"""Tests for issue #76: a failed v4 audit attempt must lift the M7 soft-budget
deferral (so the 2.5M prompt / 90 min soft budget can fire even when the
audit call fails, times out, or returns an unparsable reply)."""
import asyncio
import os
import sys
import tempfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                ".."))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import serve
from test_v4_rubric import FakeSession


def test_audit_attempt_lifts_soft_budget_deferral():
  assert serve.HC_BUDGET_LIFT_ON_AUDIT_ATTEMPT is True
  assert serve.HC_BUDGET_DEFER_AUDIT is True
  tmp = tempfile.mkdtemp(prefix="ple_v4_audit_attempt_")
  sess = FakeSession(tmp, "x", seconds=3600)
  ag = serve.Agent(sess)
  assert ag.audit_attempts == 0 and ag.audit_calls == 0

  # prompt soft trigger: deferred until the first audit attempt
  ag.cum_prompt_tokens = serve.HC_BUDGET_PROMPT_TOKENS + 10
  assert ag.hc_budget_reason() == ""
  assert "prompt tokens" in ag.hc_budget_deferred_reason()
  ag.audit_attempts = 1
  assert "prompt tokens" in ag.hc_budget_reason()
  assert ag.hc_budget_deferred_reason() == ""

  # elapsed soft trigger: same lift with a failed attempt (audit_calls still 0)
  ag2 = serve.Agent(sess)
  sess.limits = {"exec_timeout_sec": 600, "agent_timeout_sec": 6000}
  sess.seconds = 600                      # 90 min elapsed
  assert ag2.hc_budget_reason() == ""
  assert "min elapsed" in ag2.hc_budget_deferred_reason()
  ag2.audit_attempts = 1
  assert "min elapsed" in ag2.hc_budget_reason()
  assert ag2.hc_budget_deferred_reason() == ""

  # env switch off: old audit_calls-only gate stays in force
  old_flag = serve.HC_BUDGET_LIFT_ON_AUDIT_ATTEMPT
  try:
    serve.HC_BUDGET_LIFT_ON_AUDIT_ATTEMPT = False
    ag3 = serve.Agent(sess)
    ag3.audit_attempts = 1
    assert ag3.hc_budget_reason() == ""
    assert "min elapsed" in ag3.hc_budget_deferred_reason()
    ag3.audit_calls = 1
    assert "min elapsed" in ag3.hc_budget_reason()
  finally:
    serve.HC_BUDGET_LIFT_ON_AUDIT_ATTEMPT = old_flag
  print("  audit attempt lifts soft-budget deferral ok")


def test_failed_run_audit_increments_attempt_and_lifts_deferral():
  tmp = tempfile.mkdtemp(prefix="ple_v4_audit_attempt_fail_")
  old_state = serve.STATE_DIR
  serve.STATE_DIR = os.path.join(tmp, "ple_state")
  try:
    async def go_call_fail():
      sess = FakeSession(tmp, "State the acceptance basis.")
      ag = serve.Agent(sess)

      async def timeout_aux(self, messages, max_tokens, timeout_sec, model=None):
        raise asyncio.TimeoutError("aux_complete budget exhausted")

      orig = serve.Agent.aux_complete
      serve.Agent.aux_complete = timeout_aux
      try:
        out = await ag.run_audit("deliverable text")
      finally:
        serve.Agent.aux_complete = orig
      return ag, out, sess

    ag, out, sess = asyncio.run(go_call_fail())
    assert out is None, out
    assert ag.audit_attempts == 1, ag.audit_attempts
    assert ag.audit_calls == 0 and ag.audit_pass is False
    assert any(s.startswith("v4 audit: call failed (") for s in sess.logs), sess.logs
    ag.cum_prompt_tokens = serve.HC_BUDGET_PROMPT_TOKENS + 1
    assert "prompt tokens" in ag.hc_budget_reason()
    assert ag.hc_budget_deferred_reason() == ""
    # persisted ledger state carries the attempt count
    ag.ledger = {"items": [{"id": "R1", "text": "x"}]}
    asyncio.run(ag.save_ledger_state())
    import json
    state = json.loads(
        open(os.path.join(serve.STATE_DIR, serve.LEDGER_FILE)).read()
    )["state"]
    assert state["audit_attempts"] == 1 and state["audit_calls"] == 0, state

    async def go_parse_fail():
      sess = FakeSession(tmp, "State the acceptance basis.")
      ag = serve.Agent(sess)

      async def junk_aux(self, messages, max_tokens, timeout_sec, model=None):
        return "not a json object", None

      orig = serve.Agent.aux_complete
      serve.Agent.aux_complete = junk_aux
      try:
        out = await ag.run_audit("deliverable text")
      finally:
        serve.Agent.aux_complete = orig
      return ag, out, sess

    ag2, out2, sess2 = asyncio.run(go_parse_fail())
    assert out2 is None, out2
    assert ag2.audit_attempts == 1 and ag2.audit_calls == 0
    ag2.cum_prompt_tokens = serve.HC_BUDGET_PROMPT_TOKENS + 1
    assert "prompt tokens" in ag2.hc_budget_reason()
  finally:
    serve.STATE_DIR = old_state
  print("  failed run_audit increments audit_attempts ok")


def main():
  tests = [
      test_audit_attempt_lifts_soft_budget_deferral,
      test_failed_run_audit_increments_attempt_and_lifts_deferral,
  ]
  for t in tests:
    print(t.__name__)
    t()
  print("all v4 audit-attempt tests passed")


if __name__ == "__main__":
  main()
