"""P1-25: static scan flags IFC4-schema-invalid create_entity class names."""
import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import serve  # noqa: E402


def _run_probe(td, script):
    cfg = {"script": "output/solution.py", "timeout": 30, "expect_ifc": False,
           "out": os.path.join(td, "out.json")}
    env = dict(os.environ, PLE_HC_IN=json.dumps(cfg))
    r = subprocess.run([sys.executable, "-c", serve.HC_IFC_RUN_PY], cwd=td,
                       env=env, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr[-300:]
    return json.load(open(cfg["out"]))["ifc_run"]


def main():
    # Direct formatting: rc!=0 + bad_ifc_classes appends every bad class+line.
    d = serve._hc_ifc_run_defects({
        "script": "output/solution.py", "ok": False, "rc": 1, "sec": 0.4,
        "stderr_tail": "RuntimeError: Entity with name 'IfcProfileShapeAspect' not found in schema 'IFC4'",
        "bad_ifc_classes": [[191, "IfcProfileShapeAspect"], [300, "IfcBogusThing"]],
    })
    assert len(d) == 1 and d[0].startswith("C_SOLUTION_CRASH:"), d
    assert "IfcProfileShapeAspect" in d[0] and "第 191 行" in d[0], d
    assert "IfcBogusThing" in d[0] and "第 300 行" in d[0], d

    try:
        import ifcopenshell  # noqa: F401
        has_ifc = True
    except Exception:  # pylint: disable=broad-except
        has_ifc = False
    if not has_ifc:
        print("ok (ifcopenshell absent; real probe skipped)")
        return

    # Real probe: invalid class in create_entity is listed alongside the crash.
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "output"))
        open(os.path.join(td, "output", "solution.py"), "w").write(
            "import ifcopenshell\n"
            "m = ifcopenshell.file(schema='IFC4')\n"
            "p = m.create_entity('IfcCartesianPoint', (0., 0., 0.))\n"
            "x = m.create_entity('IfcProfileShapeAspect', p, 'RACK')\n")
        ir = _run_probe(td, None)
        assert ir["rc"] != 0, ir
        assert ir.get("bad_ifc_classes") == [[4, "IfcProfileShapeAspect"]], ir
        dd = serve._hc_ifc_run_defects(ir)
        assert dd and "第 4 行 IfcProfileShapeAspect" in dd[0], dd

    # Valid classes do not produce bad_ifc_classes.
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "output"))
        open(os.path.join(td, "output", "solution.py"), "w").write(
            "import ifcopenshell\n"
            "m = ifcopenshell.file(schema='IFC4')\n"
            "p = m.create_entity('IfcCartesianPoint', (0., 0., 0.))\n")
        ir2 = _run_probe(td, None)
        assert ir2["rc"] == 0 and not ir2.get("bad_ifc_classes"), ir2
    print("ok")


if __name__ == "__main__":
    main()
