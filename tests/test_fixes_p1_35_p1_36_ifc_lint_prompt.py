"""P1-35/P1-36-1: task-aware cap repair prompt + IFC lint aggregation/mapping.

P1-36-1 (batch Y): standalone IFC tasks have no solution.py, so the fatal
repair prompt must not send the Python templates or `python3 output/solution.py`;
it must give a STEP IfcExtrudedAreaSolid template and read-only by_type()
validation.  Script tasks keep the existing Python template path.

P1-35 (batch Z): bad_ifc_classes aggregates ALL line numbers per bad class and
maps IfcElementProxy/IfcRelNesting to real IFC4 entities; bad_ifc_kwargs maps
IfcExtrudedAreaSolid wrong keywords to SweptArea/Position/ExtrudedDirection/
Depth; IfcCartesianPoint Coordinates built from ints/bare variables gets a
static coordinates_not_float finding.
"""
import asyncio
import json
import os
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


def _agent(instruction="", deliverables=None, defects=None, contract=None):
    a = serve.Agent.__new__(serve.Agent)
    a.messages = []
    a.finish_margin = 60
    logs = []

    async def log(msg):
        logs.append(msg)

    async def save():
        pass

    a.session = types.SimpleNamespace(
        time_left=lambda: 600, log=log, instruction=instruction)
    a.save_hc_state = save
    a.state_line = lambda: "[state] bits=deliverable"
    a.logs = logs
    a.convergence = True
    a.conv_hard_trigger = ""
    a.conv_cap = 30
    a.conv_rounds = 30
    a.hc_round = serve.HC_ROUNDS
    a.hc_last_round = None
    a.hc_pass = False
    a.hc_log = []
    a.hc_last = {
        "round": a.hc_round,
        "defects": defects or ["C_IFC_GEOM: missing body Representation"],
        "codes": [d.split(":", 1)[0] for d in (defects or [])],
    }
    a.bits = 0
    a.deliverables = list(deliverables or [])
    a.hc_contract = contract or {}
    a.hc_snapshot = None
    return a


def test_standalone_ifc_cap_repair_prompt_is_step_aware():
    a = _agent(
        instruction="Produce submission/model.ifc (IFC4 ISO-10303-21 geometry).",
        deliverables=["submission/model.ifc"],
        contract={"files": [{"name": "submission/model.ifc",
                             "role": "deliverable"}]},
    )
    assert asyncio.run(a.cap_fatal_repair()) is True
    assert len(a.messages) == 1
    m = a.messages[-1]["content"]
    for s in (
        "IFCEXTRUDEDAREASOLID(#profile,#IfcAxis2Placement3D 或 $,#IfcDirection,float depth)",
        "IFCAXIS2PLACEMENT3D",
        "IFCDIRECTION",
        "edit_file",
        "ifcopenshell.open",
        "by_type",
        "C_IFC_GEOM",
    ):
        assert s in m, s
    assert "python3 output/solution.py" not in m
    assert "solution.py" not in m
    assert "COPYABLE IFC4 templates" not in m
    assert "m.create_entity(" not in m
    assert "PlacementRelTo=None" not in m
    assert a.hc_log[-1]["standalone_ifc"] is True


def test_script_task_cap_repair_prompt_keeps_python_templates():
    a = _agent(
        instruction="Write output/solution.py which emits output/model.ifc.",
        deliverables=["output/solution.py", "output/model.ifc"],
        contract={"files": [{"name": "output/solution.py", "role": "script"},
                            {"name": "output/model.ifc", "role": "artifact"}]},
    )
    assert a.hc_standalone_ifc_mode() is False
    assert asyncio.run(a.cap_fatal_repair()) is True
    m = a.messages[-1]["content"]
    for s in (
        "COPYABLE IFC4 templates",
        "m.create_entity('IfcLocalPlacement', PlacementRelTo=None",
        "python3 output/solution.py",
        "C_IFC_GEOM",
    ):
        assert s in m, s
    assert "COPYABLE IFC4 STEP template" not in m
    assert a.hc_log[-1]["standalone_ifc"] is False


