"""P1-52: P1-43 IFC self-stop continuation nudges must carry exact residual
IFC defects from the freshest snapshot (same production builder as P1-50),
including C_IFC_UNIT IFCPROJECT slot 8/9 swaps and placement-chain residuals.

Locks in:
  - data-center IFCPROJECT 8/9 swap -> self-stop nudge includes C_IFC_UNIT
    slot evidence + 9-slot order + STEP template + Python fix;
  - offset placement-chain residuals -> exact entities/attributes appear;
  - clean snapshot never re-feeds stale hc_last entities;
  - SYNTAX ERROR FIRST block still precedes the residual block;
  - non-IFC tasks don't get injected;
  - IFC_SELFSTOP_NUDGES budget and stop behavior are unchanged.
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

PLAN = "Good progress! The main remaining issues are: Let me investigate and fix."


def _rec(**overrides):
    rec = {
        "base": "model.ifc", "ext": ".ifc", "size": 4300,
        "sha256": "d" * 64,
        "ifc_header_ok": True, "ifc_step_body": True,
        "ifc_has_endsec": True, "ifc_has_end_iso": True,
        "ifc_entities": 125, "ifc_dup_entity_id_n": 0, "ifc_guid_bad": 0,
        "ifc_guid_dup": 0, "ifc_object_placement_type_n": 0,
        "ifc_rel_pset_bad": 0, "ifc_spatial_orphans_n": 0,
        "ifc_buildings": 1, "ifc_building_bodies": 1, "ifc_geom_entities": 5,
        "ifc_eas": 3, "ifc_projects": 1, "ifc_project_units_ok": True,
        "ifc_length_unit_ok": True, "ifc_abstract": 0, "ifc_eas_bad_pos": 0,
        "ifc_rep_bad": 0, "ifc_pds_bad": 0, "ifc_pds_bad_n": 0,
        "ifc_missing_globalid_n": 0, "ifc_project_nonspatial_n": 0,
        "ifc_userdefined_no_objecttype_n": 0,
        "ifc_context_missing_wcs_n": 0, "ifc_axis_ref_parallel_n": 0,
        "ifc_extruded_dir_perp_n": 0, "ifc_shared_shape_rep_n": 0,
        "ifc_product_missing_placement_n": 0,
        "ifs_available": True, "ifs_issues": 0,
    }
    rec.update(overrides)
    return rec


def _snap(rec=None, name="model.ifc"):
    return {"files": {name: rec if rec is not None else _rec()}}


def _agent(snap, defects=None, deliverables=None, left=600):
    a = serve.Agent.__new__(serve.Agent)
    a.messages = []
    a.finish_margin = 60
    a.hc_snapshot = snap
    a.hc_probe = None
    ds = list(defects or [])
    a.hc_last = {
        "round": 1, "defects": ds,
        "codes": [d.split(":", 1)[0] for d in ds],
    }
    a.hc_round = 1
    a.hc_pass = False
    a.hc_log = []
    a.conv_cap = 30
    a.conv_rounds = 0
    a.conv_trigger = "soft"
    a.conv_hard_trigger = ""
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
    a._incomplete_final_nudges = 0
    a._cap_finish_nudges = 0
    a._plan_only_final_accepted = False
    a._plan_only_final_accepted_probe = {}
    a.deliverables = (list(deliverables) if deliverables is not None
                      else ["submission/model.ifc"])
    logs, state = [], {}

    async def log(msg):
        logs.append(msg)

    async def write_state(name, text):
        state[name] = json.loads(text)

    a.session = types.SimpleNamespace(
        time_left=lambda: left, log=log, final_message="",
        instruction="produce model.ifc via solution.py")
    a.write_state = write_state
    a.state_line = lambda: "[state] bits=deliverable"
    a.logs = logs
    a.state = state
    return a


def test_datacenter_ifcproject_swap_selfstop_nudge_carries_slot_fix():
    rec = _rec(
        ifc_project_units_ok=False,
        ifc_length_unit_ok=True,
        ifc_project_slots_swapped_first=["1|(#5)|#9"],
    )
    a = _agent(_snap(rec), defects=["C_IFC_UNIT: `model.ifc` 单位上下文不合法"])
    status = asyncio.run(a.gate_ifc_unresolved_final(PLAN, 600))
    assert status == "nudge", (status, a.logs)
    assert len(a.messages) == 1
    msg = a.messages[0]["content"]
    assert "IFC RESIDUAL DEFECTS ON DISK" in msg, msg
    assert "C_IFC_UNIT" in msg, msg
    assert "第 8/9 参槽位写反" in msg and "第9参非 IFCUNITASSIGNMENT" in msg, msg
    assert "#1 第8参=(#5) 第9参=#9" in msg, msg
    assert "#units=IFCUNITASSIGNMENT((#si));" in msg, msg
    assert "#1=IFCPROJECT(guid,$,'P',$,$,$,$,(#ctx),#units);" in msg, msg
    assert "project.RepresentationContexts=[ctx]" in msg, msg
    assert "project.UnitsInContext=units" in msg, msg
    assert "ifc_project_units_ok=false" in msg, msg
    # body still explains self-stop and carries the bounded counter
    assert "stopped mid-plan" in msg and "nudge #1/" in msg, msg


def test_offset_placement_chain_residuals_selfstop_nudge():
    rec = _rec(
        ifc_object_placement_type_n=1,
        ifc_object_placement_type_first=[
            "第 20 行 #19 IFCFURNITURE ObjectPlacement->#8 IFCAXIS2PLACEMENT3D"
        ],
        ifc_product_missing_placement_n=1,
        ifc_product_missing_placement_first=["#21 IFCSLAB"],
    )
    a = _agent(_snap(rec), defects=[
        "C_IFC_UNIT: 第 999 行 #77 stale-old-entity 陈旧单位缺陷",
    ])
    status = asyncio.run(a.gate_ifc_unresolved_final(PLAN, 600))
    assert status == "nudge", (status, a.logs)
    msg = a.messages[0]["content"]
    assert "IFC RESIDUAL DEFECTS ON DISK" in msg, msg
    assert "#19 IFCFURNITURE" in msg and "#8 IFCAXIS2PLACEMENT3D" in msg, msg
    assert "#21 IFCSLAB" in msg and "缺 ObjectPlacement" in msg, msg
    assert "ObjectPlacement->#8 IFCAXIS2PLACEMENT3D" in msg, msg
    assert "stale-old-entity" not in msg, "stale hc_last entity must not appear"
    assert "Your FIRST tool call MUST edit/write the deliverable file" in msg


def test_clean_snapshot_no_stale_hc_last_in_selfstop_nudge():
    rec = _rec()
    snap = _snap(rec)
    a = _agent(snap, defects=[
        "C_IFC_SCHEMA: 第 999 行 #77 stale-old-entity 陈旧 schema 缺陷",
    ])
    assert a._ifc_residual_nudge_block() == ""
    status = asyncio.run(a.gate_ifc_unresolved_final(PLAN, 600))
    assert status == "none", (status, a.logs)
    assert a.messages == []
    assert "stale-old-entity" not in json.dumps(a.state, ensure_ascii=False)


def test_clean_units_dirty_snapshot_drops_stale_unit_defect():
    rec = _rec(
        ifc_project_units_ok=True,
        ifc_project_slots_swapped_first=[],
        ifc_spatial_orphans_n=1,
        ifc_spatial_orphans_first=["第 18 行 #13 IFCSITE Decomposes 为空"],
    )
    a = _agent(_snap(rec), defects=[
        "C_IFC_UNIT: 第 999 行 #77 stale-old-entity 陈旧单位缺陷",
    ])
    status = asyncio.run(a.gate_ifc_unresolved_final(PLAN, 600))
    assert status == "nudge", (status, a.logs)
    msg = a.messages[0]["content"]
    assert "IFC RESIDUAL DEFECTS ON DISK" in msg
    assert "WR41" in msg and "#13 IFCSITE" in msg, msg
    assert "stale-old-entity" not in msg, "stale C_IFC_UNIT must not surface"
    assert "第 8/9 参槽位写反" not in msg, "clean units must not show swap hint"


def test_selfstop_syntax_first_precedes_residual_block(monkeypatch):
    rec = _rec(
        ifc_project_units_ok=False,
        ifc_length_unit_ok=True,
        ifc_project_slots_swapped_first=["1|(#5)|#9"],
    )
    a = _agent(_snap(rec), defects=["C_IFC_UNIT: units illegal"])

    async def fake_syntax():
        return {"path": "output/solution.py", "line": "420",
                "error": "SyntaxError: '(' was never closed", "text": "x("}

    monkeypatch.setattr(a, "_latest_python_syntax_error", fake_syntax)
    status = asyncio.run(a.gate_ifc_unresolved_final(PLAN, 600))
    assert status == "nudge", (status, a.logs)
    msg = a.messages[0]["content"]
    assert msg.startswith("SYNTAX ERROR FIRST") or "[harness gate] SYNTAX ERROR FIRST" in msg[:120], msg[:200]
    assert msg.index("SYNTAX ERROR FIRST") < msg.index("IFC RESIDUAL DEFECTS ON DISK")
    assert "第 8/9 参槽位写反" in msg


def test_non_ifc_task_selfstop_does_not_inject_residual_block():
    dirty_md = {"ext": ".md", "base": "report.md", "size": 10,
                "sha256": "e" * 64}
    a = _agent(_snap(dirty_md, name="report.md"),
               defects=["T_GRID_INCOMPLETE: report table missing grid"],
               deliverables=["output/report.md", "output/solution.py"])
    status = asyncio.run(a.gate_ifc_unresolved_final(PLAN, 600))
    assert status == "none"
    assert a.messages == []


def test_selfstop_budget_still_bounded_with_residual_block():
    rec = _rec(
        ifc_project_units_ok=False,
        ifc_length_unit_ok=True,
        ifc_project_slots_swapped_first=["1|(#5)|#9"],
    )
    a = _agent(_snap(rec), defects=["C_IFC_UNIT: units illegal"])
    st1 = asyncio.run(a.gate_ifc_unresolved_final(PLAN, 600))
    assert st1 == "nudge" and a._ifc_selfstop_nudges == 1
    st2 = asyncio.run(a.gate_ifc_unresolved_final(PLAN, 600))
    assert st2 == "nudge" and a._ifc_selfstop_nudges == 2
    st3 = asyncio.run(a.gate_ifc_unresolved_final(PLAN, 600))
    assert st3 == "stop" and a._ifc_selfstop_nudges == 2
    assert len(a.messages) == 2
    assert a._ifc_selfstop_probe["outcome"] == "stop_budget_exhausted"
    assert "第 8/9 参槽位写反" in a.messages[0]["content"]
    assert "第 8/9 参槽位写反" in a.messages[1]["content"]

def test_dirty_snapshot_stale_hc_schema_not_replayed_in_selfstop_nudge():
    rec = _rec(
        ifc_spatial_orphans_n=1,
        ifc_spatial_orphans_first=["第 18 行 #13 IFCSITE Decomposes 为空"],
    )
    a = _agent(_snap(rec), defects=[
        "C_IFC_SCHEMA: 第 999 行 #77 IFCFURNITURE 陈旧 schema 实体",
    ])
    status = asyncio.run(a.gate_ifc_unresolved_final(PLAN, 600))
    assert status == "nudge", (status, a.logs)
    assert len(a.messages) == 1
    msg = a.messages[0]["content"]
    assert "第 18 行 #13 IFCSITE" in msg, msg
    assert "#77" not in msg and "IFCFURNITURE" not in msg, msg
    assert "IFC RESIDUAL DEFECTS ON DISK" in msg, msg

