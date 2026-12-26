"""P1-50: cap/hard-cap recovery nudges must carry the exact residual IFC
defects from hc_last/hc_snapshot, not only the generic "fix the deliverable"
text.

Evidence: Wave1 checks tasks ended on plan-only cap finals while detailed
C_IFC_SCHEMA residual fields (ifs_first entity/attr, bad_ifc_schema_patterns,
ifc_product_missing_placement_first) were already known, but the cap-finish
nudge only mentioned "numbered defects" and the wrong entity/attribute was
not re-stated.  This test locks in:
  - hard-cap plan-only nudge includes exact residual defect text;
  - clean IFC snapshot suppresses stale hc_last defects;
  - non-IFC tasks are unchanged;
  - syntax-first block still precedes the IFC residual block.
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

PLAN = "I need to fix the GlobalId assignment and rerun the generator. Let me fix this:"

DETAILED_DEFECT = (
    "C_IFC_SCHEMA: `model.ifc` 有 2 条 ifcopenshell schema violations，"
    "首条: 第 18 行 #13 IFCSITE 的 Decomposes 为空（未出现在任何 "
    "IFCRELAGGREGATES.RelatedObjects；WR41 要求恰 1 个父级）；"
    "bad_ifc_schema_patterns: ifc_object_placement_type 第 20 行 "
    "#19 IFCFURNITURE ObjectPlacement 指向 IFCAXIS2PLACEMENT3D；"
    "ifc_product_missing_placement_first: 第 22 行 #21 IFCSLAB 缺 ObjectPlacement"
)


def _snap(clean=False):
    rec = {
        "base": "model.ifc", "ext": ".ifc", "size": 4300,
        "sha256": ("e" if clean else "d") * 64,
        "ifc_header_ok": True, "ifc_step_body": True,
        "ifc_has_endsec": True, "ifc_has_end_iso": True,
        "ifc_entities": 125, "ifc_dup_entity_id_n": 0, "ifc_guid_bad": 0,
        "ifc_guid_dup": 0, "ifc_object_placement_type_n": 0 if clean else 1,
        "ifc_rel_pset_bad": 0, "ifc_spatial_orphans_n": 0 if clean else 2,
        "ifc_buildings": 1, "ifc_building_bodies": 1, "ifc_geom_entities": 5,
        "ifc_eas": 3, "ifc_project_units_ok": True, "ifc_length_unit_ok": True,
        "ifs_available": True, "ifs_issues": 0 if clean else 2,
    }
    return {"files": {"model.ifc": rec}}


def _agent(snap, defects, trigger="prompt", left=600):
    a = serve.Agent.__new__(serve.Agent)
    a.messages = []
    a.finish_margin = 60
    a.conv_cap = 0
    a.conv_rounds = 0
    a.conv_trigger = ""
    a.conv_hard_trigger = trigger
    a.convergence = bool(trigger)
    a.hc_round = 1
    a.hc_pass = False
    a.hc_last = {"round": 1, "defects": list(defects),
                 "codes": [d.split(":", 1)[0] for d in defects]}
    a.hc_snapshot = snap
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
    a.bits = 0
    a.ledger = None
    a._da_cache = {}
    a.deliverables = ["submission/model.ifc"]
    logs, calls, state = [], [], {}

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
    a._finish_text = PLAN
    a.logs = logs
    a.state = state
    a.calls = calls
    return a


def test_hardcap_plan_only_nudge_includes_exact_ifc_residuals():
    a = _agent(_snap(clean=False), [DETAILED_DEFECT, "C_IFC_NO_BODY: x"])
    text, nudged = asyncio.run(
        a.finish_cap_with_nudge("Hard cap reached; delivering the current state."))
    assert nudged is True
    assert text == PLAN
    assert len(a.messages) == 2, a.messages
    msg = a.messages[-1]["content"]
    assert "IFC RESIDUAL DEFECTS ON DISK" in msg, msg
    assert "#13 IFCSITE" in msg and "Decomposes 为空" in msg, msg
    assert "ifc_object_placement_type" in msg, msg
    assert "#19 IFCFURNITURE" in msg, msg
    assert "ifc_product_missing_placement_first" in msg, msg
    assert "Your FIRST tool call MUST edit/write the deliverable file" in msg
    assert "hc_ifc_run" in msg
    assert any("[ifc_residual_defects]" in x for x in a.logs), a.logs


def test_clean_ifc_snapshot_suppresses_stale_analyzer_defects():
    a = _agent(_snap(clean=True),
               ["C_IFC_SCHEMA: model.ifc has 2 ifcopenshell schema violations"])
    text, nudged = asyncio.run(
        a.finish_cap_with_nudge("Hard cap reached; delivering the current state."))
    assert nudged is True
    msg = a.messages[-1]["content"]
    assert "IFC RESIDUAL DEFECTS ON DISK" not in msg, (msg, a.state)
    assert not any("[ifc_residual_defects]" in x for x in a.logs), a.logs


def test_clean_snapshot_keeps_static_ifc_lint_residuals():
    a = _agent(_snap(clean=True), [DETAILED_DEFECT])
    text, nudged = asyncio.run(
        a.finish_cap_with_nudge("Hard cap reached; delivering the current state."))
    assert nudged is True
    msg = a.messages[-1]["content"]
    assert "IFC RESIDUAL DEFECTS ON DISK" in msg, msg
    assert "ifc_product_missing_placement_first" in msg
    assert "bad_ifc_schema_patterns" in msg


def test_non_ifc_task_generic_plan_nudge_unchanged():
    a = _agent({"files": {"output/report.md": {"ext": ".md", "size": 10}}},
               ["T_GRID_INCOMPLETE: report table missing grid"])
    a.deliverables = ["output/report.md"]
    text, nudged = asyncio.run(
        a.finish_cap_with_nudge("Hard cap reached; delivering the current state."))
    assert nudged is True
    msg = a.messages[-1]["content"]
    assert "IFC RESIDUAL DEFECTS ON DISK" not in msg, msg
    assert "A plan sentence is NOT a final answer" in msg, msg


def test_syntax_first_block_precedes_ifc_residual_block(monkeypatch):
    a = _agent(_snap(clean=False), [DETAILED_DEFECT])

    async def fake_syntax():
        return {"path": "output/solution.py", "line": "420",
                "error": "SyntaxError: '(' was never closed", "text": "x("}

    monkeypatch.setattr(a, "_latest_python_syntax_error", fake_syntax)
    text, nudged = asyncio.run(
        a.finish_cap_with_nudge("Hard cap reached; delivering the current state."))
    assert nudged is True
    msg = a.messages[-1]["content"]
    assert msg.index("SYNTAX ERROR FIRST") < msg.index("IFC RESIDUAL DEFECTS ON DISK")
    assert "#13 IFCSITE" in msg