def test_hc_fix_prompt_standalone_has_no_python_template():
    p = serve.hc_fix_prompt(["C_IFC_GEOM: bad Position"], 2, 2,
                            standalone_ifc=True)
    assert "COPYABLE IFC4 STEP template" in p
    assert "IFCEXTRUDEDAREASOLID(#profile,#IfcAxis2Placement3D 或 $,#IfcDirection,float depth)" in p
    assert "ifcopenshell.open" in p and "by_type" in p
    assert "COPYABLE IFC4 templates" not in p
    assert "solution.py" not in p and "m.create_entity(" not in p
    # Non-IFC defects do not inject either template.
    q = serve.hc_fix_prompt(["R_FORMAT: bad row"], 1, 2,
                            standalone_ifc=True)
    assert "COPYABLE IFC4 STEP template" not in q


def test_bad_ifc_classes_formats_all_lines_and_aliases():
    d = serve._hc_ifc_run_defects({
        "script": "output/solution.py", "ok": False, "rc": 1, "sec": 0.3,
        "stderr_tail": "RuntimeError: class not found",
        "bad_ifc_classes": [
            [363, "IfcElementProxy", [363, 387, 481]],
            [146, "IfcRelNesting"],
        ],
    })
    assert len(d) == 1
    msg = d[0]
    assert "第 363 行 IfcElementProxy" in msg
    assert "363, 387, 481" in msg
    assert "IfcBuildingElementProxy" in msg
    assert "第 146 行 IfcRelNesting" in msg
    assert "IfcRelNests" in msg


def test_bad_ifc_kwargs_formats_extruded_mapping_and_coords():
    d = serve._hc_ifc_run_defects({
        "script": "output/solution.py", "ok": False, "rc": 1, "sec": 0.3,
        "stderr_tail": "AttributeError: invalid attribute",
        "bad_ifc_kwargs": [
            [368, "IfcExtrudedAreaSolid", "Axis",
             ["SweptArea", "Position", "ExtrudedDirection", "Depth"]],
            [369, "IfcExtrudedAreaSolid", "RefDirection",
             ["SweptArea", "Position", "ExtrudedDirection", "Depth"]],
        ],
        "bad_ifc_api": [
            [183, "coordinates_not_float", "(cx, cy, cz)", ""],
        ],
    })
    assert len(d) == 1
    msg = d[0]
    assert "IfcExtrudedAreaSolid 只有 SweptArea/Position/ExtrudedDirection/Depth" in msg
    assert "Position" in msg and "ExtrudedDirection" in msg
    assert "`RefDirection` 应改为 `ExtrudedDirection`" in msg
    assert "coordinates_not_float" not in msg  # formatted as explanatory text
    assert "第 183 行 IfcCartesianPoint.Coordinates" in msg
    assert "(cx, cy, cz)" in msg and "float(x)" in msg


def _run_probe(src):
    with tempfile.TemporaryDirectory() as td:
        open(os.path.join(td, "solution.py"), "w").write(src)
        cfg = {"script": "solution.py", "timeout": 30,
               "expect_ifc": False, "out": os.path.join(td, "out.json")}
        env = dict(os.environ, PLE_HC_IN=json.dumps(cfg))
        r = subprocess.run([sys.executable, "-c", serve.HC_IFC_RUN_PY], cwd=td,
                           env=env, capture_output=True, text=True, timeout=120)
        assert r.returncode == 0, r.stderr[-500:]
        return json.load(open(cfg["out"]))["ifc_run"]


