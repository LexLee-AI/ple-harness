"""P1-37: STEP line balance / stray `#` lines / GlobalId missing + no-write lint.

Evidence:
- Batch AB kit0 data-center showed analyze_ifc falsely flagged IFCPROJECT as
  `ifc_rep_bad` because IFCPROJECT attr 7 is RepresentationContexts, not
  IfcProduct.Representation.
- Batch AC kit0 data-center wrote 32 lines with unbalanced parentheses and no
  `);` (e.g. `#31=IFCPROPERTYSINGLEVALUE(...,$;`) plus 9 illegal `#DH_P1` /
  `#GEN` comment-like lines inside DATA -> grader no_body.
- Batch AB kit2 offset used 117 bare `m.create_entity("Ifc...")` calls with no
  GlobalId -> 234 `Attribute not optional` schema violations.
- Batch AB kit1 mep wrote a 906-line solution.py with zero `.write(` calls and
  exited rc=0 -> grader ERR_NO_OUTPUT.
"""
import json
import os
import subprocess
import sys
import tempfile

os.environ.setdefault("MODEL_NAME", "deepseek-ai/DeepSeek-V3.2")
os.environ.setdefault("MODEL_BASE_URL", "https://example.invalid/v1")
os.environ.setdefault("MODEL_API_KEY", "dummy")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import serve  # noqa: E402

_NS = {"__name__": "hc_probe_test"}
exec(compile(serve.HC_PROBE_PY, "hc_probe.py", "exec"), _NS)  # noqa: S102
analyze_ifc = _NS["analyze_ifc"]

GOOD = """ISO-10303-21;
HEADER;
FILE_DESCRIPTION(('ViewDefinition [CoordinationView]'),'2;1');
FILE_NAME('m.ifc','2026-01-01T00:00:00',(''),(''),'','','');
FILE_SCHEMA(('IFC4'));
ENDSEC;
DATA;
#1=IFCPROJECT('0CCCCCCCCCCCCCCCCCCCCC',$,'p',$,$,$,$,(#10),#5);
#2=IFCSIUNIT(*,.LENGTHUNIT.,$,.METRE.);
#3=IFCSIUNIT(*,.AREAUNIT.,$,.SQUARE_METRE.);
#4=IFCSIUNIT(*,.VOLUMEUNIT.,$,.CUBIC_METRE.);
#5=IFCUNITASSIGNMENT((#3,#4,#2));
#6=IFCCARTESIANPOINT((0.,0.,0.));
#7=IFCDIRECTION((0.,0.,1.));
#8=IFCDIRECTION((1.,0.,0.));
#9=IFCAXIS2PLACEMENT3D(#6,#7,#8);
#10=IFCGEOMETRICREPRESENTATIONCONTEXT($,'Model',3,1.E-05,#9,$);
#11=IFCGEOMETRICREPRESENTATIONSUBCONTEXT('Body','Model',*,*,*,*,#10,$,.MODEL_VIEW.,$);
#12=IFCSITE('0AAAAAAAAAAAAAAAAAAAAA',$,'SITE',$,$,$,$,$,$,$,$,$,$,$,$,$);
#13=IFCRELAGGREGATES('0AGGREGATES00000000001',$,$,$,#1,(#12));
#14=IFCBUILDING('0BBBBBBBBBBBBBBBBBBBBB',$,'EX_DH1',$,$,$,#22,$,$,$,$,$);
#15=IFCRELAGGREGATES('0AGGREGATES00000000002',$,$,$,#12,(#14));
#16=IFCRECTANGLEPROFILEDEF(.AREA.,$,$,10.0,10.0);
#17=IFCEXTRUDEDAREASOLID(#16,#9,#7,4.0);
#18=IFCSHAPEREPRESENTATION(#11,'Body','SweptSolid',(#17));
#19=IFCPRODUCTDEFINITIONSHAPE($,$,(#18));
#20=IFCPROPERTYSET('0PSET0000000000000000',$,'P',$,(#21));
#21=IFCPROPERTYSINGLEVALUE('Height',$,IFCLABEL('note #DH_P1 not a comment'),$);
#22=IFCPRODUCTDEFINITIONSHAPE($,$,(#18));
#23=IFCRELDEFINESBYPROPERTIES('0RELDEFPROPS0000000001',$,$,$,(#14),#20);
ENDSEC;
END-ISO-10303-21;
"""


