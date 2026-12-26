"""P1-50 part②: non-plan final failure self-narratives must get the same
bounded cap-recovery path when hc_last still has C_SOLUTION_CRASH.

Evidence: Wave1 data-hall-mep-routing-offset ended with a 2,204-byte summary
admitting a "partial/working version", "placement-chain crashes", and
"Critical issue ... prevented final script execution ... terminated before
... fully resolved", while plan_only_final_accepted=0.  This test locks in:
  - unresolved C_SOLUTION_CRASH + explicit incompleteness/blocker cues nudge;
  - normal resolved summaries / crash-only mentions are not nudged;
  - the gate requires C_SOLUTION_CRASH in hc_last;
  - at most one failure-summary nudge reuses _cap_finish_nudges, then an audit marker fires;
  - low-time accepts immediately with a marker and no extra nudge.
"""
import asyncio
import json
import os
import sys
import types

os.environ.setdefault("MODEL_NAME", "deepseek-ai/DeepSeek-V3.2")
os.environ.setdefault("MODEL_BASE_URL", "https://example.invalid/v1")
os.environ.setdefault("MODEL_API_KEY", "dummy")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import serve  # noqa: E402

OFFSET_FINAL = """## Summary

**Deliverables placed on disk:**

- `/app/files/dc_model__hall_seed005_d100__mep_routing/output/solution.py` - Python script (partial/working version)
- `/app/files/dc_model__hall_seed005_d100__mep_routing/output/model.ifc` - IFC4 model file (286 KB)

**Key model results (from runs that succeeded before placement-chain crashes):**

| Element | Count |
|---------|-------|
| IfcColumn (structural) | 16 |
| IfcFurniture/USERDEFINED/"Rack" (cabinets) | 94 |

**Critical issue**: The IfcLocalPlacement parent-child placement chain (`site -> building -> storey`) caused `C_SOLUTION_CRASH` errors that prevented final script execution. The placement parent must be assigned before referencing it in child placements.

**Verification status**: Earlier runs achieved 0 express validation errors and successful IFC output, but the convergence loop terminated before the placement-chain issue was fully resolved.
"""

CRASH_DEFECT = (
    "C_SOLUTION_CRASH: output/solution.py exited 1: "
    "AttributeError: 'IfcBuilding' object has no attribute 'ObjectPlacement' "
    "(placement chain site -> building -> storey; line 412)"
)


def _agent(text=OFFSET_FINAL, defects=None, left=600):
    a = serve.Agent.__new__(serve.Agent)
    a.messages = []
    a.finish_margin = 60
    a.conv_cap = 0
    a.conv_rounds = 0
    a.conv_trigger = ""
    a.conv_hard_trigger = ""
    a.convergence = True
    a.hc_round = 1
    a.hc_pass = False
    a.hc_last = {
        "round": 1,
        "defects": list(defects if defects is not None else [CRASH_DEFECT]),
        "codes": [d.split(":", 1)[0] for d in (
            defects if defects is not None else [CRASH_DEFECT])],
    }
    a.hc_snapshot = {"files": {"output/model.ifc": {
        "ext": ".ifc", "base": "model.ifc", "size": 286000,
        "sha256": "a" * 64, "ifc_header_ok": True,
        "ifc_entities": 100, "ifs_issues": 0,
        "ifc_spatial_orphans_n": 0, "ifc_object_placement_type_n": 0,
    }}}
    a.hc_probe = None
    a.hc_log = []
    a.hc_defer_repair = False
    a.hc_defer_digest = ""
    a.hc_defer_waiting_model = False
    a._incomplete_final_nudges = 0
    a._cap_finish_nudges = 0
    a._cap_finish_digest = ""
    a._plan_only_final_accepted = False
    a._plan_only_final_accepted_probe = {}
    a._failure_summary_final_accepted = False
    a._failure_summary_final_accepted_probe = {}
    a.verify_fails = 0
    a.cum_prompt_tokens = 0
    a.cum_completion_tokens = 0
    a.bits = 0
    a.ledger = None
    a._da_cache = {}
    a.deliverables = ["output/solution.py", "output/model.ifc"]
    logs, calls, state = [], [], {}

    async def log(msg):
        logs.append(msg)

    async def write_state(name, text):
        state[name] = json.loads(text)

    a.session = types.SimpleNamespace(
        time_left=lambda: left, log=log, final_message="")
    a.write_state = write_state
    a.state_line = lambda: "[state] bits=deliverable"
    a._finish_text = text
    a.logs = logs
    a.state = state
    a.calls = calls
    return a


