"""P1-53 (part 2): data-center inner verifier timeout must fail closed.

Locks in:
  - time budget exhausted before a verdict -> HC_UNKNOWN timeout, NOT PASS;
  - model-call timeout/OutOfTime is retried a bounded number of times, then
    returns HC_UNKNOWN (not verify_invalid, not PASS);
  - a retry that recovers yields the real verdict (not HC_UNKNOWN);
  - no parsable JSON verdict after the format re-ask -> HC_UNKNOWN, NOT PASS;
  - Agent.run() never takes the normal accepted_final return when every
    verifier round ended HC_UNKNOWN (guard logs and finishes fail-closed).
"""
import asyncio
import pathlib
import sys
import tempfile

import os
os.environ.setdefault("MODEL_NAME", "deepseek-ai/DeepSeek-V3.2")
os.environ.setdefault("MODEL_BASE_URL", "https://example.invalid/v1")
os.environ.setdefault("MODEL_API_KEY", "dummy")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
import serve  # noqa: E402
from test_v4_rubric import FakeSession, make_reply  # noqa: E402


def _tmp_report():
    tmp = tempfile.mkdtemp(prefix="ple_p1_53_vto_")
    pathlib.Path(tmp, "output").mkdir()
    pathlib.Path(tmp, "output/report.md").write_text("the answer is 42")
    return tmp


def _run_verify(sess, fake_complete, *, retries=None, max_steps=None):
    old_complete = serve.Agent.complete
    old_retries = serve.VERIFY_CALL_RETRIES
    old_steps = serve.VERIFY_MAX_STEPS
    try:
        if retries is not None:
            serve.VERIFY_CALL_RETRIES = retries
        if max_steps is not None:
            serve.VERIFY_MAX_STEPS = max_steps
        ag = serve.Agent(sess)
        serve.Agent.complete = fake_complete
        return asyncio.run(ag.verify())
    finally:
        serve.Agent.complete = old_complete
        serve.VERIFY_CALL_RETRIES = old_retries
        serve.VERIFY_MAX_STEPS = old_steps


def test_time_budget_exhausted_is_hc_unknown_timeout_not_pass():
    tmp = _tmp_report()
    sess = FakeSession(tmp, "Save the report to `output/report.md`.", seconds=10)
    called = {"n": 0}

    async def fake_complete(self, tool_choice="auto", reserve=None, head=None):
        called["n"] += 1
        return make_reply(text='{"verdict":"PASS","checked":["x"],"recomputed":["1"]}')

    passed, issues, _detail = _run_verify(sess, fake_complete)
    assert called["n"] == 0, called
    assert passed is False, (passed, issues)
    assert serve.verify_unknown(issues), issues
    assert not serve.verify_invalid(issues), issues
    joined = " ".join(issues)
    assert "HC_UNKNOWN" in joined and "timeout" in joined.lower(), joined
    assert any("verdict = HC_UNKNOWN" in l for l in sess.logs), sess.logs
    assert not any("verdict = PASS" in l for l in sess.logs), sess.logs


def test_call_failure_retries_bounded_then_hc_unknown_not_pass():
    tmp = _tmp_report()
    sess = FakeSession(tmp, "Save the report to `output/report.md`.", seconds=3600)
    calls = {"n": 0}

    async def fake_complete(self, tool_choice="auto", reserve=None, head=None):
        calls["n"] += 1
        raise serve.OutOfTime("deadline")

    passed, issues, _detail = _run_verify(sess, fake_complete, retries=2)
    assert calls["n"] == 2, calls
    assert passed is False, (passed, issues)
    assert serve.verify_unknown(issues), issues
    assert not serve.verify_invalid(issues), issues
    joined = " ".join(issues)
    assert "HC_UNKNOWN" in joined and "timeout" in joined.lower(), joined
    assert "after 2 attempt(s)" in joined, joined
    assert any("retry 2/2" in l for l in sess.logs), sess.logs
    assert any("verdict = HC_UNKNOWN" in l for l in sess.logs), sess.logs
    assert not any("verdict = PASS" in l for l in sess.logs), sess.logs


