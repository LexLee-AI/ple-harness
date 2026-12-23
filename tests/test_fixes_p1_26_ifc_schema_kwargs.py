"""P1-26: scan invalid create_entity keyword attrs and abstract IFC4 classes."""
import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import serve  # noqa: E402


def _run_probe(td):
    cfg = {"script": "output/solution.py", "timeout": 30, "expect_ifc": False,
           "out": os.path.join(td, "out.json")}
    env = dict(os.environ, PLE_HC_IN=json.dumps(cfg))
    r = subprocess.run([sys.executable, "-c", serve.HC_IFC_RUN_PY], cwd=td,
                       env=env, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr[-300:]
    return json.load(open(cfg["out"]))["ifc_run"]


def main():
    # Direct formatting: both bad classes and bad keyword attrs are listed in
    # the single C_SOLUTION_CRASH defect.
    d = serve._hc_ifc_run_defects({
        "script": "output/solution.py", "ok": False, "rc": 1, "sec": 0.4,
        "stderr_tail": "ValueError: entity instance of type 'IFC4.IfcFurniture' "
                       "doesn't have the following attributes: ObjectTypeEnum.",
        "bad_ifc_classes": [[12, "IfcElement"]],
        "bad_ifc_kwargs": [[117, "IfcFurniture", "ObjectTypeEnum",
                            ["GlobalId", "Name", "ObjectType", "PredefinedType"]]],
        "bad_ifc_attrs": [[119, "IfcAxis2Placement3D", "Point"]],
    })
    assert len(d) == 1 and d[0].startswith("C_SOLUTION_CRASH:"), d
    assert "第 12 行 IfcElement" in d[0] and "抽象类" in d[0], d
    assert "第 117 行 IfcFurniture" in d[0] and "ObjectTypeEnum" in d[0], d
    assert "合法属性:" in d[0] and "PredefinedType" in d[0], d
    assert "第 119 行 IfcAxis2Placement3D.Point" in d[0], d

    h = serve.HC_IFC_API_HINT
    assert "ObjectTypeEnum" in h and "Coordinates` must contain floats" in h
    assert "After EVERY edit" in h and "IfcElement" in h
    assert "ifcopenshell.guid.new()" in h and "not `.Point`" in h
    assert "declaration_by_name('IfcFurniture').all_attributes()" in h
    assert "PredefinedType='USERDEFINED'" in h and "NOT `ObjectTypeEnum`" in h

    try:
        import ifcopenshell  # noqa: F401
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
            "m = ifcopenshell.file(schema='IFC4')\n"
            "m.create_entity('IfcElement', GlobalId='0000000000000000000001')\n"
            "m.create_entity('IfcFurniture', Name='R',\n"
            "                ObjectType='Rack', ObjectTypeEnum='Rack')\n")
        ir = _run_probe(td)
        assert ir["rc"] != 0, ir
        assert ir.get("bad_ifc_classes") == [[3, "IfcElement"]], ir
        bkw = ir.get("bad_ifc_kwargs") or []
        assert len(bkw) == 1 and bkw[0][:3] == [5, "IfcFurniture", "ObjectTypeEnum"], ir
        assert "PredefinedType" in bkw[0][3] and "ObjectType" in bkw[0][3], ir
        dd = serve._hc_ifc_run_defects(ir)
        assert dd and "第 3 行 IfcElement" in dd[0], dd
        assert "第 5 行 IfcFurniture" in dd[0] and "ObjectTypeEnum" in dd[0], dd
        assert "合法属性:" in dd[0] and "PredefinedType" in dd[0], dd

    # Valid keywords and valid concrete class do not trigger either scan.
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "output"))
        open(os.path.join(td, "output", "solution.py"), "w").write(
            "import ifcopenshell\n"
            "m = ifcopenshell.file(schema='IFC4')\n"
            "p = m.create_entity('IfcCartesianPoint', Coordinates=(0.0, 0.0, 0.0))\n"
            "pl = m.create_entity('IfcAxis2Placement3D', Location=p)\n"
            "pl.Location = p\n"
            "f = m.create_entity('IfcFurniture', Name='R', PredefinedType='USERDEFINED')\n")
        ir2 = _run_probe(td)
        assert not ir2.get("bad_ifc_classes"), ir2
        assert not ir2.get("bad_ifc_kwargs"), ir2
        assert not ir2.get("bad_ifc_attrs"), ir2
    # Attribute assignment on an IFC entity (IfcAxis2Placement3D.Point).
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "output"))
        open(os.path.join(td, "output", "solution.py"), "w").write(
            "import ifcopenshell\n"
            "m = ifcopenshell.file(schema='IFC4')\n"
            "pl = m.create_entity('IfcAxis2Placement3D')\n"
            "try:\n"
            "    pl.Point = (0.0, 0.0, 0.0)\n"
            "except Exception:\n"
            "    pass\n")
        ir3 = _run_probe(td)
        assert ir3.get("bad_ifc_attrs") == [[5, "IfcAxis2Placement3D", "Point"]], ir3
        dd3 = serve._hc_ifc_run_defects(dict(ir3, rc=1))
        assert "IfcAxis2Placement3D.Point" in dd3[0], dd3
    print("ok")


if __name__ == "__main__":
    main()
