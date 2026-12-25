"""P1-42: hard-cap finish must use the same bounded cap-finish nudge path.

Evidence: AE offset 17829146598 (data-hall-mep-routing-offset) hit the
12,000,000 prompt hard cap at 12,009,243 tokens, skipped four fatal bounces
with "hard cap active", and returned a 246-byte plan-only final message
("I need to fix the GlobalId assignment...") with 0 cap nudges.  The real
trajectory excerpt lives in tests/fixtures/p1_42_ae_offset_trajectory_excerpt.json.

These tests cover:
  - the real offset 246B final message is recognised as plan-only;
  - hard-cap + plan-only is nudged at least once inside the bounded budget;
  - hard-cap + real final is accepted untouched;
  - normal soft cap-finish path does not regress;
  - state (hardchecks.json) and session.log record hard_cap_active, nudge
    count and digest changed/unchanged/missing;
  - both hard-cap run-loop exits call finish_cap_with_nudge and continue on a
    nudge (end-to-end fake session, no network).
"""
import asyncio
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import types

os.environ.setdefault("MODEL_NAME", "deepseek-ai/DeepSeek-V3.2")
os.environ.setdefault("MODEL_BASE_URL", "https://example.invalid/v1")
os.environ.setdefault("MODEL_API_KEY", "dummy")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import serve  # noqa: E402

FIXTURE = os.path.join(
    ROOT, "tests", "fixtures", "p1_42_ae_offset_trajectory_excerpt.json")
SNAP_A = {"files": {"output/solution.py": {"sha256": "a" * 64, "size": 10}}}
SNAP_B = {"files": {"output/solution.py": {"sha256": "b" * 64, "size": 11}}}


def _fixture():
    with open(FIXTURE, encoding="utf-8") as fh:
        return json.load(fh)


def _agent(summary, snap=None, left=600, trigger="", cap=0):
    """Synthetic Agent for finish_cap_with_nudge; keeps real save_hc_state."""
    a = serve.Agent.__new__(serve.Agent)
    a.messages = []
    a.finish_margin = 60
    a.conv_cap = cap
    a.conv_rounds = cap
    a.conv_trigger = ""
    a.conv_hard_trigger = trigger
    a.convergence = bool(trigger)
    a.hc_round = 0
    a.hc_pass = False
    a.verify_fails = 0
    a.cum_prompt_tokens = 0
    a.cum_completion_tokens = 0
    a.hc_last = {}
    a.hc_log = []
    a.hc_defer_repair = False
    a.hc_defer_digest = ""
    a.hc_defer_waiting_model = False
    a._incomplete_final_nudges = 0
    a._cap_finish_nudges = 0
    a._cap_finish_digest = ""
    a.bits = 0
    a.ledger = None
    a._da_cache = {}
    a.hc_snapshot = snap
    a.hc_probe = None
    logs, calls, state = [], [], {}

    async def log(msg):
        logs.append(msg)

    async def write_state(name, text):
        state[name] = json.loads(text)

    async def ensure_deliverable(_text):
        pass

    async def complete(tool_choice=None, reserve=0, head=""):
        calls.append(tool_choice)
        return types.SimpleNamespace(text=summary)

    a.session = types.SimpleNamespace(
        time_left=lambda: left, log=log, final_message="")
    a.write_state = write_state
    a.ensure_deliverable = ensure_deliverable
    a.complete = complete
    a.state_line = lambda: "[state] bits=deliverable"
    return a, logs, calls, state


class _FakeSession:
    """Minimal in-process session for Agent.run() integration tests."""

    def __init__(self, workdir, instruction, seconds=3600):
        self.workdir = workdir
        self.instruction = instruction
        self.limits = {"exec_timeout_sec": 600}
        self.mcp_servers = []
        self.final_message = ""
        self.logs = []
        self.usage_calls = []
        self.seconds = seconds

    def time_left(self):
        return self.seconds

    async def log(self, text):
        self.logs.append(text)

    async def usage(self, *args):
        self.usage_calls.append(args)

    async def exec(self, command, timeout_sec=120):
        p = subprocess.run(
            ["bash", "-c", command], cwd=self.workdir, capture_output=True,
            text=True, timeout=timeout_sec)
        return {"exit_code": p.returncode, "output": p.stdout + p.stderr,
                "truncated": False, "timed_out": False}

    async def read_file(self, path):
        return pathlib.Path(path).read_bytes()

    async def write_file(self, path, data, append=False):
        p = pathlib.Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(data, str):
            data = data.encode()
        with open(p, "ab" if append else "wb") as fh:
            fh.write(data)
        return p.stat().st_size


