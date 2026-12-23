"""P1-29: surface IFC static scan findings when solution.py exits 0; NO_BODY
also when there are zero geometry entities."""
import json
import os
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import serve  # noqa: E402


def _run_probe(td, expect_ifc=True):
    cfg = {"script": "output/solution.py", "timeout": 30,
           "expect_ifc": expect_ifc,
           "out": os.path.join(td, "out.json")}
    env = dict(os.environ, PLE_HC_IN=json.dumps(cfg))
    r = subprocess.run([sys.executable, "-c", serve.HC_IFC_RUN_PY], cwd=td,
                       env=env, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr[-500:]
    return json.load(open(cfg["out"]))["ifc_run"]


def main():
    # rc==0 + static scan findings: every category must still become a defect,
    # not only for C_SOLUTION_CRASH.
    ir = {
        "script": "output/solution.py", "ok": True, "rc": 0, "sec": 0.4,
        "ifc_header_ok": True, "ifc_schema": "IFC4", "ifc_buildings": 1,
        "ifc_projects": 1, "ifc_sites": 0, "ifc_project_units_ok": True,
        "ifc_length_unit_ok": True, "ifc_abstract": 0, "ifc_eas_bad_pos": 0,
        "ifc_guid_bad": 0, "ifs_available": False,
        "bad_ifc_classes": [[99, "IfcRelDecomposes"]],
        "bad_ifc_kwargs": [[117, "IfcFurniture", "ObjectTypeEnum",
                            ["GlobalId", "Name", "ObjectType", "PredefinedType"]]],
        "bad_ifc_attrs": [[119, "IfcAxis2Placement3D", "Point"]],
        "bad_ifc_api": [[85, "missing_import", "unit", ""]],
    }
    dd = serve._hc_ifc_run_defects(ir)
    joined = "\n".join(dd)
    assert any(d.startswith("C_IFC_SCHEMA:") and "第 99 行 IfcRelDecomposes" in d for d in dd), dd
    assert "第 117 行 IfcFurniture" in joined and "ObjectTypeEnum" in joined, dd
    assert "第 119 行 IfcAxis2Placement3D.Point" in joined, dd
    assert "第 85 行访问 ifcopenshell.api.unit 但未导入" in joined, dd

    # A clean rc==0 result with no scan findings stays clean.
    clean = dict(ir, bad_ifc_classes=[], bad_ifc_kwargs=[], bad_ifc_attrs=[],
                 bad_ifc_api=[], ifc_building_bodies=1)
    assert serve._hc_ifc_run_defects(clean) == []

    # Hint carries the P1-29 structural facts from the T kit0 failure.
    h = serve.HC_IFC_API_HINT
    assert "`.RefDirection` must be `IfcDirection`" in h, h[:200]
    assert "`ObjectPlacement` must be `IfcLocalPlacement" in h
    assert "`IfcRelAggregates` needs both" in h
    assert "`IfcRelDecomposes` is abstract" in h

    # NO_BODY fires even when ifc_geom_entities is 0 (old guard skipped it).
    e = {"ifc_header_ok": True, "ifc_schema": "IFC4", "ifc_buildings": 1,
         "ifc_projects": 1, "ifc_project_units_ok": True,
         "ifc_length_unit_ok": True, "ifc_abstract": 0,
         "ifc_eas_bad_pos": 0, "ifc_guid_bad": 0,
         "ifc_building_bodies": 0, "ifc_geom_entities": 0}
    d = serve._hc_ifc_defects("model.ifc", e)
    assert any(x.startswith("C_IFC_NO_BODY:") for x in d), d

    try:
        import ifcopenshell  # noqa: F401
        has_ifc = True
    except Exception:  # pylint: disable=broad-except
        has_ifc = False
    if not has_ifc:
        print("ok (ifcopenshell absent; real probe skipped)")
        return

    # Real probe: script exits 0 while creating abstract IfcRelDecomposes.
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "output"))
        open(os.path.join(td, "output", "solution.py"), "w").write(
            "import sys\n"
            "import ifcopenshell\n"
            "m = ifcopenshell.file(schema='IFC4')\n"
            "m.create_entity('IfcProject', GlobalId=ifcopenshell.guid.new())\n"
            "m.create_entity('IfcRelDecomposes', GlobalId=ifcopenshell.guid.new())\n"
            "m.write(sys.argv[1])\n")
        ir2 = _run_probe(td)
        assert ir2.get("rc") == 0, ir2
        assert ir2.get("bad_ifc_classes") == [[5, "IfcRelDecomposes"]], ir2
        dd2 = serve._hc_ifc_run_defects(ir2)
        assert any("IfcRelDecomposes" in x and "静态扫描" in x for x in dd2), dd2
    print("ok")


if __name__ == "__main__":
    main()