def test_bad_ifc_classes_probe_aggregates_lines_without_ifcopenshell():
    src = (
        "def build(m):\n"
        "    if False:\n"
        "        a = m.create_entity('IfcElementProxy', GlobalId='a')\n"
        "        b = m.create_entity('IfcElementProxy', GlobalId='b')\n"
        "        c = m.create_entity('IfcRelNesting', GlobalId='c')\n"
    )
    ir = _run_probe(src)
    rows = {r[1]: r for r in (ir.get("bad_ifc_classes") or [])}
    assert rows["IfcElementProxy"][0] == 3, ir
    assert rows["IfcElementProxy"][2] == [3, 4], ir
    assert rows["IfcRelNesting"][:2] == [5, "IfcRelNesting"], ir
    sections = serve._hc_ifc_scan_sections(ir)
    blob = "\n".join("\n".join(bits) for _, bits in sections)
    assert "3, 4" in blob and "IfcBuildingElementProxy" in blob
    assert "IfcRelNests" in blob


def test_coordinates_not_float_static_probe():
    src = (
        "def build(m):\n"
        "    ok0 = m.create_entity('IfcCartesianPoint', Coordinates=(0.0, 0.0, 0.0))\n"
        "    ok1 = m.create_entity('IfcCartesianPoint', Coordinates=(float(x), float(y), float(z)))\n"
        "    bad0 = m.create_entity('IfcCartesianPoint', Coordinates=(0, 0, 3000))\n"
        "    bad1 = m.create_entity('IfcCartesianPoint', Coordinates=(cx, cy, cz))\n"
    )
    ir = _run_probe(src)
    api = ir.get("bad_ifc_api") or []
    hits = [(x[0], x[1], x[2]) for x in api
            if len(x) > 2 and x[1] == "coordinates_not_float"]
    assert [h[0] for h in hits] == [4, 5], api
    assert all(h[2] for h in hits), hits
    assert not any(x[0] in (2, 3) for x in api
                   if len(x) > 1 and x[1] == "coordinates_not_float"), api
    defects = serve._hc_ifc_run_defects({
        "script": "solution.py", "ok": True, "rc": 0, "sec": 0.1,
        "bad_ifc_api": api,
    })
    assert defects, "static coordinates finding must surface as C_IFC_SCHEMA"
    blob = "\n".join(defects)
    assert "Coordinates" in blob and "float(x)" in blob


def test_bad_ifc_kwargs_probe_extruded_if_available():
    try:
        import ifcopenshell  # noqa: F401
    except Exception:  # pylint: disable=broad-except
        print("  (ifcopenshell absent; extruded kwargs real probe skipped)")
        return
    src = (
        "def build(m):\n"
        "    if False:\n"
        "        s = m.create_entity('IfcExtrudedAreaSolid', Axis=ax,\n"
        "                            RefDirection=rd, SweptArea=pr, Depth=1.0)\n"
    )
    ir = _run_probe(src)
    kws = {(x[1], x[2]) for x in (ir.get("bad_ifc_kwargs") or [])}
    assert ("IfcExtrudedAreaSolid", "Axis") in kws, ir
    assert ("IfcExtrudedAreaSolid", "RefDirection") in kws, ir
    blob = "\n".join("\n".join(bits)
                     for _, bits in serve._hc_ifc_scan_sections(ir))
    assert "SweptArea/Position/ExtrudedDirection/Depth" in blob
    assert "`RefDirection` 应改为 `ExtrudedDirection`" in blob


def main():
    test_standalone_ifc_cap_repair_prompt_is_step_aware()
    test_script_task_cap_repair_prompt_keeps_python_templates()
    test_hc_fix_prompt_standalone_has_no_python_template()
    test_bad_ifc_classes_formats_all_lines_and_aliases()
    test_bad_ifc_kwargs_formats_extruded_mapping_and_coords()
    test_bad_ifc_classes_probe_aggregates_lines_without_ifcopenshell()
    test_coordinates_not_float_static_probe()
    test_bad_ifc_kwargs_probe_extruded_if_available()
    print("ok")


if __name__ == "__main__":
    main()