def _reply(text="", calls=None):
    r = serve.Reply()
    r.text = text
    r.finish = "tool_calls" if calls else "stop"
    for i, (name, args) in enumerate(calls or []):
        r.calls[i] = {"id": "c%d" % i, "name": name,
                      "arguments": json.dumps(args),
                      "extra": {}, "function_extra": {}}
    return r


def test_fixture_offset_trajectory_and_plan_only_detector():
    fx = _fixture()
    assert fx["source"].startswith("AE 51731172787 / offset 17829146598")
    assert fx["requests"] == 371
    assert fx["final_message_bytes"] == 246
    assert len(fx["final_message"].encode("utf-8")) == 246
    assert fx["hard_cap_prompt_tokens"] == 12000000
    assert fx["convergence_on_prompt_tokens"] == 12009243
    assert fx["fatal_bounce_skipped_prompt_tokens"] == [
        12536267, 13084465, 13637677, 13822937]
    assert len(fx["fatal_bounce_skipped_lines"]) == 4
    assert "convergence ON (hard cap prompt tokens 12009243 >= 12000000)" in \
        fx["convergence_on_lines"][0]
    assert fx["observed_cap_finish_nudge_count"] == 0

    a = serve.Agent.__new__(serve.Agent)
    frag = a.incomplete_final_candidate(fx["final_message"])
    assert frag, "AE offset 246B plan-only final must be detected"
    assert frag.startswith("I need to fix the GlobalId assignment"), frag
    assert a.incomplete_final_candidate(
        "Delivered output/solution.py; all checks rc=0.") == ""
    assert a.incomplete_final_candidate(
        "Let me know if you need anything else.") == ""
    assert serve.CAP_FINISH_NUDGES >= 1


def test_hardcap_plan_only_nudges_at_least_once_and_records_probe():
    fx = _fixture()
    for trigger in ("prompt", "cost", "guard"):
        a, logs, calls, state = _agent(
            fx["final_message"], snap=dict(SNAP_A), trigger=trigger, cap=0)
        text, nudged = asyncio.run(
            a.finish_cap_with_nudge("Hard cap reached; delivering the current state."))
        assert nudged is True, trigger
        assert text == fx["final_message"]
        assert a._cap_finish_nudges == 1, (trigger, a._cap_finish_nudges)
        assert calls == ["none"], (trigger, calls)
        assert [m["role"] for m in a.messages] == [
            "user", "assistant", "user"], (trigger, a.messages)
        assert any("[harness gate]" in m["content"] for m in a.messages), a.messages
        assert "directly modify the deliverable" in a.messages[-1]["content"]
        assert a.conv_rounds == 0, a.conv_rounds
        assert any(
            "cap-finish probe hard_cap_active=1" in x
            and "plan_only=1" in x and "nudges=1" in x
            and "digest_changed=baseline" in x and "outcome=nudge_1" in x
            for x in logs), (trigger, logs)
        st = state["hardchecks.json"]
        assert st["hard_cap_active"] is True, (trigger, st)
        assert st["cap_finish_nudges"] == 1, (trigger, st)
        assert st["cap_finish_plan_only"] is True, st
        assert st["cap_finish"]["hard_cap_active"] is True, st["cap_finish"]
        assert st["cap_finish"]["nudges"] == 1, st["cap_finish"]
        assert st["cap_finish"]["digest_changed_label"] == "baseline", st["cap_finish"]
        assert st["cap_finish"]["outcome"] == "nudge_1", st["cap_finish"]
        assert st["cap_finish_digest_prev"] == a._cap_finish_digest, st