def test_offset_failure_self_narrative_triggers_bounded_nudge():
    a = _agent()
    assert a.failure_self_narrative_candidate(OFFSET_FINAL)
    nudged = asyncio.run(a.nudge_failure_summary_final(OFFSET_FINAL, 600))
    assert nudged is True
    assert a._cap_finish_nudges == 1
    assert a._failure_summary_final_accepted is False
    assert len(a.messages) == 1
    msg = a.messages[-1]["content"]
    assert "FAILURE SELF-NARRATIVE" in msg, msg
    assert "C_SOLUTION_CRASH" in msg, msg
    assert "IfcBuilding" in msg and "line 412" in msg, msg
    assert "FIRST tool call MUST directly edit/write" in msg, msg
    assert "partial/working version" in msg, msg
    assert any("failure summary final nudge #1/1" in x for x in a.logs), a.logs


def test_normal_resolved_summary_not_nudged():
    a = _agent()
    text = (
        "## Final Report\n\n"
        "I fixed the C_SOLUTION_CRASH error in output/solution.py by assigning "
        "parent.ObjectPlacement before the child placements. The generator now "
        "runs cleanly with 0 errors, ifcopenshell reports 0 schema violations, "
        "and all checks pass. Deliverables: output/solution.py and model.ifc."
    )
    assert a.failure_self_narrative_candidate(text) == ""
    assert asyncio.run(a.nudge_failure_summary_final(text, 600)) is False
    assert a.messages == []
    assert a._cap_finish_nudges == 0


def test_crash_mention_without_incompleteness_not_nudged():
    a = _agent()
    text = (
        "## Final Report\n\n"
        "The earlier run hit a C_SOLUTION_CRASH in the placement helper, but "
        "the current output/solution.py has been regenerated and the final "
        "model.ifc is attached for review. All deliverables are in output/."
    )
    assert a.failure_self_narrative_candidate(text) == ""
    assert asyncio.run(a.nudge_failure_summary_final(text, 600)) is False
    assert a.messages == []


def test_requires_c_solution_crash_in_hc_last():
    a = _agent(defects=["C_IFC_SCHEMA: model.ifc has 1 schema violation"])
    assert a.failure_self_narrative_candidate(OFFSET_FINAL) == ""
    assert asyncio.run(a.nudge_failure_summary_final(OFFSET_FINAL, 600)) is False
    assert a.messages == []


def test_bounded_single_nudge_then_audit_marker():
    a = _agent()
    assert asyncio.run(a.nudge_failure_summary_final(OFFSET_FINAL, 600)) is True
    assert a._cap_finish_nudges == 1
    assert asyncio.run(a.nudge_failure_summary_final(OFFSET_FINAL, 600)) is False
    assert a._cap_finish_nudges == 1
    assert a._failure_summary_final_accepted is True
    probe = a._failure_summary_final_accepted_probe
    assert probe["code"] == "C_SOLUTION_CRASH"
    assert probe["outcome"] == "stop_budget_exhausted"
    assert probe["nudges"] == 1
    assert probe["fragment"]
    assert len(a.messages) == 1
    hc = a.state[serve.HC_STATE_FILE]
    assert hc["failure_summary_final_accepted"] is True
    assert hc["failure_summary_final_accepted_probe"]["outcome"] == "stop_budget_exhausted"
    assert any("failure_summary_final_accepted=1" in x for x in a.logs), a.logs

def test_short_failure_self_narrative_not_missed_by_length_gate():
    a = _agent()
    short = "Partial result only: solution.py crashes with AttributeError; not resolved."
    assert len(short) < 80
    frag = a.failure_self_narrative_candidate(short)
    assert frag, short
    assert asyncio.run(a.nudge_failure_summary_final(short, 600)) is True
    assert a._cap_finish_nudges == 1

def test_completed_summary_negatives_not_nudged():
    a = _agent()
    for text in (
        "All checks passed. Let me verify: 5 zones and all deliverables are complete.",
        "All checks passed; solution.py and model.ifc are finalized with 0 errors.",
        "Done: every deliverable is complete and verified; no unresolved issues remain.",
        "All checks passed. issues=0. Deliverables are complete in output/.",
        "已完成全部交付：solution.py 与 model.ifc 均已生成，检查通过。",
    ):
        assert a.failure_self_narrative_candidate(text) == "", text
        assert asyncio.run(a.nudge_failure_summary_final(text, 600)) is False
    assert a.messages == []
    assert a._cap_finish_nudges == 0