def _good_rec():
    return analyze_ifc(GOOD.encode("latin1"))


def test_ifcproject_context_is_not_flagged_as_representation():
    rec = _good_rec()
    assert rec["ifc_rep_bad"] == 0, rec
    assert rec["ifc_guid_bad"] == 0, rec
    assert rec["ifc_paren_bad_n"] == 0, rec
    assert not any("IFCPROJECT Representation" in x
                   for x in (rec.get("ifc_rep_bad_first") or [])), rec

    # A building whose Representation points at a non-PDS is still flagged.
    bad = GOOD.replace(
        "#14=IFCBUILDING('0BBBBBBBBBBBBBBBBBBBBB',$,'EX_DH1',$,$,$,#22,$,$,$,$,$);",
        "#14=IFCBUILDING('0BBBBBBBBBBBBBBBBBBBBB',$,'EX_DH1',$,$,$,#21,$,$,$,$,$);")
    e = analyze_ifc(bad.encode("latin1"))
    assert e["ifc_rep_bad"] == 1, e
    assert "IFCBUILDING Representation->#21" in e["ifc_rep_bad_first"][0], e
    assert "IFCPROJECT" not in e["ifc_rep_bad_first"][0], e


def test_step_line_paren_balance_and_stray_hash_lines_aggregated():
    bad = GOOD.replace(
        "#21=IFCPROPERTYSINGLEVALUE('Height',$,IFCLABEL('note #DH_P1 not a comment'),$);",
        "#21=IFCPROPERTYSINGLEVALUE('Height',$,IFCLABEL('Height'),$;\n"
        "#DH_P1: data hall (illegal comment-like line)\n"
        "#GEN: generator (illegal comment-like line)\n"
        "# ==== section ====")
    assert bad != GOOD
    rec = analyze_ifc(bad.encode("latin1"))
    assert rec["ifc_paren_bad_n"] == 1, rec
    assert "第 " in rec["ifc_paren_bad_first"][0]
    assert "IFCPROPERTYSINGLEVALUE" in rec["ifc_paren_bad_first"][0]
    assert rec["ifc_hash_junk_n"] == 3, rec
    joined = " ".join(rec["ifc_hash_junk_first"])
    assert "#DH_P1" in joined and "#GEN" in joined and "# ====" in joined, rec
    dd = serve._hc_ifc_defects("model.ifc", rec)
    j = "\n".join(dd)
    assert "括号不平衡" in j and "`);`" in j, dd
    assert "不是合法的 `#<数字>=`" in j and "#DH_P1" in j, dd


def test_globalid_missing_flagged_in_step_file():
    bad = GOOD.replace(
        "#14=IFCBUILDING('0BBBBBBBBBBBBBBBBBBBBB',$,'EX_DH1'",
        "#14=IFCBUILDING($,$,'EX_DH1'", 1)
    rec = analyze_ifc(bad.encode("latin1"))
    assert rec["ifc_missing_globalid_n"] == 1, rec
    assert "IFCBUILDING 缺 GlobalId" in rec["ifc_missing_globalid_first"][0], rec
    dd = serve._hc_ifc_defects("model.ifc", rec)
    assert any(d.startswith("C_IFC_SCHEMA:") and "缺 GlobalId" in d for d in dd), dd


