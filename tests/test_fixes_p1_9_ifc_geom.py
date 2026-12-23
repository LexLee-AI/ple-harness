import json, os, subprocess, sys, tempfile, zipfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import serve

IFC = """ISO-10303-21;
HEADER;FILE_DESCRIPTION((''),'2;1');FILE_NAME('m','',(''),(''),'','','');FILE_SCHEMA(('IFC4'));ENDSEC;
DATA;
#1=IFCPROJECT('0','',$,$,$,$,$,$,(#2));
#2=IFCUNITASSIGNMENT((#3));
#3=IFCSIUNIT(*,.LENGTHUNIT.,$,.METRE.);
#4=IFCSITE('0',$,$,$,$,$,$,$,.ELEMENT.,$,$,$,$,$);
#5=IFCBUILDING('0',$,$,$,$,$,$,$,.ELEMENT.,$,$,$);
#10=IFCDIRECTION((1.,0.,0.));
#11=IFCEXTRUDEDAREASOLID(#18,#10,#12,9.);
ENDSEC;
END-ISO-10303-21;
"""


def test_eas_position_must_be_axis2placement3d_and_unit_defects():
    e = {"ifc_header_ok": True, "ifc_schema": "IFC4", "ifc_buildings": 1,
         "ifc_projects": 1, "ifc_sites": 1, "ifc_project_units_ok": True,
         "ifc_length_unit_ok": True, "ifc_abstract": 0, "ifc_eas_bad_pos": 1,
         "ifc_eas_bad_first": ["#10 IFCDIRECTION"]}
    d = serve._hc_ifc_defects("model.ifc", e)
    assert any(x.startswith("C_IFC_GEOM:") and "IfcAxis2Placement3D" in x and "#10" in x for x in d), d
    e2 = dict(e, ifc_eas_bad_pos=0, ifc_building_bodies=0, ifc_building_count=1, ifc_geom_entities=1)
    d2 = serve._hc_ifc_defects("model.ifc", e2)
    assert not any(x.startswith("C_IFC_GEOM:") for x in d2)
    assert any(x.startswith("C_IFC_NO_BODY:") for x in d2), d2
    e3 = dict(e, ifc_eas_bad_pos=0, ifs_available=True, ifs_issues=618, ifs_first=["Attribute not optional"])
    assert any(x.startswith("C_IFC_SCHEMA:") and "618" in x for x in serve._hc_ifc_defects("model.ifc", e3))


def test_eas_position_dollar_is_optional_and_skipped():
    import re as _re
    # build the same IFC but with Position = $ (IFC4 OPTIONAL)
    ifc = IFC.replace("#11=IFCEXTRUDEDAREASOLID(#18,#10,#12,9.);",
                      "#11=IFCEXTRUDEDAREASOLID(#18,$,#12,9.);")
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "output"))
        with zipfile.ZipFile(os.path.join(d, "output", "submission.zip"), "w") as z:
            z.writestr("model.ifc", ifc)
        out = os.path.join(d, "snap.json")
        env = dict(os.environ, PLE_HC_IN=json.dumps({"out": out, "deliverables": ["submission.zip"]}))
        r = subprocess.run([sys.executable, "-c", serve.HC_PROBE_PY], cwd=d, env=env,
                           capture_output=True, text=True, timeout=180)
        assert r.returncode == 0, r.stderr[-300:]
        snap = json.load(open(out))
        rec = [v for k, v in snap["files"].items() if k.endswith("model.ifc")][0]
        assert rec.get("ifc_eas_bad_pos", 0) == 0, rec
        d2 = serve._hc_ifc_defects("model.ifc", dict(rec, ifs_available=False))
        assert not any(x.startswith("C_IFC_GEOM:") for x in d2), d2


def test_probe_flags_bad_eas_position():
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "output"))
        with zipfile.ZipFile(os.path.join(d, "output", "submission.zip"), "w") as z:
            z.writestr("model.ifc", IFC)
        out = os.path.join(d, "snap.json")
        env = dict(os.environ, PLE_HC_IN=json.dumps({"out": out, "deliverables": ["submission.zip"]}))
        r = subprocess.run([sys.executable, "-c", serve.HC_PROBE_PY], cwd=d, env=env,
                           capture_output=True, text=True, timeout=180)
        assert r.returncode == 0, r.stderr[-300:]
        snap = json.load(open(out))
        rec = [v for k, v in snap["files"].items() if k.endswith("model.ifc")][0]
        assert rec["ifc_eas_bad_pos"] == 1, rec
        spec = {"archive": "submission.zip", "files": [{"name": "model.ifc", "role": "ifc"}]}
        dd = serve.validate_contract(spec, snap)
        assert any(x.startswith("C_IFC_GEOM:") for x in dd), dd


if __name__ == "__main__":
    test_eas_position_must_be_axis2placement3d_and_unit_defects(); test_probe_flags_bad_eas_position(); test_eas_position_dollar_is_optional_and_skipped(); print("ok")