def test_call_failure_then_retry_recovers_real_verdict():
    tmp = _tmp_report()
    sess = FakeSession(tmp, "Save the report to `output/report.md`.", seconds=3600)
    calls = {"n": 0}

    async def fake_complete(self, tool_choice="auto", reserve=None, head=None):
        calls["n"] += 1
        if calls["n"] == 1:
            raise serve.CutOff("cut")
        return make_reply(text='{"verdict": "FAIL", "issues": ["number wrong"]}')

    passed, issues, _detail = _run_verify(sess, fake_complete, retries=2)
    assert calls["n"] == 2, calls
    assert passed is False and issues == ["number wrong"], (passed, issues)
    assert not serve.verify_unknown(issues), issues
    assert not serve.verify_invalid(issues), issues
    assert any("retry 2/2" in l for l in sess.logs), sess.logs


def test_no_verdict_after_format_retry_is_hc_unknown_not_pass():
    tmp = _tmp_report()
    sess = FakeSession(tmp, "Save the report to `output/report.md`.", seconds=3600)
    calls = {"n": 0}

    async def fake_complete(self, tool_choice="auto", reserve=None, head=None):
        calls["n"] += 1
        return make_reply(text="looks fine to me")

    passed, issues, _detail = _run_verify(sess, fake_complete)
    assert calls["n"] == 2, calls
    assert passed is False, (passed, issues)
    assert serve.verify_unknown(issues), issues
    assert not serve.verify_invalid(issues), issues
    assert "no parsable JSON verdict" in " ".join(issues), issues
    assert any("verdict = HC_UNKNOWN" in l for l in sess.logs), sess.logs
    assert not any("verdict = PASS" in l for l in sess.logs), sess.logs


def test_run_blocks_normal_acceptance_when_verifier_unknown_exhausted():
    old = (serve.STATE_DIR, serve.HARDCHECK_ENABLED, serve.HC_ROUNDS,
           serve.TOKEN_BUDGET)
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "output"))
        with open(os.path.join(td, "output", "solution.py"), "w") as fh:
            fh.write("print('hello')\n")
        serve.STATE_DIR = os.path.join(td, "state")
        os.makedirs(serve.STATE_DIR, exist_ok=True)
        serve.HARDCHECK_ENABLED = False
        serve.HC_ROUNDS = 0
        try:
            sess = FakeSession(
                td, "Write deliverables to `output/solution.py`. Keep it factual.",
                seconds=3600)
            ag = serve.Agent(sess)
            ag.rubric_layer = False
            ag.grading_kind = "checks"
            ag.final_selfcheck_done = True
            ag.verify_rounds = serve.VERIFY_ROUNDS
            ag._verifier_hc_unknown = True
            ag.bits &= ~serve.BIT_VERIFIED

            async def _ok(*_a, **_k):
                return True, ""

            ag.check_deliverables = _ok
            counts = {"auto": 0, "none": 0}

            async def complete(tool_choice=None, reserve=0, head=""):
                if tool_choice == "none":
                    counts["none"] += 1
                    return make_reply(text="Summary: delivered output/solution.py.")
                counts["auto"] += 1
                return make_reply(text="All done; delivered output/solution.py.")

            ag.complete = complete
            result = asyncio.run(ag.run())
            assert result == "Summary: delivered output/solution.py.", result
            assert counts["auto"] == 1 and counts["none"] == 1, counts
            assert any(
                "HC_UNKNOWN timeout/call-failure fail-closed blocks normal acceptance"
                in l for l in sess.logs), sess.logs
            assert not (ag.bits & serve.BIT_VERIFIED), ag.bits
            assert not getattr(ag, "_plan_only_final_accepted", False)
        finally:
            (serve.STATE_DIR, serve.HARDCHECK_ENABLED, serve.HC_ROUNDS,
             serve.TOKEN_BUDGET) = old