def test_solution_missing_globalid_scanner_and_prompt_format():
    src = (
        "import ifcopenshell\n"
        "m = ifcopenshell.file(schema='IFC4')\n"
        "a = m.create_entity('IfcSanitaryTerminal')\n"
        "b = m.create_entity('IfcFurniture', Name='rack')\n"
        "c = m.create_entity('IfcCartesianPoint', Coordinates=(0.0, 0.0, 0.0))\n"
        "d = m.create_entity('IfcColumn', GlobalId='0BBBBBBBBBBBBBBBBBBBBB')\n"
        "e = m.create_entity('IfcRelAggregates', GlobalId=ifcopenshell.guid.new())\n"
        "f = m.create_entity('IfcBuilding', '0BBBBBBBBBBBBBBBBBBBBB')\n"
    )
    with tempfile.TemporaryDirectory() as td:
        sp = os.path.join(td, "solution.py")
        open(sp, "w").write(src)
        ns = {"__name__": "ifc_run_test"}
        exec(compile(serve.HC_IFC_RUN_PY, "hc_ifc_run.py", "exec"), ns)  # noqa: S102
        hits = ns["_scan_bad_ifc_missing_globalid"](sp)
    assert len(hits) == 2, hits
    assert [h[1] for h in hits] == ["IfcSanitaryTerminal", "IfcFurniture"], hits
    msg = "\n".join(serve._hc_ifc_run_defects({
        "script": "output/solution.py", "ok": False, "rc": 1, "sec": 0.2,
        "stderr_tail": "Attribute not optional",
        "bad_ifc_missing_globalid": hits,
    }))
    assert "缺 `GlobalId=ifcopenshell.guid.new()`" in msg, msg
    assert "IfcSanitaryTerminal" in msg and "IfcFurniture" in msg, msg
    assert "Attribute not optional" in msg, msg


def _run_probe(src):
    with tempfile.TemporaryDirectory() as td:
        open(os.path.join(td, "solution.py"), "w").write(src)
        cfg = {"script": "solution.py", "timeout": 30, "expect_ifc": True,
               "out": os.path.join(td, "out.json")}
        env = dict(os.environ, PLE_HC_IN=json.dumps(cfg))
        r = subprocess.run([sys.executable, "-c", serve.HC_IFC_RUN_PY], cwd=td,
                           env=env, capture_output=True, text=True, timeout=120)
        assert r.returncode == 0, r.stderr[-500:]
        return json.load(open(os.path.join(td, "out.json")))["ifc_run"]


def test_no_write_call_pre_diagnostic_in_no_output():
    ir = _run_probe("print('only checking, no file written')\n")
    assert ir.get("no_write_call") is True, ir
    assert ir.get("script_has_write") is False, ir
    assert "no output" in str(ir.get("error") or ""), ir
    d = serve._hc_ifc_run_defects(ir)
    assert len(d) == 1 and d[0].startswith("C_IFC_NO_OUTPUT:"), d
    assert "全文未出现 `.write(`" in d[0], d
    assert "model.write(sys.argv[1])" in d[0], d

    ir2 = _run_probe(
        "import sys\nopen(sys.argv[1], 'w').write('ISO-10303-21;\\n')\n")
    assert ir2.get("no_write_call") is False, ir2
    assert ir2.get("script_has_write") is True, ir2


def test_hints_carry_new_step_and_globalid_rules():
    h = serve.HC_IFC_STEP_STANDALONE_HINT
    for s in (
        "balanced parentheses and end with `);`",
        "IFCPROPERTYSINGLEVALUE",
        "#DH_P1",
        "GlobalId is mandatory",
        "unbalanced/end lines",
        "non-entity lines",
    ):
        assert s in h, s
    h2 = serve.HC_IFC_API_HINT
    for s in (
        "GlobalId is REQUIRED on every IfcRoot entity",
        "GlobalId=ifcopenshell.guid.new()",
        "IfcSanitaryTerminal",
        "model.write(sys.argv[1])",
        "C_IFC_NO_OUTPUT",
    ):
        assert s in h2, s


if __name__ == "__main__":
    test_ifcproject_context_is_not_flagged_as_representation()
    test_step_line_paren_balance_and_stray_hash_lines_aggregated()
    test_globalid_missing_flagged_in_step_file()
    test_solution_missing_globalid_scanner_and_prompt_format()
    test_no_write_call_pre_diagnostic_in_no_output()
    test_hints_carry_new_step_and_globalid_rules()
    print("ok")