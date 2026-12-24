"""P1-36-5: preload IFC 0.8.5 API pitfalls for script-based IFC tasks.

Batch AA mep-routing and mep-routing-offset burned their budgets on
`ifcopenshell.api.root` AttributeError / wrong kwargs; HC_IFC_API_HINT was
only sent after a fatal cap bounce, too late for a 40 KB script.  These tests
check the turn-0 injection gate and the new API/mapping facts.
"""
import os
import sys
import types

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import serve  # noqa: E402


def _agent(instruction, deliverables):
    a = serve.Agent.__new__(serve.Agent)
    a.session = types.SimpleNamespace(instruction=instruction)
    a.deliverables = list(deliverables)
    return a


def test_ifc_script_task_preloads_api_hint():
    instr = "Build output/model.ifc by writing output/solution.py and running it."
    a = _agent(instr, ["output/solution.py"])
    assert a.hc_initial_ifc_script_mode() is True
    content = a.initial_user_content()
    assert content.startswith(instr.rstrip())
    assert content.endswith(serve.HC_IFC_API_HINT)
    assert "import ifcopenshell.api.root" in content
    assert "edit_pset(model, pset=ps" in content


def test_standalone_preloads_step_hint_and_non_ifc_not_preloaded():
    a = _agent("Produce submission/model.ifc (IFC4 STEP) directly.",
               ["submission/model.ifc"])
    assert a.hc_initial_ifc_script_mode() is False
    assert a.hc_standalone_ifc_mode() is True
    content = a.initial_user_content()
    assert content.startswith(a.session.instruction.rstrip())
    assert content.endswith(serve.HC_IFC_STEP_STANDALONE_HINT)
    assert "STANDALONE IFC (STEP) DELIVERABLE" in content
    assert "HC_IFC_API_HINT" not in content
    assert "output/solution.py" not in content.split("STANDALONE IFC", 1)[1]

    b = _agent("Write output/solution.py to compute a CSV table.", ["output/solution.py"])
    assert b.hc_initial_ifc_script_mode() is False
    assert b.initial_user_content() == b.session.instruction

    c = _agent("Review the IFC documents and write a memo.docx.", ["memo.docx"])
    assert c.hc_initial_ifc_script_mode() is False
    assert c.initial_user_content() == c.session.instruction


def test_api_hint_has_working_aggregate_container_pset_context_patterns():
    h = serve.HC_IFC_API_HINT
    for s in (
        "import ifcopenshell, ifcopenshell.api, ifcopenshell.api.root",
        "ifcopenshell.api.unit",
        "ifcopenshell.api.pset",
        "ifcopenshell.api.aggregate.assign_object(model, products=[building], relating_object=site)",
        "ifcopenshell.api.spatial.assign_container(model, products=[obj], relating_structure=storey)",
        "ifcopenshell.api.pset.edit_pset(model, pset=ps, properties={'Key': 'Val'})",
        "NEVER pass relationship kwargs",
        "ContextType='Model'",
        "NEVER `edit_pset(pset, **props)`",
    ):
        assert s in h, s
    # The existing fast facts stay present.
    assert "ifcopenshell.api.unit" in h and "PredefinedType='USERDEFINED'" in h


def test_new_ifc_class_replacement_aliases():
    for bad, good in (
        ("IfcPipe", "IfcPipeSegment"),
        ("IfcSanitaryApparatus", "IfcSanitaryTerminal"),
        ("IfcRelDecomposes", "IfcRelAggregates"),
    ):
        assert serve.HC_IFC_CLASS_REPLACEMENTS[bad] == good
    d = serve._hc_ifc_run_defects({
        "script": "solution.py", "ok": False, "rc": 1, "sec": 0.2,
        "stderr_tail": "RuntimeError: class not found",
        "bad_ifc_classes": [
            [629, "IfcPipe", [629, 676, 727, 769]],
            [490, "IfcSanitaryApparatus"],
            [125, "IfcRelDecomposes", [125, 136, 153]],
        ],
    })
    joined = "\n".join(d)
    assert "IfcPipe" in joined and "IfcPipeSegment" in joined
    assert "IfcSanitaryTerminal" in joined
    assert "IfcRelAggregates" in joined


def test_standalone_hint_has_step_hard_rules_and_static_fallback():
    h = serve.HC_IFC_STEP_STANDALONE_HINT
    for s in (
        "DATA section MUST end with `ENDSEC;`",
        "Never write `$(`",
        "ONE uppercase IFCNAME and NO space",
        "If the task container has NO ifcopenshell",
        "bad entity lines",
        "END-ISO-10303-21;",
    ):
        assert s in h, s


if __name__ == "__main__":
    test_ifc_script_task_preloads_api_hint()
    test_standalone_preloads_step_hint_and_non_ifc_not_preloaded()
    test_standalone_hint_has_step_hard_rules_and_static_fallback()
    test_api_hint_has_working_aggregate_container_pset_context_patterns()
    test_new_ifc_class_replacement_aliases()
    print("ok")