def test_hardcap_real_final_accepted_without_nudge_but_recorded():
    a, logs, calls, state = _agent(
        "Delivered output/solution.py; all checks rc=0.",
        snap=dict(SNAP_A), trigger="prompt", cap=0)
    text, nudged = asyncio.run(
        a.finish_cap_with_nudge("Hard cap reached; delivering the current state."))
    assert nudged is False and text.startswith("Delivered")
    assert a._cap_finish_nudges == 0 and calls == ["none"]
    assert not any("[harness gate]" in m["content"] for m in a.messages)
    assert any(
        "cap-finish probe hard_cap_active=1" in x
        and "plan_only=0" in x and "nudges=0" in x
        and "outcome=accepted_summary" in x
        for x in logs), logs
    st = state["hardchecks.json"]
    assert st["hard_cap_active"] is True, st
    assert st["cap_finish_nudges"] == 0, st
    assert st["cap_finish"]["plan_only"] is False, st["cap_finish"]
    assert st["cap_finish"]["outcome"] == "accepted_summary", st["cap_finish"]


def test_hardcap_bounded_second_nudge_digest_gate_and_edit_record():
    plan = _fixture()["final_message"]
    # unchanged digest after nudge #1 -> exactly one extra nudge (2 total), bounded.
    a, logs, calls, state = _agent(
        plan, snap=dict(SNAP_A), trigger="prompt", cap=0)
    assert asyncio.run(a.finish_cap_with_nudge("hard cap"))[1] is True
    assert a._cap_finish_nudges == 1
    assert asyncio.run(a.finish_cap_with_nudge("hard cap"))[1] is True
    assert a._cap_finish_nudges == 2
    assert a._cap_finish_probe["digest_changed"] is False, a._cap_finish_probe
    assert a._cap_finish_probe["digest_changed_label"] == "unchanged"
    assert a._cap_finish_probe["outcome"] == "nudge_2_digest_unchanged"
    assert any("hard_cap_active=1" in x and "nudges=2" in x
               and "digest_changed=unchanged" in x for x in logs), logs
    assert asyncio.run(a.finish_cap_with_nudge("hard cap"))[1] is False
    assert a._cap_finish_nudges == 2 and calls == ["none", "none", "none"]
    assert a._cap_finish_probe["outcome"] == "stop_budget_exhausted"
    assert a._cap_finish_probe["plan_only_final_accepted"] is True, a._cap_finish_probe
    assert any("nudges=2, max=2" in x and "hard_cap_active=1" in x
               and "plan_only_final_accepted=1" in x for x in logs), logs

    # P1-47: changed digest after nudge #1 must NOT accept a still plan-only
    # final; exactly one extra bounded nudge is given, then acceptance is
    # explicit (never silent).
    b, blogs, bcalls, bstate = _agent(
        plan, snap=dict(SNAP_A), trigger="prompt", cap=0)
    assert asyncio.run(b.finish_cap_with_nudge("hard cap"))[1] is True
    b.hc_snapshot = dict(SNAP_B)
    assert asyncio.run(b.finish_cap_with_nudge("hard cap"))[1] is True
    assert b._cap_finish_nudges == 2 and bcalls == ["none", "none"]
    assert b._cap_finish_probe["digest_changed"] is True, b._cap_finish_probe
    assert b._cap_finish_probe["digest_changed_label"] == "changed"
    assert b._cap_finish_probe["outcome"] == "nudge_2_digest_changed"
    assert b._cap_finish_probe["plan_only_final_accepted"] is False
    assert any("hard_cap_active=1" in x and "nudges=2" in x
               and "digest_changed=changed" in x
               and "outcome=nudge_2_digest_changed" in x for x in blogs), blogs
    assert asyncio.run(b.finish_cap_with_nudge("hard cap"))[1] is False
    assert b._cap_finish_nudges == 2 and bcalls == ["none", "none", "none"]
    assert b._cap_finish_probe["outcome"] == "stop_budget_exhausted"
    assert b._cap_finish_probe["plan_only_final_accepted"] is True
    assert bstate["hardchecks.json"]["cap_finish_plan_only_accepted"] is True
    assert bstate["hardchecks.json"]["plan_only_final_accepted"] is True
    assert bstate["hardchecks.json"]["plan_only_final_accepted_probe"]["source"] == (
        "cap_finish_budget_exhausted")
    assert any("plan_only_final_accepted=1 source=cap_finish_budget_exhausted"
               in x for x in blogs), blogs

    # real summary after recovery edit still records digest changed=true.
    c, clogs, _ccalls, cstate = _agent(
        plan, snap=dict(SNAP_A), trigger="prompt", cap=0)
    assert asyncio.run(c.finish_cap_with_nudge("hard cap"))[1] is True
    c.complete = lambda tool_choice=None, reserve=0, head="": _async_val(
        types.SimpleNamespace(text="Delivered output/solution.py; fixed."))
    c.hc_snapshot = dict(SNAP_B)
    assert asyncio.run(c.finish_cap_with_nudge("hard cap"))[1] is False
    assert c._cap_finish_nudges == 1
    assert c._cap_finish_probe["outcome"] == "accepted_summary"
    assert c._cap_finish_probe["digest_changed"] is True, c._cap_finish_probe
    assert c._cap_finish_probe["digest_changed_label"] == "changed"
    st = cstate["hardchecks.json"]
    assert st["cap_finish_digest_changed"] is True, st
    assert any("plan_only=0" in x and "digest_changed=changed" in x
               for x in clogs), clogs


