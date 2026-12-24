"""P1-36-4: catch malformed STEP entity class lines (e.g. `IFCEXTRUDEDAREA solid`).

Data-center batch AA final file wrote 7 lines like
`#24=IFCEXTRUDEDAREA solid(...)`; analyze_ifc silently dropped them (ifc_eas=0)
and only surfaced generic C_IFC_GEOM.  Surface the bad line numbers directly,
and make the standalone IFC hint use a pure-Python static check when the task
container lacks ifcopenshell.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import serve  # noqa: E402

_NS = {"__name__": "hc_probe_test"}
exec(compile(serve.HC_PROBE_PY, "hc_probe.py", "exec"), _NS)  # noqa: S102
analyze_ifc = _NS["analyze_ifc"]

BAD = (
    "ISO-10303-21;\n"
    "HEADER;\n"
    "FILE_DESCRIPTION(('ViewDefinition[DesignTransferView]'),'2;1');\n"
    "FILE_NAME('/dev/null','2026-07-26T23:00:16+00:00',(''),(''),'x','x','x');\n"
    "FILE_SCHEMA(('IFC4'));\n"
    "ENDSEC;\n"
    "DATA;\n"
    "#1=IFCBUILDING('1',$,'DH_P1',$,$,$,$,$,$,$,$,$);\n"
    "#2=IFCEXTRUDEDAREA solid(#3,#4,#5,9.0);\n"
    "#3=IFCRECTANGLEPROFILEDEF(.AREA.,$,$,2.0,3.0);\n"
    "#4=IFCAXIS2PLACEMENT3D(#6,$,$);\n"
    "#5=IFCDIRECTION((0.,0.,1.));\n"
    "#6=IFCCARTESIANPOINT((0.,0.,0.));\n"
    "ENDSEC;\n"
    "END-ISO-10303-21;\n"
)


def test_bad_entity_class_line_reported_with_line_number():
    rec = analyze_ifc(BAD.encode("latin1"))
    assert rec["ifc_bad_entity_class_n"] == 1, rec
    assert "第 9 行" in rec["ifc_bad_entity_class_first"][0], rec
    assert "IFCEXTRUDEDAREA solid" in rec["ifc_bad_entity_class_first"][0], rec
    defects = serve._hc_ifc_defects("model.ifc", rec)
    joined = "\n".join(defects)
    assert "C_IFC_BAD" in joined, defects
    assert "实体类名语法非法" in joined and "IFCEXTRUDEDAREA solid" in joined, defects
    assert "IFCEXTRUDEDAREASOLID" in joined, defects


def test_valid_entity_class_lines_not_flagged():
    good = (
        BAD.replace("#2=IFCEXTRUDEDAREA solid(#3,#4,#5,9.0);",
                    "#2=IFCEXTRUDEDAREASOLID(#3,#4,#5,9.0);")
        # whitespace before an existing `(` is not a class-name error
        + "#7=IFCPRODUCTDEFINITIONSHAPE ($,$,(#8));\n"
        # a malformed-looking token inside a quoted string is not an entity line
        + "#8=IFCPROPERTYSINGLEVALUE('note',$,IFCLABEL('IFCEXTRUDEDAREA solid('),$);\n"
    )
    rec = analyze_ifc(good.encode("latin1"))
    assert rec["ifc_bad_entity_class_n"] == 0, rec
    assert not any("实体类名语法非法" in d
                   for d in serve._hc_ifc_defects("model.ifc", rec))


def test_standalone_hint_static_fallback_and_hard_rules():
    h = serve.HC_IFC_STEP_STANDALONE_HINT
    for s in (
        "DO NOT install it",
        "sum(1 for l in lines if l.strip()=='ENDSEC;') >= 2",
        "bad entity lines",
        "IFCEXTRUDEDAREA solid",
        "NEVER put `#` comment lines inside DATA",
        "TWO `ENDSEC;` lines total",
        "Never write `$(`",
        "distinct 22-char GUIDs",
    ):
        assert s in h, s
    assert "COPYABLE IFC4 templates" not in h
    assert "python3 output/solution.py" not in h


if __name__ == "__main__":
    test_bad_entity_class_line_reported_with_line_number()
    test_valid_entity_class_lines_not_flagged()
    test_standalone_hint_static_fallback_and_hard_rules()
    print("ok")