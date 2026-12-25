"""P1-47: low-time finish() must not accept a dangling plan sentence.

Evidence: run 51798916989 (head 11b0149, master after P1-45/P1-46) evaluated
three tasks and all three scored 0.000 with plan-only final messages:

  data-center-site-model  148 steps, 5492 s:
    "Now I see the issue. The IfcRELAGGREGATES GUIDs are too short.
     Let me fix them:"  (79 B)
  data-hall-mep-routing  401 steps, 3434 s:
    "Now I can see the issues clearly. The building has no Representation,
     and the spatial structure needs fixing. Let me rewrite the solution.py
     to fix all defects:"  (160 B)
  data-hall-mep-routing-offset  199 steps, 3441 s:
    "The issue is that `ref[0]`, `ref[1]`, `ref[2]` indexing doesn't work on
     IfcDirection entities. I need to pass the direction ratios directly:"
    (140 B)

Their runtimes (3434/3441 s for 3600 s tasks, 5492 s for the longer
data-center task) show they reached the low-time finish() path: run() called
finish("Time is almost up.") directly at left < finish_margin.  finish() asks
the model for a summary with tool_choice='none'; the model answered with a
plan sentence, which was returned verbatim because P1-31/42/43/45 gates only
run on the normal final branch / finish_cap_with_nudge.  P1-47 adds one
bounded last-chance tool-enabled recovery turn for time-up finish replies
whose text is an incomplete_final_candidate, while a real summary or a
second plan-only time-up summary is accepted as before.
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

REAL_FINALS = {
    "data-center-site-model": (
        "Now I see the issue. The IfcRELAGGREGATES GUIDs are too short. "
        "Let me fix them:"
    ),
    "data-hall-mep-routing": (
        "Now I can see the issues clearly. The building has no Representation, "
        "and the spatial structure needs fixing. Let me rewrite the "
        "solution.py to fix all defects:"
    ),
    "data-hall-mep-routing-offset": (
        "The issue is that `ref[0]`, `ref[1]`, `ref[2]` indexing doesn't work "
        "on IfcDirection entities. I need to pass the direction ratios "
        "directly:"
    ),
}
REAL_SUMMARY = (
    "Delivered output/solution.py and output/model.ifc; reran the probe with "
    "rc=0 and all schema checks passed."
)


def _reply(text="", calls=None):
    r = serve.Reply()
    r.text = text
    r.finish = "tool_calls" if calls else "stop"
    for i, (name, args) in enumerate(calls or []):
        r.calls[i] = {"id": "c%d" % i, "name": name,
                      "arguments": json.dumps(args),
                      "extra": {}, "function_extra": {}}
    return r


def _helper_agent(finish_text, left=170.0):
    a = serve.Agent.__new__(serve.Agent)
    a.messages = []
    a.finish_margin = 180.0
    a._timeup_finish_recoveries = 0
    a._timeup_finish_probe = {}
    logs = []

    async def log(msg):
        logs.append(msg)

    async def finish(_why):
        return finish_text

    a.session = types.SimpleNamespace(
        time_left=lambda: left, log=log, final_message="")
    a.finish = finish
    a.logs = logs
    return a


def test_three_real_run517989_finals_are_plan_only_and_recover_once():
    for task, text in REAL_FINALS.items():
        a = _helper_agent(text)
        frag, kind = a._incomplete_final_match(text)
        assert frag and kind == "edit", (task, frag, kind)
        t1, nudged1 = asyncio.run(
            a.finish_timeup_with_recovery("Time is almost up."))
        assert t1 == text and nudged1 is True, task
        assert a._timeup_finish_recoveries == 1
        assert a.finish_margin <= serve.TIMEUP_FINISH_RECOVERY_RESERVE_SEC
        assert len(a.messages) == 2, (task, a.messages)
        assert a.messages[0] == {"role": "assistant", "content": text}
        gate = a.messages[1]["content"]
        assert gate.startswith("[harness gate]")
        assert "plan sentence" in gate and "ONE last-chance recovery window" in gate
        assert a._timeup_finish_probe["outcome"] == "nudge_1"
        assert any("timeup-finish probe plan_only=1 outcome=nudge_1" in x
                   for x in a.logs), a.logs
        # Bounded: a second plan-only time-up summary is accepted, no nudge.
        n_msgs, n_logs = len(a.messages), len(a.logs)
        t2, nudged2 = asyncio.run(
            a.finish_timeup_with_recovery("Time is almost up."))
        assert t2 == text and nudged2 is False, task
        assert a._timeup_finish_recoveries == 1
        assert len(a.messages) == n_msgs and len(a.logs) == n_logs + 1
        assert a._timeup_finish_probe["outcome"] == "stop_budget_exhausted"


def test_low_time_finish_real_summary_not_nudged():
    a = _helper_agent(REAL_SUMMARY)
    text, nudged = asyncio.run(
        a.finish_timeup_with_recovery("Time is almost up."))
    assert text == REAL_SUMMARY and nudged is False
    assert a._timeup_finish_recoveries == 0
    assert a.messages == [] and a.logs == []
    assert a.finish_margin == 180.0


def test_low_time_finish_plan_below_min_window_not_nudged():
    a = _helper_agent(REAL_FINALS["data-center-site-model"], left=25.0)
    text, nudged = asyncio.run(
        a.finish_timeup_with_recovery("Time is almost up."))
    assert text == REAL_FINALS["data-center-site-model"]
    assert nudged is False
    assert a._timeup_finish_recoveries == 0
    assert a.finish_margin == 180.0
    assert a.messages == []
    assert a._timeup_finish_probe["outcome"] == "stop_low_time"
    assert a._timeup_finish_probe["plan_only"] is True
    assert a._timeup_finish_probe["left_sec"] == 25.0


class _FakeSession:
    """Minimal in-process session; time_left drops after startup."""

    def __init__(self, workdir, instruction, first=3600.0, then=150.0):
        self.workdir = workdir
        self.instruction = instruction
        self.limits = {"exec_timeout_sec": 600}
        self.mcp_servers = []
        self.final_message = ""
        self.logs = []
        self.usage_calls = []
        self.first = first
        self.then = then
        self.calls = 0

    def time_left(self):
        self.calls += 1
        return self.first if self.calls == 1 else self.then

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


def _run_low_time(plan_always):
    data_center_plan = REAL_FINALS["data-center-site-model"]
    old = (serve.STATE_DIR, serve.HARDCHECK_ENABLED, serve.HC_ROUNDS,
           serve.TIMEUP_FINISH_RECOVERY, serve.TIMEUP_FINISH_RECOVERY_TURNS)
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "output"))
        open(os.path.join(td, "output", "solution.py"), "w").write(
            "print('old')\n")
        sess = _FakeSession(
            td, "Write deliverables to `output/solution.py`. Keep it factual.",
            first=3600.0, then=150.0)
        serve.STATE_DIR = os.path.join(td, "state")
        os.makedirs(serve.STATE_DIR, exist_ok=True)
        serve.HARDCHECK_ENABLED = False
        serve.HC_ROUNDS = 0
        serve.TIMEUP_FINISH_RECOVERY = True
        serve.TIMEUP_FINISH_RECOVERY_TURNS = 1
        try:
            ag = serve.Agent(sess)
            ag.rubric_layer = False
            counts = {"none": 0, "auto": 0}

            async def complete(tool_choice=None, reserve=0, head=""):
                if tool_choice == "none":
                    counts["none"] += 1
                    if plan_always or counts["none"] == 1:
                        return _reply(data_center_plan)
                    return _reply(REAL_SUMMARY)
                counts["auto"] += 1
                # one short tool turn that carries out the plan, then deadline.
                sess.then = 5.0
                return _reply("", [("write_file", {
                    "path": "output/solution.py",
                    "content": "print('fixed')\n",
                })])

            ag.complete = complete
            result = asyncio.run(ag.run())
            with open(os.path.join(serve.STATE_DIR, "hardchecks.json"),
                      encoding="utf-8") as fh:
                state = json.load(fh)
            return result, counts, ag._timeup_finish_recoveries, state, sess.logs
        finally:
            (serve.STATE_DIR, serve.HARDCHECK_ENABLED, serve.HC_ROUNDS,
             serve.TIMEUP_FINISH_RECOVERY,
             serve.TIMEUP_FINISH_RECOVERY_TURNS) = old


def test_run_loop_low_time_finish_plan_then_recovery_turn_and_real_summary():
    result, counts, rec, state, logs = _run_low_time(plan_always=False)
    assert result == REAL_SUMMARY, result
    assert counts == {"none": 2, "auto": 1}, counts
    assert rec == 1
    assert any("timeup-finish probe plan_only=1 outcome=nudge_1 "
               "recoveries=1/1" in x for x in logs), logs
    assert any("timeup-finish probe plan_only=0 outcome=accepted_summary "
               "recoveries=1/1" in x for x in logs), logs
    assert state["timeup_finish_recoveries"] == 1, state
    assert state["timeup_finish_recovery"]["outcome"] == "accepted_summary"
    assert state["timeup_finish_recovery"]["plan_only"] is False


def test_run_loop_low_time_finish_plan_always_bounded_one_recovery():
    result, counts, rec, state, logs = _run_low_time(plan_always=True)
    assert result == REAL_FINALS["data-center-site-model"], result
    assert counts == {"none": 2, "auto": 1}, counts
    assert rec == 1
    assert any("timeup-finish probe plan_only=1 "
               "outcome=stop_budget_exhausted recoveries=1/1" in x
               for x in logs), logs
    assert state["timeup_finish_recoveries"] == 1, state
    assert state["timeup_finish_recovery"]["outcome"] == "stop_budget_exhausted"
    assert state["timeup_finish_recovery"]["plan_only"] is True


def test_run_loop_low_time_finish_real_summary_no_auto_turn():
    old = serve.TIMEUP_FINISH_RECOVERY
    serve.TIMEUP_FINISH_RECOVERY = True
    try:
        with tempfile.TemporaryDirectory() as td:
            os.makedirs(os.path.join(td, "output"))
            open(os.path.join(td, "output", "solution.py"), "w").write(
                "print('ok')\n")
            sess = _FakeSession(
                td, "Write deliverables to `output/solution.py`.",
                first=3600.0, then=150.0)
            serve.STATE_DIR = os.path.join(td, "state")
            os.makedirs(serve.STATE_DIR, exist_ok=True)
            old_hc = (serve.HARDCHECK_ENABLED, serve.HC_ROUNDS)
            serve.HARDCHECK_ENABLED = False
            serve.HC_ROUNDS = 0
            try:
                ag = serve.Agent(sess)
                ag.rubric_layer = False
                counts = {"none": 0, "auto": 0}

                async def complete(tool_choice=None, reserve=0, head=""):
                    if tool_choice == "none":
                        counts["none"] += 1
                        return _reply(REAL_SUMMARY)
                    counts["auto"] += 1
                    return _reply(REAL_FINALS["data-center-site-model"])

                ag.complete = complete
                result = asyncio.run(ag.run())
                assert result == REAL_SUMMARY, result
                assert counts == {"none": 1, "auto": 0}, counts
                assert ag._timeup_finish_recoveries == 0
            finally:
                serve.HARDCHECK_ENABLED, serve.HC_ROUNDS = old_hc
    finally:
        serve.TIMEUP_FINISH_RECOVERY = old


def main():
    test_three_real_run517989_finals_are_plan_only_and_recover_once()
    test_low_time_finish_real_summary_not_nudged()
    test_low_time_finish_plan_below_min_window_not_nudged()
    test_run_loop_low_time_finish_plan_then_recovery_turn_and_real_summary()
    test_run_loop_low_time_finish_plan_always_bounded_one_recovery()
    test_run_loop_low_time_finish_real_summary_no_auto_turn()
    print("ok")


if __name__ == "__main__":
    main()