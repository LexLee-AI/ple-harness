"""P1-28: ifcopenshell 0.8.5 API skeleton + static API misuse lint."""
import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import serve  # noqa: E402


def _run_probe(td, expect_ifc=False):
    cfg = {"script": "output/solution.py", "timeout": 30,
           "expect_ifc": expect_ifc,
           "out": os.path.join(td, "out.json")}
    env = dict(os.environ, PLE_HC_IN=json.dumps(cfg))
    r = subprocess.run([sys.executable, "-c", serve.HC_IFC_RUN_PY], cwd=td,
                       env=env, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr[-500:]
    return json.load(open(cfg["out"]))["ifc_run"]


def main():
    # Defect formatting: all three P1-28 API findings appear in one message.
    d = serve._hc_ifc_run_defects({
        "script": "output/solution.py", "ok": False, "rc": 1, "sec": 0.4,
        "stderr_tail": "AttributeError: module 'ifcopenshell.api' has no attribute 'unit'",
        "bad_ifc_api": [
            [85, "missing_import", "unit", ""],
            [85, "assign_unit_kwarg", "LengthUnit", ""],
            [88, "bad_run", "root.createIfcProject", ""],
        ],
    })
    assert len(d) == 1 and d[0].startswith("C_SOLUTION_CRASH:"), d
    assert "第 85 行访问 ifcopenshell.api.unit 但未导入" in d[0], d[0]
    assert "第 85 行 assign_unit 不接受 `LengthUnit`" in d[0], d[0]
    assert "第 88 行 ifcopenshell.api.run('root.createIfcProject') 在 0.8.5 不存在" in d[0], d[0]
    assert "0.8.5 API 用法错误" in d[0], d[0]

    # The hint carries the verified 0.8.5 skeleton and the explicit ban on
    # non-existent root.createIfcX helpers.
    h = serve.HC_IFC_API_HINT
    assert "verified against the installed 0.8.5 runtime" in h, h[:200]
    assert "ifcopenshell.api.root, ifcopenshell.api.unit" in h
    assert "'raw': 'MILLIMETRE'" in h and "'raw': 'SQUARE_METRE'" in h
    assert "'raw': 'CUBIC_METRE'" in h
    assert "LengthUnit" in h and "AngleUnit" in h
    assert "root.createIfcProject" in h and "root.createIfcFurniture" in h
    assert "pset.add_pset" in h and "pset.edit_pset" in h
    assert "ifcopenshell.api.unit` is NOT auto-loaded" in h

    try:
        import ifcopenshell  # noqa: F401
        import ifcopenshell.api  # noqa: F401
        has_ifc = True
    except Exception:  # pylint: disable=broad-except
        has_ifc = False
    if not has_ifc:
        print("ok (ifcopenshell absent; real probe skipped)")
        return

    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "output"))
        open(os.path.join(td, "output", "solution.py"), "w").write(
            "import ifcopenshell\n"
            "import ifcopenshell.api\n"
            "m = ifcopenshell.file(schema='IFC4')\n"
            "ifcopenshell.api.unit.assign_unit(m, LengthUnit='MILLIMETRE')\n"
            "ifcopenshell.api.run('root.createIfcProject', m)\n")
        ir = _run_probe(td)
        assert ir["rc"] != 0, ir
        api = ir.get("bad_ifc_api") or []
        kinds = {(x[1], x[2]) for x in api}
        assert ("missing_import", "unit") in kinds, api
        assert ("assign_unit_kwarg", "LengthUnit") in kinds, api
        assert ("bad_run", "root.createIfcProject") in kinds, api
        dd = serve._hc_ifc_run_defects(ir)
        assert dd and "第 4 行访问 ifcopenshell.api.unit 但未导入" in dd[0], dd
        assert "第 4 行 assign_unit 不接受 `LengthUnit`" in dd[0], dd
        assert "第 5 行 ifcopenshell.api.run('root.createIfcProject') 在 0.8.5 不存在" in dd[0], dd

    # Correct 0.8.5 skeleton: explicit submodule imports + three unit dicts;
    # no bad_ifc_api findings and rc=0.
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "output"))
        open(os.path.join(td, "output", "solution.py"), "w").write(
            "import sys\n"
            "import ifcopenshell\n"
            "import ifcopenshell.api.root\n"
            "from ifcopenshell.api import unit\n"
            "m = ifcopenshell.file(schema='IFC4')\n"
            "ifcopenshell.api.root.create_entity(m, ifc_class='IfcProject', name='P')\n"
            "unit.assign_unit(m, "
            "length={'is_metric': True, 'raw': 'MILLIMETRE'}, "
            "area={'is_metric': True, 'raw': 'SQUARE_METRE'}, "
            "volume={'is_metric': True, 'raw': 'CUBIC_METRE'})\n"
            "m.write(sys.argv[1])\n")
        ir = _run_probe(td, expect_ifc=False)
        assert ir["rc"] == 0, ir
        assert not ir.get("bad_ifc_api"), ir
    print("ok")


if __name__ == "__main__":
    main()