async def _async_val(value):
    return value


def test_normal_soft_cap_finish_path_not_regressed():
    plan = _fixture()["final_message"]
    a, logs, calls, state = _agent(
        plan, snap=dict(SNAP_A), trigger="", cap=30)
    assert asyncio.run(a.finish_cap_with_nudge("soft cap"))[1] is True
    assert a._cap_finish_nudges == 1 and a.conv_rounds == 29
    assert a._cap_finish_hard_cap_active is False
    assert any("cap-finish probe hard_cap_active=0" in x
               and "outcome=nudge_1" in x for x in logs), logs
    st = state["hardchecks.json"]
    assert st["hard_cap_active"] is False and st["cap_finish_nudges"] == 1, st
    # digest-unchanged second nudge then budget exhausted, same as P1-34/39.
    assert asyncio.run(a.finish_cap_with_nudge("soft cap"))[1] is True
    assert a._cap_finish_nudges == 2 and a.conv_rounds == 29
    assert asyncio.run(a.finish_cap_with_nudge("soft cap"))[1] is False
    assert a._cap_finish_nudges == 2 and len(calls) == 3

    b, blogs, bcalls, bstate = _agent(
        "Delivered output/solution.py; all checks rc=0.",
        snap=dict(SNAP_A), trigger="", cap=30)
    text, nudged = asyncio.run(b.finish_cap_with_nudge("soft cap"))
    assert text.startswith("Delivered") and nudged is False
    assert b._cap_finish_nudges == 0 and bcalls == ["none"]
    assert bstate["hardchecks.json"]["hard_cap_active"] is False
    assert any("hard_cap_active=0" in x and "plan_only=0" in x
               for x in blogs), blogs


