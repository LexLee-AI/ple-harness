"""P1-47: plan-only finals must never be accepted silently just because the
deliverable digest changed (or stayed unchanged/missing).

Evidence: run 51798916989 @ 11b0149 — all three tasks ended on a plan-only
final while IFC hard issues / defects were still open:
  - data-center 79B: "Now I see the issue. The IfcRELAGGREGATES GUIDs are too
    short. Let me fix them:" (P1-43 nudge #1 fired, then digest unchanged stop
    accepted the plan);
  - mep 160B: "Now I can see the issues clearly. ... Let me rewrite the
    solution.py to fix all defects:" (hard-cap nudge #1/#2 digest unchanged ->
    accepted plan);
  - offset 140B: "The issue is that ... I need to pass the direction ratios
    directly:" (nudge #1 digest changed -> cap-finish stop_changed accepted
    the 140B plan while solution.py still had a SyntaxError).

P1-47 contract:
  1. After a nudge, a still plan-only final is nudged again while the bounded
     budget remains (IFC_SELFSTOP_NUDGES / cap total 2), regardless of digest
     changed/unchanged/missing; digest change is NOT an acceptance criterion.
  2. When the bounded budget is truly exhausted (or low time / nudge rejected)
     the run ends as before, but records `plan_only_final_accepted=1` in
     session.log, hardchecks.json and hc_log with source/outcome/frag.
  3. Non-plan summaries keep the old P1-43 unchanged-digest stop path.
  4. Ordinary non-IFC tasks and clean finals are untouched.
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

# Verbatim finals from run 51798916989 artifacts (final_message.md).
FINAL_DATACENTER = (
    "Now I see the issue. The IfcRELAGGREGATES GUIDs are too short. "
    "Let me fix them:"
)
FINAL_MEP = (
    "Now I can see the issues clearly. The building has no Representation, "
    "and the spatial structure needs fixing. Let me rewrite the solution.py "
    "to fix all defects:"
)
FINAL_OFFSET = (
    "The issue is that `ref[0]`, `ref[1]`, `ref[2]` indexing doesn't work on "
    "IfcDirection entities. I need to pass the direction ratios directly:"
)


def _snap_unresolved(sha="a" * 64):
    return {"files": {"model.ifc": {
        "base": "model.ifc", "ext": ".ifc", "size": 9431, "sha256": sha,
        "ifc_header_ok": True, "ifc_step_body": True,
        "ifc_has_endsec": True, "ifc_has_end_iso": True,
        "ifc_entities": 125, "ifc_dup_entity_id_n": 6,
        "ifc_guid_bad": 18, "ifc_guid_dup": 12,
        "ifc_object_placement_type_n": 4, "ifc_rel_pset_bad": 3,
        "ifc_spatial_orphans_n": 2, "ifc_buildings": 6,
        "ifc_building_bodies": 6, "ifc_geom_entities": 5, "ifc_eas": 5,
        "ifc_project_units_ok": True, "ifc_length_unit_ok": True,
        "ifs_available": True, "ifs_issues": 52,
    }}}


def _snap_changed(sha="b" * 64):
    snap = _snap_unresolved(sha=sha)
    rec = snap["files"]["model.ifc"]
    rec["size"] = 9432
    rec["ifc_guid_bad"] = 10
    rec["ifs_issues"] = 40
    return snap


def _snap_clean(sha="c" * 64):
    snap = _snap_unresolved(sha=sha)
    rec = snap["files"]["model.ifc"]
    rec.update({"ifc_dup_entity_id_n": 0, "ifc_guid_bad": 0,
                "ifc_guid_dup": 0, "ifc_object_placement_type_n": 0,
                "ifc_rel_pset_bad": 0, "ifc_spatial_orphans_n": 0,
                "ifc_geom_entities": 10, "ifc_eas": 6, "ifs_issues": 0})
    return snap


def _agent(snap, defects=None, left=600, margin=60, trigger=""):
    """Synthetic Agent partial state using the real save/gate/cap methods."""
    a = serve.Agent.__new__(serve.Agent)
    a.messages = []
    a.finish_margin = margin
    a.hc_snapshot = snap
    a.hc_probe = None
    ds = list(defects or [])
    a.hc_last = {"round": 1, "defects": ds,
                 "codes": [d.split(":", 1)[0] for d in ds]}
    a.hc_round = 1
    a.hc_pass = False
    a.hc_log = []
    a.conv_cap = 30
    a.conv_rounds = 0
    a.conv_trigger = "soft"
    a.conv_hard_trigger = trigger
    a.convergence = True
    a.verify_fails = 0
    a.cum_prompt_tokens = 0
    a.cum_completion_tokens = 0
    a.total_tokens = 0
    a.bits = 0
    a.ledger = None
    a._da_cache = {}
    a._ifc_selfstop_nudges = 0
    a._ifc_selfstop_digest = ""
    a._ifc_selfstop_digest_prev = ""
    a._ifc_selfstop_digest_now = ""
    a._ifc_selfstop_digest_changed = None
    a._ifc_selfstop_outcome = ""
    a._ifc_selfstop_issues = []
    a._ifc_selfstop_probe = {}
    a._cap_finish_nudges = 0
    a._cap_finish_digest = ""
    a._cap_finish_digest_prev = ""
    a._cap_finish_digest_now = ""
    a._cap_finish_digest_changed = None
    a._cap_finish_plan_only = False
    a._cap_finish_hard_cap_active = False
    a._cap_finish_probe = {}
    a._plan_only_final_accepted = False
    a._plan_only_final_accepted_probe = {}
    a.deliverables = ["submission/model.ifc"]
    logs, state, calls = [], {}, []

    async def log(msg):
        logs.append(msg)

    async def write_state(name, text):
        state[name] = json.loads(text)

    async def finish(why):
        calls.append("none")
        return a._finish_text

    a.session = types.SimpleNamespace(
        time_left=lambda: left, log=log, final_message="")
    a.write_state = write_state
    a.state_line = lambda: "[state] bits=deliverable"
    a.finish = finish
    a._finish_text = ""
    a.logs = logs
    a.state = state
    a.calls = calls
    return a


def test_run_517989_three_real_plan_only_finals_detected():
    a = serve.Agent.__new__(serve.Agent)
    for label, text in (("data-center", FINAL_DATACENTER),
                        ("mep", FINAL_MEP), ("offset", FINAL_OFFSET)):
        frag = a.incomplete_final_candidate(text)
        assert frag, (label, text)
        assert len(frag) > 10, (label, frag)
    # Conclusion-bearing finals remain non-plan.
    for text in (
        "Fixed all 6 duplicate entity IDs and regenerated GlobalIds; "
        "submission/model.ifc validates with 0 schema issues.",
        "Delivered submission/solution.py; the generator runs with rc=0.",
        "The building now has a Representation and the spatial structure is "
        "complete.",
    ):
        assert a.incomplete_final_candidate(text) == "", text


def test_ifc_plan_only_unchanged_digest_gets_second_nudge_then_explicit_accept():
    a = _agent(_snap_unresolved(), defects=["C_IFC_SCHEMA: bad"])
    assert asyncio.run(a.gate_ifc_unresolved_final(FINAL_DATACENTER, 600)) == "nudge"
    assert a._ifc_selfstop_nudges == 1
    assert len(a.messages) == 1
    d1 = a._ifc_selfstop_digest
    # Same final, unchanged digest: P1-43 used to stop here; P1-47 gives the
    # bounded second nudge instead of accepting the plan.
    assert asyncio.run(a.gate_ifc_unresolved_final(FINAL_DATACENTER, 600)) == "nudge"
    assert a._ifc_selfstop_nudges == 2
    assert len(a.messages) == 2
    assert a._ifc_selfstop_digest == d1
    assert a._ifc_selfstop_probe["outcome"] == "nudge_2_digest_unchanged"
    assert a._ifc_selfstop_probe["digest_changed"] is False
    assert a._ifc_selfstop_probe["digest_changed_label"] == "unchanged"
    assert a._ifc_selfstop_probe["plan_only_final_accepted"] is False
    msg2 = a.messages[-1]["content"]
    assert "IFC self-stop continuation nudge #2/2" in msg2
    assert "FIRST tool call MUST directly edit/write" in msg2
    assert "plan_only_final_accepted=1" in msg2
    assert not any("plan_only_final_accepted=1 source=" in x for x in a.logs)
    st = a.state["hardchecks.json"]
    assert st["plan_only_final_accepted"] is False, st
    assert st["ifc_selfstop_nudges"] == 2, st

    # Third identical plan-only reply: budget exhausted -> stop, but explicit.
    assert asyncio.run(a.gate_ifc_unresolved_final(FINAL_DATACENTER, 600)) == "stop"
    assert len(a.messages) == 2, "no nudge beyond the bounded budget"
    assert a._ifc_selfstop_nudges == 2
    assert a._ifc_selfstop_probe["outcome"] == "stop_budget_exhausted"
    assert a._ifc_selfstop_probe["plan_only_final_accepted"] is True
    assert any(
        "plan_only_final_accepted=1 source=ifc_selfstop_budget_exhausted" in x
        and "Let me fix them:" in x for x in a.logs), a.logs
    st = a.state["hardchecks.json"]
    assert st["plan_only_final_accepted"] is True, st
    assert st["plan_only_final_accepted_probe"]["source"] == (
        "ifc_selfstop_budget_exhausted"), st["plan_only_final_accepted_probe"]
    assert "Let me fix them:" in st["plan_only_final_accepted_probe"]["frag"]
    assert any(x.get("event") == "plan_only_final_accepted"
               for x in st["log"]), st["log"]


def test_ifc_plan_only_changed_digest_also_not_accepted_by_stop_changed():
    # offset 140B final: nudge #1 changed solution.py digest but the new final
    # was still a plan sentence; changed digest must not accept it.
    a = _agent(_snap_unresolved(), defects=["C_IFC_SCHEMA: bad"])
    assert asyncio.run(a.gate_ifc_unresolved_final(FINAL_OFFSET, 600)) == "nudge"
    a.hc_snapshot = _snap_changed()
    assert asyncio.run(a.gate_ifc_unresolved_final(FINAL_OFFSET, 600)) == "nudge"
    assert a._ifc_selfstop_nudges == 2
    assert a._ifc_selfstop_probe["outcome"] == "nudge_2"
    assert a._ifc_selfstop_probe["digest_changed"] is True
    assert a._ifc_selfstop_probe["plan_only_final_accepted"] is False
    assert a._plan_only_final_accepted is False
    # Third: budget exhausted; marker recorded exactly once and in state.
    a._ifc_selfstop_nudges = getattr(a, "_ifc_selfstop_nudges", 2)
    assert asyncio.run(a.gate_ifc_unresolved_final(FINAL_OFFSET, 600)) == "stop"
    assert a._plan_only_final_accepted is True
    assert any("plan_only_final_accepted=1 source=ifc_selfstop_budget_exhausted"
               in x and "I need to pass the direction ratios directly:" in x
               for x in a.logs), a.logs
    st = a.state["hardchecks.json"]
    assert st["plan_only_final_accepted"] is True


def test_nonplan_final_unchanged_digest_still_stops_without_marker():
    summary = "Delivered submission/model.ifc; all checks passed."
    a = _agent(_snap_unresolved(), defects=["C_IFC_SCHEMA: bad"])
    assert asyncio.run(a.gate_ifc_unresolved_final(summary, 600)) == "nudge"
    assert asyncio.run(a.gate_ifc_unresolved_final(summary, 600)) == "stop"
    assert a._ifc_selfstop_probe["outcome"] == "stop_digest_unchanged"
    assert a._ifc_selfstop_probe["plan_only_final_accepted"] is False
    assert a._plan_only_final_accepted is False
    assert not any("plan_only_final_accepted=1" in x for x in a.logs)


def test_clean_ifc_or_non_ifc_plan_final_no_marker():
    # Clean IFC deliverable: accepted as clean, no plan gate, no marker.
    a = _agent(_snap_clean(), defects=[])
    assert asyncio.run(a.gate_ifc_unresolved_final(FINAL_MEP, 600)) == "none"
    assert a._ifc_selfstop_nudges == 0
    assert a._plan_only_final_accepted is False
    assert not any("plan_only_final_accepted" in x for x in a.logs)
    # Non-IFC task: gate is a no-op (generic P1-31 path owns it).
    b = _agent({"files": {"report.docx": {"ext": ".docx", "chars": 1234}}},
               defects=["C_MISSING_JSON_KEY: report missing"])
    b.deliverables = ["output/report.docx"]
    assert asyncio.run(b.gate_ifc_unresolved_final(FINAL_MEP, 600)) == "none"
    assert b._plan_only_final_accepted is False
    assert not b.logs


def test_cap_finish_plan_only_changed_digest_gets_second_nudge_then_marker():
    # Non-IFC task (no unresolved IFC issues): cap-finish path.  Synthetic
    # cap "convergence" with plan-only reply after nudge #1 and changed digest
    # used to return stop_changed and accept the plan (offset run 517989).
    a = _agent({"files": {"output/solution.py": {
        "base": "solution.py", "ext": ".py", "size": 10, "sha256": "a" * 64,
    }}}, defects=[], trigger="prompt")
    a.deliverables = ["output/solution.py"]
    a._finish_text = FINAL_OFFSET
    # nudge #1
    _t, nudged = asyncio.run(a.finish_cap_with_nudge("hard cap"))
    assert nudged is True and a._cap_finish_nudges == 1
    assert a._cap_finish_probe["outcome"] == "nudge_1"
    assert "This is the first of at most two tool-enabled cap recovery turns" in (
        a.messages[-1]["content"]), a.messages[-1]["content"]
    assert "This is your ONLY tool-enabled cap recovery turn" not in (
        a.messages[-1]["content"])
    assert a._plan_only_final_accepted is False
    # digest changed, but reply is STILL plan-only -> bounded nudge #2.
    a.hc_snapshot = {"files": {"output/solution.py": {
        "base": "solution.py", "ext": ".py", "size": 120, "sha256": "b" * 64,
    }}}
    _t, nudged = asyncio.run(a.finish_cap_with_nudge("hard cap"))
    assert nudged is True, (a._cap_finish_probe, a.logs)
    assert a._cap_finish_nudges == 2
    assert a._cap_finish_probe["digest_changed"] is True
    assert a._cap_finish_probe["digest_changed_label"] == "changed"
    assert a._cap_finish_probe["outcome"] == "nudge_2_digest_changed"
    assert a._cap_finish_probe["plan_only_final_accepted"] is False
    msg2 = a.messages[-1]["content"]
    assert "这是额外恢复回合：你的第一个工具调用必须直接 edit/write" in msg2
    assert "STILL a plan-only sentence" in msg2
    assert a._plan_only_final_accepted is False
    # third: bounded budget exhausted -> accepted with explicit marker.
    _t, nudged = asyncio.run(a.finish_cap_with_nudge("hard cap"))
    assert nudged is False
    assert a._cap_finish_nudges == 2 and a.calls == ["none"] * 3
    assert a._cap_finish_probe["outcome"] == "stop_budget_exhausted"
    assert a._cap_finish_probe["plan_only_final_accepted"] is True
    assert a._plan_only_final_accepted is True
    assert any(
        "plan_only_final_accepted=1 source=cap_finish_budget_exhausted" in x
        and "I need to pass the direction ratios directly:" in x
        for x in a.logs), a.logs
    st = a.state["hardchecks.json"]
    assert st["cap_finish"]["plan_only_final_accepted"] is True, st["cap_finish"]
    assert st["cap_finish_plan_only_accepted"] is True, st
    assert st["plan_only_final_accepted"] is True, st
    assert st["plan_only_final_accepted_probe"]["source"] == (
        "cap_finish_budget_exhausted"), st["plan_only_final_accepted_probe"]
    assert st["plan_only_final_accepted_probe"]["frag"] == (
        "I need to pass the direction ratios directly:"), (
            st["plan_only_final_accepted_probe"])
    assert any(x.get("event") == "plan_only_final_accepted"
               for x in st["log"]), st["log"]


def test_cap_finish_plan_only_then_real_summary_no_marker():
    a = _agent({"files": {"output/solution.py": {
        "base": "solution.py", "ext": ".py", "size": 10, "sha256": "a" * 64,
    }}}, defects=[], trigger="prompt")
    a.deliverables = ["output/solution.py"]
    a._finish_text = FINAL_OFFSET
    assert asyncio.run(a.finish_cap_with_nudge("hard cap"))[1] is True
    a.hc_snapshot = {"files": {"output/solution.py": {
        "base": "solution.py", "ext": ".py", "size": 120, "sha256": "b" * 64,
    }}}
    a._finish_text = "Delivered output/solution.py; fixed the direction ratios."
    assert asyncio.run(a.finish_cap_with_nudge("hard cap"))[1] is False
    assert a._cap_finish_nudges == 1
    assert a._cap_finish_probe["outcome"] == "accepted_summary"
    assert a._cap_finish_probe["digest_changed"] is True
    assert a._cap_finish_probe["plan_only_final_accepted"] is False
    assert a._plan_only_final_accepted is False
    st = a.state["hardchecks.json"]
    assert st["plan_only_final_accepted"] is False


def test_cap_finish_low_time_plan_only_records_explicit_marker():
    a = _agent({"files": {"output/solution.py": {
        "base": "solution.py", "ext": ".py", "size": 10, "sha256": "a" * 64,
    }}}, defects=[], left=10, margin=60)
    a.deliverables = ["output/solution.py"]
    a._finish_text = FINAL_MEP
    text, nudged = asyncio.run(a.finish_cap_with_nudge("hard cap"))
    assert text == FINAL_MEP and nudged is False
    assert a._cap_finish_nudges == 0
    assert a._cap_finish_probe["outcome"] == "accepted_low_time"
    assert a._cap_finish_probe["plan_only_final_accepted"] is True
    assert a._plan_only_final_accepted is True
    assert any("plan_only_final_accepted=1 source=cap_finish_low_time" in x
               for x in a.logs), a.logs
    st = a.state["hardchecks.json"]
    assert st["plan_only_final_accepted"] is True
    assert st["plan_only_final_accepted_probe"]["outcome"] == "accepted_low_time"


def test_cap_finish_real_summary_not_marked_plan_only():
    a = _agent({"files": {"output/solution.py": {
        "base": "solution.py", "ext": ".py", "size": 10, "sha256": "a" * 64,
    }}}, defects=[], trigger="prompt")
    a.deliverables = ["output/solution.py"]
    a._finish_text = "Delivered output/solution.py; the generator and model are verified."
    text, nudged = asyncio.run(a.finish_cap_with_nudge("hard cap"))
    assert text.startswith("Delivered") and nudged is False
    assert a._cap_finish_probe["outcome"] == "accepted_summary"
    assert a._cap_finish_probe["plan_only_final_accepted"] is False
    assert a._plan_only_final_accepted is False
    assert not any("plan_only_final_accepted=1" in x for x in a.logs)


REAL_SUMMARY = (
    "Delivered output/solution.py; the generator and IFC model are verified."
)


class _RunSession:
    """Minimal in-process session for Agent.run() early-return tests."""

    def __init__(self, workdir, seconds=3600):
        self.workdir = workdir
        self.instruction = (
            "Write deliverables to `output/solution.py`. Keep it factual.")
        self.limits = {"exec_timeout_sec": 600}
        self.mcp_servers = []
        self.task = None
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


def _run_reply(text="", calls=None):
    r = serve.Reply()
    r.text = text
    r.finish = "tool_calls" if calls else "stop"
    for i, (name, args) in enumerate(calls or []):
        r.calls[i] = {"id": "c%d" % i, "name": name,
                      "arguments": json.dumps(args),
                      "extra": {}, "function_extra": {}}
    return r


async def _ok_deliverable(*_args, **_kwargs):
    return True, ""


def _run_agent_scenario(kind):
    """Drive real Agent.run() through the P1-47 R204 paths.

    kind:
      time_low        loop-top `left < finish_margin` -> finish() plan-only
      out_of_time     complete(auto) raises OutOfTime -> finish() plan-only
      cutoff          complete(auto) raises CutOff -> finish() plan-only
      token_budget    TOKEN_BUDGET exhausted after complete -> finish() plan
      time_low_real   loop-top finish() real summary (no marker negative)
      b2_empty_fallback  plan text saved on a tool-call turn, then empty
                         replies until nudges >= 2 -> fallback return
    """
    old = (serve.STATE_DIR, serve.HARDCHECK_ENABLED, serve.HC_ROUNDS,
           serve.TOKEN_BUDGET)
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "output"))
        with open(os.path.join(td, "output", "solution.py"), "w") as fh:
            fh.write("print('hello')\n")
        sess = _RunSession(td)
        serve.STATE_DIR = os.path.join(td, "state")
        os.makedirs(serve.STATE_DIR, exist_ok=True)
        # Deterministic loop: no IFC/hc/verifier side gates; this test targets
        # the Agent.run() return paths and the plan-only marker they write.
        serve.HARDCHECK_ENABLED = False
        serve.HC_ROUNDS = 1
        if kind == "token_budget":
            serve.TOKEN_BUDGET = 100
        try:
            ag = serve.Agent(sess)
            ag.rubric_layer = False
            ag.grading_kind = "checks"
            ag.final_selfcheck_done = True
            ag.check_deliverables = _ok_deliverable
            if kind == "token_budget":
                ag.total_tokens = 100
            counts = {"auto": 0, "none": 0}

            async def complete(tool_choice=None, reserve=0, head=""):
                if tool_choice == "none":
                    counts["none"] += 1
                    text = (REAL_SUMMARY if kind == "time_low_real"
                            else FINAL_DATACENTER)
                    return _run_reply(text)
                counts["auto"] += 1
                if kind == "out_of_time":
                    raise serve.OutOfTime()
                if kind == "cutoff":
                    raise serve.CutOff()
                if kind in ("time_low", "time_low_real"):
                    sess.seconds = 10
                    return _run_reply("", [("bash", {"command": "true"})])
                if kind == "token_budget":
                    return _run_reply("", [("bash", {"command": "true"})])
                if kind == "b2_empty_fallback":
                    if counts["auto"] == 1:
                        return _run_reply(
                            FINAL_DATACENTER, [("bash", {"command": "true"})])
                    return _run_reply("")
                raise AssertionError(kind)

            ag.complete = complete
            result = asyncio.run(ag.run())
            state = None
            hp = os.path.join(serve.STATE_DIR, "hardchecks.json")
            if os.path.exists(hp):
                with open(hp, encoding="utf-8") as fh:
                    state = json.load(fh)
            return result, counts, ag, state, list(sess.logs)
        finally:
            (serve.STATE_DIR, serve.HARDCHECK_ENABLED, serve.HC_ROUNDS,
             serve.TOKEN_BUDGET) = old


def test_run_finish_plan_only_four_early_return_paths_marked():
    for kind, source in (
        ("time_low", "run_finish_time_low"),
        ("out_of_time", "run_finish_out_of_time"),
        ("cutoff", "run_finish_cutoff"),
        ("token_budget", "run_finish_token_budget"),
    ):
        result, counts, ag, state, logs = _run_agent_scenario(kind)
        assert result == FINAL_DATACENTER, (kind, result)
        assert counts["none"] == 1, (kind, counts)
        assert ag._plan_only_final_accepted is True, kind
        assert ag._plan_only_final_accepted_probe["source"] == source, (
            kind, ag._plan_only_final_accepted_probe)
        assert ag._plan_only_final_accepted_probe["outcome"] == (
            "accepted_finish"), (kind, ag._plan_only_final_accepted_probe)
        assert "Let me fix them:" in (
            ag._plan_only_final_accepted_probe["frag"]), kind
        assert state is not None, (kind, "hardchecks.json must be written")
        assert state["plan_only_final_accepted"] is True, (kind, state)
        assert state["plan_only_final_accepted_probe"]["source"] == source, (
            kind, state["plan_only_final_accepted_probe"])
        assert any(
            f"plan_only_final_accepted=1 source={source} "
            "outcome=accepted_finish" in x and "Let me fix them:" in x
            for x in logs), (kind, logs)
        assert any(x.get("event") == "plan_only_final_accepted"
                   for x in state.get("log", [])), (kind, state.get("log"))


def test_run_finish_real_summary_low_time_not_marked():
    result, counts, ag, state, logs = _run_agent_scenario("time_low_real")
    assert result == REAL_SUMMARY, result
    assert counts == {"auto": 1, "none": 1}, counts
    assert ag._plan_only_final_accepted is False
    assert ag._plan_only_final_accepted_probe == {}
    assert not any("plan_only_final_accepted=1" in x for x in logs), logs
    if state is not None:
        assert state.get("plan_only_final_accepted") is False, state


def test_run_empty_reply_fallback_to_plan_final_message_marked():
    # R204 B2: first auto turn carries plan-only text plus a tool call, so
    # session.final_message holds the plan.  Empty no-tool replies then burn
    # the two nudges; the final branch returns `text or session.final_message`
    # and must mark the fallback plan-only text it actually returns.
    result, counts, ag, state, logs = _run_agent_scenario("b2_empty_fallback")
    assert result == FINAL_DATACENTER, result
    assert counts["auto"] == 4, counts  # 1 tool turn + 3 empty replies
    assert counts["none"] == 0, counts
    assert ag.session.final_message == FINAL_DATACENTER
    assert ag._plan_only_final_accepted is True
    assert ag._plan_only_final_accepted_probe["source"] == "final_gate", (
        ag._plan_only_final_accepted_probe)
    assert ag._plan_only_final_accepted_probe["outcome"] == (
        "accepted_final"), ag._plan_only_final_accepted_probe
    assert "Let me fix them:" in (
        ag._plan_only_final_accepted_probe["frag"]), (
            ag._plan_only_final_accepted_probe)
    assert state is not None, "hardchecks.json must be written"
    assert state["plan_only_final_accepted"] is True, state
    assert state["plan_only_final_accepted_probe"]["source"] == (
        "final_gate"), state["plan_only_final_accepted_probe"]
    assert any(
        "plan_only_final_accepted=1 source=final_gate "
        "outcome=accepted_final" in x and "Let me fix them:" in x
        for x in logs), logs


def test_final_gate_direct_plan_text_still_marked_and_real_not():
    # P1-47 existing final_gate path direct coverage (text non-empty).
    a = _agent(_snap_clean(), defects=[])
    text = FINAL_DATACENTER
    async def run_mark():
        return await a._mark_plan_only_final_if_any(
            text, "final_gate", "accepted_final")
    frag = asyncio.run(run_mark())
    assert frag and "Let me fix them:" in frag
    assert a._plan_only_final_accepted is True
    st = a.state["hardchecks.json"]
    assert st["plan_only_final_accepted"] is True
    assert st["plan_only_final_accepted_probe"]["source"] == "final_gate"
    b = _agent(_snap_clean(), defects=[])
    assert asyncio.run(b._mark_plan_only_final_if_any(
        REAL_SUMMARY, "final_gate", "accepted_final")) == ""
    assert b._plan_only_final_accepted is False
    assert "hardchecks.json" not in b.state


def test_finish_wrapper_fallback_session_final_message_marked():
    # R204 B1: finish() returns `text or session.final_message`; the wrapper
    # must inspect the fallback too when the summary call yields no text.
    a = _agent(_snap_clean(), defects=[])
    a.session.final_message = FINAL_DATACENTER
    a._finish_text = ""
    out = asyncio.run(a.finish_with_plan_only_marker(
        "Time is almost up.", "run_finish_out_of_time"))
    assert out == FINAL_DATACENTER, out
    assert a._plan_only_final_accepted is True
    assert a._plan_only_final_accepted_probe["source"] == (
        "run_finish_out_of_time"), a._plan_only_final_accepted_probe
    assert a._plan_only_final_accepted_probe["outcome"] == "accepted_finish"
    st = a.state["hardchecks.json"]
    assert st["plan_only_final_accepted"] is True
    assert st["plan_only_final_accepted_probe"]["source"] == (
        "run_finish_out_of_time")


FINAL_OFFSET_518105 = (
    "The syntax error is from unbalanced parentheses from earlier edits. "
    "Let me do a clean full rewrite:"
)


def _syntax_error_solution_text():
    """Offset run 51810581644 kit1 solution.py: SyntaxError at line 420."""
    lines = ["x = %d" % i for i in range(1, 420)]
    lines.append(
        "chw_supply_lp = m.create_entity('IfcLocalPlacement', "
        "PlacementRelTo=storey.ObjectPlacement,"
    )
    return "\n".join(lines) + "\n"


def _attach_py_file(a, text):
    a.deliverables = ["output/solution.py", "output/model.ifc"]
    a.session.workdir = "/tmp/p147_fake_workdir"
    a.session.read_file = lambda path: _as_bytes(text)


async def _as_bytes(text):
    return text.encode("utf-8")


def test_offset_518105_syntax_error_line_fed_back_by_ifc_gate():
    a = _agent(_snap_clean(), defects=[])
    _attach_py_file(a, _syntax_error_solution_text())
    assert a.incomplete_final_candidate(FINAL_OFFSET_518105)
    # Snapshot is clean; the SyntaxError alone must still trigger a nudge and
    # carry the exact line/error back to the model.
    assert asyncio.run(
        a.gate_ifc_unresolved_final(FINAL_OFFSET_518105, 600)) == "nudge"
    msg = a.messages[-1]["content"]
    assert "SYNTAX ERROR FIRST" in msg, msg
    assert "line 420" in msg, msg
    assert "SyntaxError: '(' was never closed" in msg, msg
    assert "Do NOT write hardchecks.json" in msg, msg
    assert "FIRST tool call MUST directly edit/write" in msg, msg
    assert "python3 -m py_compile" in msg, msg
    assert "solution_syntax_error=line 420" in a._ifc_selfstop_probe["issues"]
    assert a._ifc_selfstop_probe["outcome"] == "nudge_1"
    assert a._ifc_selfstop_probe["plan_only_final_accepted"] is False
    assert any("solution_syntax_error=line 420" in x for x in a.logs), a.logs


def test_offset_syntax_error_in_generic_and_cap_nudges():
    for cap_attempt in (1, 2):
        a = _agent(_snap_unresolved(), defects=[])
        _attach_py_file(a, _syntax_error_solution_text())
        assert asyncio.run(a.nudge_incomplete_final(
            FINAL_OFFSET_518105, 600, cap_attempt=cap_attempt)) is True
        msg = a.messages[-1]["content"]
        assert "SYNTAX ERROR FIRST" in msg, (cap_attempt, msg)
        assert "line 420" in msg, (cap_attempt, msg)
        assert "SyntaxError: '(' was never closed" in msg, (cap_attempt, msg)
        assert "python3 -m py_compile" in msg, (cap_attempt, msg)
        assert any(
            "[syntax_error SyntaxError: '(' was never closed at "
            "output/solution.py:420]" in x for x in a.logs), (cap_attempt, a.logs)


def test_clean_python_deliverable_no_syntax_block_and_hc_last_fallback():
    b = _agent(_snap_clean(), defects=[])
    _attach_py_file(b, "print('ok')\n")
    assert asyncio.run(
        b.gate_ifc_unresolved_final(FINAL_OFFSET_518105, 600)) == "none"
    assert not b.messages
    c = _agent(_snap_clean(), defects=[])
    c.hc_last = {"defects": [
        "C_SOLUTION_CRASH: `solution.py` 运行失败 rc=1（0.0s）；stderr 末尾:\n"
        "  File \"/app/files/x/output/solution.py\", line 420\n"
        "    chw_supply_lp = m.create_entity('IfcLocalPlacement',\n"
        "SyntaxError: '(' was never closed\n"
    ]}
    info = asyncio.run(c._latest_python_syntax_error())
    assert info and info["line"] == "420", info
    assert info["error"] == "SyntaxError: '(' was never closed", info
    block = c._syntax_error_nudge_block(info)
    assert "line 420" in block and "SYNTAX ERROR FIRST" in block, block


def test_stale_hc_last_does_not_override_clean_python_compile():
    a = _agent(_snap_clean(), defects=[])
    _attach_py_file(a, "print('ok')\n")
    a.hc_last = {"defects": [
        "C_SOLUTION_CRASH: `solution.py` 运行失败 rc=1（0.0s）；stderr 末尾:\n"
        "  File \"/app/files/x/output/solution.py\", line 420\n"
        "    chw_supply_lp = m.create_entity('IfcLocalPlacement',\n"
        "SyntaxError: '(' was never closed\n"
    ]}
    assert asyncio.run(a._latest_python_syntax_error()) is None
    assert asyncio.run(
        a.gate_ifc_unresolved_final(FINAL_OFFSET_518105, 600)) == "none"
    assert not a.messages
    assert "solution_syntax_error=line 420" not in (
        a._ifc_selfstop_probe.get("issues") or [])


def main():
    test_run_517989_three_real_plan_only_finals_detected()
    test_ifc_plan_only_unchanged_digest_gets_second_nudge_then_explicit_accept()
    test_ifc_plan_only_changed_digest_also_not_accepted_by_stop_changed()
    test_nonplan_final_unchanged_digest_still_stops_without_marker()
    test_clean_ifc_or_non_ifc_plan_final_no_marker()
    test_cap_finish_plan_only_changed_digest_gets_second_nudge_then_marker()
    test_cap_finish_plan_only_then_real_summary_no_marker()
    test_cap_finish_low_time_plan_only_records_explicit_marker()
    test_cap_finish_real_summary_not_marked_plan_only()
    test_run_finish_plan_only_four_early_return_paths_marked()
    test_run_finish_real_summary_low_time_not_marked()
    test_run_empty_reply_fallback_to_plan_final_message_marked()
    test_final_gate_direct_plan_text_still_marked_and_real_not()
    test_finish_wrapper_fallback_session_final_message_marked()
    test_offset_518105_syntax_error_line_fed_back_by_ifc_gate()
    test_offset_syntax_error_in_generic_and_cap_nudges()
    test_clean_python_deliverable_no_syntax_block_and_hc_last_fallback()
    test_stale_hc_last_does_not_override_clean_python_compile()
    print("ok")


if __name__ == "__main__":
    main()