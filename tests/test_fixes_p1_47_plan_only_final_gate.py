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
import sys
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
    print("ok")


if __name__ == "__main__":
    main()