def test_finish_cap_with_nudge_gates_offset_failure_summary():
    a = _agent()
    a.conv_hard_trigger = "prompt"
    calls = []
    async def finish(why):
        calls.append(why)
        return OFFSET_FINAL
    a.finish = finish
    text, nudged = asyncio.run(
        a.finish_cap_with_nudge("Hard cap reached; delivering the current state."))
    assert calls == ["Hard cap reached; delivering the current state."]
    assert nudged is True
    assert text == OFFSET_FINAL
    assert a._cap_finish_nudges == 1
    assert a._failure_summary_final_accepted is False
    assert len(a.messages) == 2, a.messages
    assert a.messages[0]["role"] == "assistant"
    assert a.messages[1]["role"] == "user"
    assert "FAILURE SELF-NARRATIVE" in a.messages[1]["content"]
    assert "C_SOLUTION_CRASH" in a.messages[1]["content"]
    assert a._cap_finish_probe["outcome"] == "failure_summary_nudge"

def test_finish_cap_second_call_marks_exhausted_and_shares_counter():
    a = _agent()
    a.conv_hard_trigger = "prompt"
    async def finish(why):
        return OFFSET_FINAL
    a.finish = finish
    _, nudged1 = asyncio.run(a.finish_cap_with_nudge("old cap"))
    assert nudged1 is True
    _, nudged2 = asyncio.run(a.finish_cap_with_nudge("new cap"))
    assert nudged2 is False
    assert a._cap_finish_nudges == 1
    assert a._failure_summary_final_accepted is True
    assert len(a.messages) == 2
    assert a._cap_finish_probe["outcome"] == "failure_summary_budget_exhausted"
    a2 = _agent()
    a2.conv_hard_trigger = "prompt"
    a2._cap_finish_nudges = 1
    async def finish2(why):
        return OFFSET_FINAL
    a2.finish = finish2
    _, nudged3 = asyncio.run(a2.finish_cap_with_nudge("cap after plan nudge"))
    assert nudged3 is False
    assert a2._cap_finish_nudges == 1
    assert a2._failure_summary_final_accepted is True


def test_low_time_accepts_with_marker_without_nudge():
    a = _agent(left=30)
    assert asyncio.run(a.nudge_failure_summary_final(OFFSET_FINAL, 30)) is False
    assert a._cap_finish_nudges == 0
    assert a.messages == []
    assert a._failure_summary_final_accepted is True
    assert a._failure_summary_final_accepted_probe["outcome"] == "accepted_low_time"


def test_fragment_points_at_concrete_unresolved_claim():
    a = _agent()
    frag = a.failure_self_narrative_candidate(OFFSET_FINAL)
    assert "partial" in frag.lower() or "critical issue" in frag.lower(), frag


def test_final_gate_failure_summary_shares_incomplete_counter():
    a = _agent()
    plan = "Let me rewrite the script to fix the placement chain:"
    assert asyncio.run(a.nudge_incomplete_final(plan, 600)) is True
    assert a._incomplete_final_nudges == 1
    assert len(a.messages) == 1
    # Ordinary final-gate failure-summary gate shares _incomplete_final_nudges
    # with plan-only nudges; the plan-only nudge already spent the 1-nudge budget.
    assert asyncio.run(a.nudge_failure_summary_final(
        OFFSET_FINAL, 600, limit=serve.FAILURE_SUMMARY_NUDGE_LIMIT,
        counter="_incomplete_final_nudges", source="final_gate")) is False
    assert a._incomplete_final_nudges == 1
    assert a._cap_finish_nudges == 0
    assert a._failure_summary_final_accepted is True
    probe = a._failure_summary_final_accepted_probe
    assert probe["outcome"] == "stop_budget_exhausted"
    assert probe["nudges"] == 1
    assert probe["source"] == "final_gate"
    assert len(a.messages) == 1


def test_final_gate_failure_summary_uses_incomplete_counter_source():
    a = _agent()
    assert asyncio.run(a.nudge_failure_summary_final(
        OFFSET_FINAL, 600, limit=serve.FAILURE_SUMMARY_NUDGE_LIMIT,
        counter="_incomplete_final_nudges", source="final_gate")) is True
    assert a._incomplete_final_nudges == 1
    assert a._cap_finish_nudges == 0
    assert len(a.messages) == 1
    assert asyncio.run(a.nudge_failure_summary_final(
        OFFSET_FINAL, 600, limit=serve.FAILURE_SUMMARY_NUDGE_LIMIT,
        counter="_incomplete_final_nudges", source="final_gate")) is False
    assert a._failure_summary_final_accepted_probe["nudges"] == 1
    assert a._failure_summary_final_accepted_probe["source"] == "final_gate"
    assert len(a.messages) == 1