def _run_integration(plan_always):
    """Drive Agent.run() through the prompt-hard-cap cap0 exit path."""
    plan = _fixture()["final_message"]
    real = "Delivered output/solution.py; the generator and model are verified."
    old = (serve.STATE_DIR, serve.HARDCHECK_ENABLED, serve.HC_ROUNDS,
           serve.HC_HARD_CONVERGE_MAX_ROUNDS, serve.HC_HARD_PROMPT_TOKENS)
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "output"))
        open(os.path.join(td, "output", "solution.py"), "w").write(
            "print('hello')\n")
        sess = _FakeSession(
            td, "Write deliverables to `output/solution.py`. Keep it factual.")
        serve.STATE_DIR = os.path.join(td, "state")
        os.makedirs(serve.STATE_DIR, exist_ok=True)
        serve.HARDCHECK_ENABLED = True
        serve.HC_ROUNDS = 1
        serve.HC_HARD_CONVERGE_MAX_ROUNDS = 0
        serve.HC_HARD_PROMPT_TOKENS = 12000000
        try:
            ag = serve.Agent(sess)
            ag.rubric_layer = False
            ag.cum_prompt_tokens = serve.HC_HARD_PROMPT_TOKENS
            ag.cum_completion_tokens = 0
            ag.hc_round = 1
            ag.hc_snapshot = dict(SNAP_A)
            ag.hc_probe = None
            counts = {"none": 0, "auto": 0}

            async def complete(tool_choice=None, reserve=0, head=""):
                if tool_choice == "none":
                    counts["none"] += 1
                    if plan_always or counts["none"] == 1:
                        return _reply(plan)
                    return _reply(real)
                counts["auto"] += 1
                return _reply("", [("bash", {"command": "true"})])

            ag.complete = complete

            async def wrap_up(**kw):
                return False

            ag.wrap_up_gates = wrap_up
            result = asyncio.run(ag.run())
            with open(os.path.join(serve.STATE_DIR, "hardchecks.json"),
                      encoding="utf-8") as fh:
                state = json.load(fh)
            return result, counts, ag._cap_finish_nudges, state, sess.logs
        finally:
            (serve.STATE_DIR, serve.HARDCHECK_ENABLED, serve.HC_ROUNDS,
             serve.HC_HARD_CONVERGE_MAX_ROUNDS, serve.HC_HARD_PROMPT_TOKENS) = old


def test_run_loop_hardcap_plan_only_then_real_final():
    result, counts, nudges, state, logs = _run_integration(plan_always=False)
    assert result.startswith("Delivered output/solution.py"), result
    assert counts == {"none": 2, "auto": 1}, counts
    assert nudges == 1, nudges
    assert any("convergence ON (hard cap prompt tokens 12000000 >= 12000000)" in x
               for x in logs), logs
    assert any("cap-finish probe hard_cap_active=1" in x
               and "plan_only=1" in x and "nudges=1" in x for x in logs), logs
    assert state["hard_cap_active"] is True, state
    assert state["cap_finish_nudges"] == 1, state
    assert state["cap_finish"]["outcome"] == "accepted_summary", state["cap_finish"]
    assert state["cap_finish_digest_changed"] is False, state


def test_run_loop_hardcap_plan_only_bounded_to_two_nudges():
    result, counts, nudges, state, logs = _run_integration(plan_always=True)
    assert result.startswith("I need to fix the GlobalId assignment"), result
    assert counts == {"none": 3, "auto": 2}, counts
    assert nudges == 2, nudges
    assert any("nudges=2, max=2" in x and "hard_cap_active=1" in x
               for x in logs), logs
    assert state["cap_finish_nudges"] == 2, state
    assert state["cap_finish"]["outcome"] == "stop_budget_exhausted", state["cap_finish"]
    # P1-47: accepting the still-plan-only final is explicitly audited.
    assert state["cap_finish"]["plan_only_final_accepted"] is True, state["cap_finish"]
    assert state["cap_finish_plan_only_accepted"] is True, state
    assert state["plan_only_final_accepted"] is True, state
    assert state["plan_only_final_accepted_probe"]["source"] == (
        "cap_finish_budget_exhausted"), state["plan_only_final_accepted_probe"]
    assert any("plan_only_final_accepted=1" in x for x in logs), logs


def main():
    test_fixture_offset_trajectory_and_plan_only_detector()
    test_hardcap_plan_only_nudges_at_least_once_and_records_probe()
    test_hardcap_real_final_accepted_without_nudge_but_recorded()
    test_hardcap_bounded_second_nudge_digest_gate_and_edit_record()
    test_normal_soft_cap_finish_path_not_regressed()
    test_run_loop_hardcap_plan_only_then_real_final()
    test_run_loop_hardcap_plan_only_bounded_to_two_nudges()
    print("ok")


if __name__ == "__main__":
    main()