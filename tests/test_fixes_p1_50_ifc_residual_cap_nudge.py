"""P1-50: cap/hard-cap recovery nudges must carry the exact residual IFC
defects on disk.

QA B1 fixes locked in here with REAL production defect builders
(`_hc_ifc_run_defects` / `_hc_ifc_defects`), not hand-written internal field
names:
  - static-lint findings use Chinese wording ("静态扫描"/"静态反模式") and
    survive a clean snapshot;
  - analyzer findings are rebuilt from the CURRENT snapshot record, so stale
    hc_last entities are dropped even when the snapshot is dirty for another
    issue;
  - hard-cap plan-only nudge includes fresh entity/attribute residuals;
  - non-IFC tasks are unchanged;
  - P1-53 supersedes the old bounded syntax-first cap-nudge path: a Python
    SyntaxError at cap finish is a terminal syntax rejection
    (`nudged=False`, `syntax_final_rejected=True`, never accepted).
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


def _snap(**overrides):
    return {"files": {"model.ifc": _rec(**overrides)}}


def _static_lint_defect():
    ds = serve._hc_ifc_run_defects({
        "rc": 0, "expect_ifc": True, "script": "solution.py",
        "bad_ifc_schema_patterns": [[
            20, "ifc_object_placement_type",
            "prod.ObjectPlacement = axis",
        ]],
    })
    return [d for d in ds if "静态扫描" in d][0]


def _orphan_defect():
    rec = _rec(
        ifc_spatial_orphans_n=1,
        ifc_spatial_orphans_first=["第 18 行 #13 IFCSITE Decomposes 为空"],
    )
    return [d for d in serve._hc_ifc_defects("model.ifc", rec)
            if "WR41" in d][0]


def _placement_defect():
    rec = _rec(
        ifc_product_missing_placement_n=1,
        ifc_product_missing_placement_first=["#21 IFCSLAB"],
    )
    return [d for d in serve._hc_ifc_defects("model.ifc", rec)
            if "缺 ObjectPlacement" in d][0]


def _ifs_defect():
    rec = _rec(
        ifs_issues=2,
        ifs_first=["第 18 行 #13 IFCSITE: WR41 Decomposes"],
    )
    return [d for d in serve._hc_ifc_defects("model.ifc", rec)
            if "ifcopenshell schema violations" in d][0]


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
    a.verify_fails = 0
    a.cum_prompt_tokens = 0
    a.cum_completion_tokens = 0
    a.bits = 0
    a.ledger = None
    a._da_cache = {}
    a.deliverables = ["submission/model.ifc", "output/solution.py"]
    a.session = types.SimpleNamespace(
        time_left=lambda: left, log=_log, final_message="",
        instruction="produce model.ifc via solution.py")
    logs, calls, state = [], [], {}

    async def log(msg):
      logs.append(msg)

    async def write_state(name, text):
      state[name] = json.loads(text)

    async def finish(why):
      calls.append("none")
      return a._finish_text

    a.session.log = log
    a.write_state = write_state
    a.state_line = lambda: "[state] bits=deliverable"
    a.finish = finish
    a._finish_text = PLAN
    a.logs = logs
    a.state = state
    a.calls = calls
    return a


def _log(_msg):
    return None


def test_clean_snapshot_keeps_real_static_lint_defect():
    static_defect = _static_lint_defect()
    assert "静态反模式" in static_defect
    assert "bad_ifc_schema_patterns" not in static_defect
    a = _agent(_snap(), [static_defect])
    block = a._ifc_residual_nudge_block()
    assert block, "clean snapshot must not suppress static lint"
    assert "IFC4 schema 静态反模式" in block
    assert "第 20 行 [ifc_object_placement_type]" in block
    assert "bad_ifc_schema_patterns" not in block


def test_clean_snapshot_suppresses_real_analyzer_defects():
    a = _agent(_snap(), [_ifs_defect(), _orphan_defect(), _placement_defect()])
    assert a._ifc_residual_nudge_block() == ""


def test_dirty_snapshot_drops_stale_entity_and_keeps_current_issue():
    stale = _orphan_defect()
    assert "#13 IFCSITE" in stale
    snap = _snap(
        ifc_guid_bad=2,
        ifc_guid_bad_first=["第 10 行 #3 IFCPROJECT GlobalId='bad'"],
    )
    a = _agent(snap, [stale])
    block = a._ifc_residual_nudge_block()
    assert block, "current snapshot GUID issue must still be reported"
    assert "#13 IFCSITE" not in block, block
    assert "WR41" not in block, block
    assert "GlobalId 不是 22 字符 IFC GUID" in block, block
    assert "#3 IFCPROJECT" in block, block


def test_clean_snapshot_keeps_static_but_drops_stale_analyzer():
    a = _agent(_snap(), [_orphan_defect(), _static_lint_defect()])
    block = a._ifc_residual_nudge_block()
    assert "静态反模式" in block
    assert "#13 IFCSITE" not in block
    assert "WR41" not in block


def test_hardcap_plan_only_nudge_includes_fresh_snapshot_residuals():
    snap = _snap(
        ifc_object_placement_type_n=1,
        ifc_object_placement_type_first=[
            "第 20 行 #19 IFCFURNITURE ObjectPlacement->#8 IFCAXIS2PLACEMENT3D"
        ],
        ifc_product_missing_placement_n=1,
        ifc_product_missing_placement_first=["#21 IFCSLAB"],
    )
    a = _agent(snap, [_orphan_defect()])
    text, nudged = asyncio.run(
        a.finish_cap_with_nudge("Hard cap reached; delivering the current state."))
    assert nudged is True
    assert text == PLAN
    assert len(a.messages) == 2, a.messages
    msg = a.messages[-1]["content"]
    assert "IFC RESIDUAL DEFECTS ON DISK" in msg, msg
    assert "#19 IFCFURNITURE" in msg and "#8 IFCAXIS2PLACEMENT3D" in msg, msg
    assert "#21 IFCSLAB" in msg and "缺 ObjectPlacement" in msg, msg
    assert "#13 IFCSITE" not in msg, "stale hc_last entity must not appear"
    assert "Your FIRST tool call MUST edit/write the deliverable file" in msg
    assert "hc_ifc_run" in msg
    assert any("[ifc_residual_defects]" in x for x in a.logs), a.logs


def test_no_analyzer_snapshot_falls_back_to_hc_last():
    snap = {"files": {"model.ifc": {"ext": ".ifc", "size": 10,
                                    "sha256": "c" * 64}}}
    a = _agent(snap, [_orphan_defect()])
    block = a._ifc_residual_nudge_block()
    assert "#13 IFCSITE" in block and "WR41" in block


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
    """P1-53 supersedes the old bounded syntax-first cap nudge: a terminal
    Python SyntaxError at cap finish returns nudged=False with
    syntax_final_rejected=True and never sets plan_only_final_accepted."""
    snap = _snap(
        ifc_object_placement_type_n=1,
        ifc_object_placement_type_first=[
            "第 20 行 #19 IFCFURNITURE ObjectPlacement->#8 IFCAXIS2PLACEMENT3D"
        ],
    )
    a = _agent(snap, [_orphan_defect()])

    async def fake_syntax():
      return {"path": "output/solution.py", "line": "420",
              "error": "SyntaxError: '(' was never closed", "text": "x("}

    monkeypatch.setattr(a, "_latest_python_syntax_error", fake_syntax)
    text, nudged = asyncio.run(
        a.finish_cap_with_nudge("Hard cap reached; delivering the current state."))
    assert nudged is False, nudged
    assert text == PLAN, text
    assert a.messages == [], a.messages
    hc = a.state[serve.HC_STATE_FILE]
    assert hc["syntax_final_rejected"] is True, hc
    assert hc["plan_only_final_accepted"] is False, hc
    assert hc["acceptance_blocked"] is True, hc
    assert hc["syntax_error"]["line"] == "420", hc
    assert hc["syntax_final_rejected_probe"]["source"] in (
        "ifc_selfstop_hard_cap", "cap_finish"), hc
    assert any("syntax_final_rejected=1" in x for x in a.logs), a.logs


if __name__ == "__main__":
    class _MiniMonkeypatch:
        def setattr(self, obj, name, value):
            setattr(obj, name, value)

    for _n, _f in sorted(list(globals().items())):
        if not (_n.startswith("test_") and callable(_f)):
            continue
        if _n == "test_syntax_first_block_precedes_ifc_residual_block":
            _f(_MiniMonkeypatch())
        else:
            _f()
    print("P1-50 standalone tests OK")