def test_early_finish_path_marks_verifier_hc_unknown_blocked():
    """QA B2-1: an early time/cutoff/cap finish after HC_UNKNOWN must record
    verifier_hc_unknown_blocked and never mark a plan-like final as accepted."""
    import json
    old = serve.STATE_DIR
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "output"))
        serve.STATE_DIR = os.path.join(td, "state")
        os.makedirs(serve.STATE_DIR, exist_ok=True)
        try:
            sess = FakeSession(td, "Save the report to `output/report.md`.", seconds=10)
            ag = serve.Agent(sess)
            ag.finish_margin = 60
            ag._verifier_hc_unknown = True
            ag.bits &= ~serve.BIT_VERIFIED
            ag._verifier_hc_unknown_blocked = False
            ag._verifier_hc_unknown_blocked_probe = {}
            ag._plan_only_final_accepted = False
            ag._plan_only_final_accepted_probe = {}

            async def _no_syntax():
                return None

            async def _plan_finish(_why):
                return "Good progress! Let me fix the remaining items."

            ag._latest_python_syntax_error = _no_syntax
            ag.finish = _plan_finish
            out = asyncio.run(ag.finish_with_plan_only_marker(
                "Time is almost up.", "run_finish_time_low"))
            assert out == "Good progress! Let me fix the remaining items.", out
            assert ag._verifier_hc_unknown_blocked is True
            assert (ag._verifier_hc_unknown_blocked_probe.get("outcome")
                    == "verifier_hc_unknown_blocked"), ag._verifier_hc_unknown_blocked_probe
            assert ag._plan_only_final_accepted is False, ag._plan_only_final_accepted_probe
            assert any("verifier_hc_unknown_blocked=1" in l for l in sess.logs), sess.logs
            hp = os.path.join(serve.STATE_DIR, "hardchecks.json")
            with open(hp, encoding="utf-8") as fh:
                st = json.load(fh)
            assert st["verifier_hc_unknown_blocked"] is True, st
            assert st["plan_only_final_accepted"] is False, st
        finally:
            serve.STATE_DIR = old


def test_ifc_stop_skips_plan_only_acceptance_when_verifier_unknown():
    """QA B2 residual: gate_ifc_unresolved_final must not set
    plan_only_final_accepted while verifier HC_UNKNOWN is active."""
    from test_fixes_p1_53_syntax_final_gate import _agent, PLAN
    a = _agent(syntax_text="print('ok')\n")
    a._verifier_hc_unknown = True
    a.bits = 0
    a._ifc_selfstop_nudges = 2
    a.hc_last = {"round": 1, "defects": ["C_IFC_SCHEMA: broken"],
                 "codes": ["C_IFC_SCHEMA"]}
    status = asyncio.run(a.gate_ifc_unresolved_final(PLAN, 600))
    assert status == "stop", (status, a.logs)
    assert getattr(a, "_plan_only_final_accepted", False) is False, a.state
    hc = a.state.get(serve.HC_STATE_FILE) or {}
    assert hc.get("plan_only_final_accepted") is False, hc


def test_finish_cap_ifc_stop_checks_verifier_unknown_first():
    """QA B2 residual: finish_cap_with_nudge must check verifier HC_UNKNOWN
    before returning on ifc_gate == 'stop' and never mark plan-only accepted."""
    from test_fixes_p1_50_ifc_residual_cap_nudge import _agent as _p150_agent
    a = _p150_agent(
        {"files": {"model.ifc": {"ext": ".ifc", "size": 10,
                                 "sha256": "c" * 64}}},
        ["C_IFC_SCHEMA: broken"], trigger="")
    a._verifier_hc_unknown = True
    a.bits = 0
    a._ifc_selfstop_nudges = 2
    a._verifier_hc_unknown_blocked = False
    a._verifier_hc_unknown_blocked_probe = {}
    a._plan_only_final_accepted = False
    text, nudged = asyncio.run(a.finish_cap_with_nudge(
        "Hard cap reached; delivering the current state."))
    assert nudged is False, nudged
    assert a._verifier_hc_unknown_blocked is True, a.logs
    assert (a._verifier_hc_unknown_blocked_probe.get("source")
            == "cap_finish_ifc_stop"), a._verifier_hc_unknown_blocked_probe
    assert a._plan_only_final_accepted is False, a.state
    assert any("verifier_hc_unknown_blocked=1" in l for l in a.logs), a.logs


if __name__ == "__main__":
    for _n, _f in sorted(list(globals().items())):
        if _n.startswith("test_") and callable(_f):
            _f()
    print("P1-53 verifier timeout fail-closed tests OK")
