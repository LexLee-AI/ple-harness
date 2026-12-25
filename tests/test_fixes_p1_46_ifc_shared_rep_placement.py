"""P1-46: IFC WR11 shared ShapeRepresentation + missing ObjectPlacement lint.

Batch AJ mep had only 5 EXPRESS violations (4 WR11 shared reps + 1 IfcSlab
without ObjectPlacement) yet scored 0.  These counters make analyze_ifc /
_hc_ifc_defects catch them before a plan-only self-stop.
"""
import os
import sys

os.environ.setdefault("MODEL_NAME", "deepseek-ai/DeepSeek-V3.2")
os.environ.setdefault("MODEL_BASE_URL", "https://example.invalid/v1")
os.environ.setdefault("MODEL_API_KEY", "dummy")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import serve  # noqa: E402

NS = {}
exec(serve._HC_PRELUDE, NS)
analyze_ifc = NS["analyze_ifc"]


def _model(shared=True, missing_placement=True):
    slab_place = "$" if missing_placement else "#5"
    wall_rep = "#21" if shared else "#34"
    slab_rep = "#21" if shared else "#33"
    wall_extra = "" if shared else "\n#34=IFCSHAPEREPRESENTATION(#22,'Body','SweptSolid',(#23));"
    return f"""ISO-10303-21;
HEADER;
FILE_DESCRIPTION(('ViewDefinition [CoordinationView]'),'2;1');
FILE_NAME('x.ifc','2026-12-25T00:00:00',(''),(''),'','','');
FILE_SCHEMA(('IFC4'));
ENDSEC;
DATA;
#1=IFCPROJECT('0000000000000000000001',$,'P',$,$,$,$,$,#40);
#2=IFCSITE('0000000000000000000002',$,'S',$,$,$,$,$,$,$,$,$,$);
#3=IFCBUILDING('0000000000000000000003',$,'B',$,$,#5,#20,$,$,$,$,$);
#5=IFCLOCALPLACEMENT($,#6);
#6=IFCAXIS2PLACEMENT3D(#7,$,$);
#7=IFCCARTESIANPOINT((0.,0.,0.));
#20=IFCPRODUCTDEFINITIONSHAPE($,$,(#21));
#21=IFCSHAPEREPRESENTATION(#22,'Body','SweptSolid',(#23));
#22=IFCGEOMETRICREPRESENTATIONCONTEXT($,'Model',3,1.E-5,#6,$);
#23=IFCEXTRUDEDAREASOLID(#24,#6,#25,1.);
#24=IFCRECTANGLEPROFILEDEF(.AREA.,$,$,1.,1.);
#25=IFCDIRECTION((0.,0.,1.));
#30=IFCSLAB('0000000000000000000004',$,'F',$,$,{slab_place},#31,$,$);
#31=IFCPRODUCTDEFINITIONSHAPE($,$,({slab_rep}));
#32=IFCWALL('0000000000000000000005',$,'W',$,$,#5,#33,$,$);
#33=IFCPRODUCTDEFINITIONSHAPE($,$,({wall_rep}));{wall_extra}
#40=IFCUNITASSIGNMENT((#41));
#41=IFCSIUNIT(*,.LENGTHUNIT.,$,.METRE.);
ENDSEC;
END-ISO-10303-21;
"""


def test_bad_model_is_caught():
    r = analyze_ifc(_model(shared=True, missing_placement=True).encode())
    assert r["ifc_shared_shape_rep_n"] == 1, r
    assert r["ifc_product_missing_placement_n"] == 1, r
    assert "#30 IFCSLAB" in r["ifc_product_missing_placement_first"][0]
    ds = serve._hc_ifc_defects("output/model.ifc", r)
    joined = "\n".join(ds)
    assert "WR11" in joined and "IfcShapeRepresentation" in joined
    assert "PlacementForShapeRepresentation" in joined and "#30 IFCSLAB" in joined
    assert "C_IFC_SCHEMA" in joined


def test_clean_model_has_zero_counts():
    r = analyze_ifc(_model(shared=False, missing_placement=False).encode())
    assert r["ifc_shared_shape_rep_n"] == 0, r
    assert r["ifc_product_missing_placement_n"] == 0, r
    ds = serve._hc_ifc_defects("output/model.ifc", r)
    joined = "\n".join(ds)
    assert "WR11" not in joined
    assert "PlacementForShapeRepresentation" not in joined


def test_selfstop_count_keys_include_new_checks():
    assert "ifc_shared_shape_rep_n" in serve.IFC_SELFSTOP_COUNT_KEYS
    assert "ifc_product_missing_placement_n" in serve.IFC_SELFSTOP_COUNT_KEYS


def test_orphan_shape_rep_is_wr11():
    text = _model(shared=False, missing_placement=False).replace(
        "ENDSEC;\nEND-ISO-10303-21;",
        "#50=IFCSHAPEREPRESENTATION(#22,'Body','SweptSolid',(#23));\n"
        "ENDSEC;\nEND-ISO-10303-21;")
    r = analyze_ifc(text.encode())
    assert r["ifc_shared_shape_rep_n"] == 1, r
    assert "orphan" in r["ifc_shared_shape_rep_first"][0]
    joined = "\n".join(serve._hc_ifc_defects("output/model.ifc", r))
    assert "WR11" in joined and "orphan" in joined
