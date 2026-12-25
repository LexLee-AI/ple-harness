"""P1-46: IFC WR11 shared ShapeRepresentation + missing ObjectPlacement lint.

Post-merge QA (R204, Issue #4 comment 8071326854) found three blockers:
B1 valid shared MappingOrigin falsely flagged WR11; B2 only 34/155 concrete
IfcProduct subtypes were covered; B3 the clean fixture itself had a PDS->PDS
reference.  This file locks the corrected behavior.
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
    if shared:
        wall_rep = "#21"
        slab_rep = "#21"
        wall_extra = ""
        slab_extra = ""
    else:
        wall_rep = "#34"
        slab_rep = "#35"
        wall_extra = "\n#34=IFCSHAPEREPRESENTATION(#22,'Body','SweptSolid',(#23));"
        slab_extra = "\n#35=IFCSHAPEREPRESENTATION(#22,'Body','SweptSolid',(#23));"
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
#31=IFCPRODUCTDEFINITIONSHAPE($,$,({slab_rep}));{slab_extra}
#32=IFCWALL('0000000000000000000005',$,'W',$,$,#5,#33,$,$);
#33=IFCPRODUCTDEFINITIONSHAPE($,$,({wall_rep}));{wall_extra}
#40=IFCUNITASSIGNMENT((#41));
#41=IFCSIUNIT(*,.LENGTHUNIT.,$,.METRE.);
#80=IFCRELAGGREGATES('0000000000000000000080',$,$,$,#1,(#2));
#81=IFCRELAGGREGATES('0000000000000000000081',$,$,$,#2,(#3));
ENDSEC;
END-ISO-10303-21;
"""


def _append_before_end(text, extra):
    return text.replace("ENDSEC;\nEND-ISO-10303-21;", extra + "\nENDSEC;\nEND-ISO-10303-21;")


def _validate_statements(text):
    try:
        import ifcopenshell
        import ifcopenshell.validate
    except Exception:
        return None
    f = ifcopenshell.file.from_string(text)
    log = ifcopenshell.validate.json_logger()
    ifcopenshell.validate.validate(f, logger=log, express_rules=True)
    return [str(x.get("message")) for x in log.statements]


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
    assert r["ifc_pds_bad"] == 0, r
    assert r["ifc_rep_bad"] == 0, r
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
    text = _append_before_end(
        _model(shared=False, missing_placement=False),
        "#50=IFCSHAPEREPRESENTATION(#22,'Body','SweptSolid',(#23));")
    r = analyze_ifc(text.encode())
    assert r["ifc_shared_shape_rep_n"] == 1, r
    assert "orphan" in r["ifc_shared_shape_rep_first"][0]
    joined = "\n".join(serve._hc_ifc_defects("output/model.ifc", r))
    assert "WR11" in joined and "orphan" in joined


def test_valid_shared_mapping_origin_not_wr11():
    """QA B1: two IfcRepresentationMap may share MappingOrigin; only their
    MappedRepresentation refs are relevant and each rep is legitimately used."""
    text = _append_before_end(
        _model(shared=False, missing_placement=False),
        "#60=IFCAXIS2PLACEMENT3D(#7,$,$);\n"
        "#61=IFCSHAPEREPRESENTATION(#22,'Body','SweptSolid',(#23));\n"
        "#62=IFCSHAPEREPRESENTATION(#22,'Body','SweptSolid',(#23));\n"
        "#63=IFCREPRESENTATIONMAP(#60,#61);\n"
        "#64=IFCREPRESENTATIONMAP(#60,#62);")
    r = analyze_ifc(text.encode())
    assert r["ifc_shared_shape_rep_n"] == 0, r
    assert r["ifc_pds_bad"] == 0, r
    assert r["ifc_rep_bad"] == 0, r
    joined = "\n".join(serve._hc_ifc_defects("output/model.ifc", r))
    assert "WR11" not in joined
    msgs = _validate_statements(text)
    assert msgs is None or msgs == [], msgs


def test_missing_placement_pipe_segment_is_caught():
    """QA B2: IfcPipeSegment is a concrete IfcProduct subtype (previously absent)."""
    text = _append_before_end(
        _model(shared=False, missing_placement=False),
        "#70=IFCPIPESEGMENT('0000000000000000000070',$,'Pipe',$,$,$,#71,$,$);\n"
        "#71=IFCPRODUCTDEFINITIONSHAPE($,$,(#72));\n"
        "#72=IFCSHAPEREPRESENTATION(#22,'Body','SweptSolid',(#23));")
    r = analyze_ifc(text.encode())
    assert r["ifc_product_missing_placement_n"] == 1, r
    assert "#70 IFCPIPESEGMENT" in r["ifc_product_missing_placement_first"][0], r


def test_b4_pds_plus_repmap_is_wr11():
    text = _append_before_end(
        _model(shared=False, missing_placement=False),
        "#60=IFCAXIS2PLACEMENT3D(#7,$,$);\n"
        "#63=IFCREPRESENTATIONMAP(#60,#21);")
    r = analyze_ifc(text.encode())
    assert r["ifc_shared_shape_rep_n"] == 1, r
    assert "pds=1 rm=1 sa=0" in r["ifc_shared_shape_rep_first"][0], r
    msgs = _validate_statements(text)
    assert msgs is None or len(msgs) == 1, msgs


def test_b4_two_repmaps_sharing_rep_is_wr11():
    text = _append_before_end(
        _model(shared=False, missing_placement=False),
        "#60=IFCAXIS2PLACEMENT3D(#7,$,$);\n"
        "#61=IFCSHAPEREPRESENTATION(#22,'Body','SweptSolid',(#23));\n"
        "#63=IFCREPRESENTATIONMAP(#60,#61);\n"
        "#64=IFCREPRESENTATIONMAP(#60,#61);")
    r = analyze_ifc(text.encode())
    assert r["ifc_shared_shape_rep_n"] == 1, r
    assert "pds=0 rm=2 sa=0" in r["ifc_shared_shape_rep_first"][0], r
    msgs = _validate_statements(text)
    assert msgs is None or len(msgs) == 2, msgs


def test_b4_pds_plus_shapeaspect_is_wr11():
    text = _append_before_end(
        _model(shared=False, missing_placement=False),
        "#65=IFCSHAPEASPECT((#21),$,$,.F.,#20);")
    r = analyze_ifc(text.encode())
    assert r["ifc_shared_shape_rep_n"] == 1, r
    assert "pds=1 rm=0 sa=1" in r["ifc_shared_shape_rep_first"][0], r
    msgs = _validate_statements(text)
    assert msgs is None or len(msgs) == 1, msgs


def test_b4_xor_valid_single_shapeaspect_three_owners_two_pds_one_rm():
    base = _model(shared=False, missing_placement=False)
    # Exactly one ShapeAspect owner, no PDS/RepMap owner.
    t1 = _append_before_end(
        base,
        "#66=IFCSHAPEREPRESENTATION(#22,'Body','SweptSolid',(#23));\n"
        "#65=IFCSHAPEASPECT((#66),$,$,.F.,#20);")
    r1 = analyze_ifc(t1.encode())
    assert r1["ifc_shared_shape_rep_n"] == 0, r1
    assert _validate_statements(t1) in (None, [])
    # Three valid owners: XOR(true,true,true) is true.
    t2 = _append_before_end(
        base,
        "#60=IFCAXIS2PLACEMENT3D(#7,$,$);\n"
        "#63=IFCREPRESENTATIONMAP(#60,#21);\n"
        "#65=IFCSHAPEASPECT((#21),$,$,.F.,#20);")
    r2 = analyze_ifc(t2.encode())
    assert r2["ifc_shared_shape_rep_n"] == 0, r2
    assert _validate_statements(t2) in (None, [])
    # Counterintuitive XOR case: 2 PDS + 1 RepMap => (F ^ T ^ F)=true, schema-valid.
    t3_base = base.replace(
        "#33=IFCPRODUCTDEFINITIONSHAPE($,$,(#34));\n"
        "#34=IFCSHAPEREPRESENTATION(#22,'Body','SweptSolid',(#23));",
        "#33=IFCPRODUCTDEFINITIONSHAPE($,$,(#21));")
    t3 = _append_before_end(
        t3_base,
        "#60=IFCAXIS2PLACEMENT3D(#7,$,$);\n"
        "#63=IFCREPRESENTATIONMAP(#60,#21);")
    r3 = analyze_ifc(t3.encode())
    assert r3["ifc_shared_shape_rep_n"] == 0, r3
    assert _validate_statements(t3) in (None, [])


def test_rep_idx_covers_all_concrete_ifcproduct_subtypes():
    """QA B2: schema-generated coverage, no non-product typo keys."""
    idx = NS["_HC_IFC_REP_IDX"]
    assert len(idx) == 155, len(idx)
    assert set(idx.values()) == {6}
    assert "IFCSTOREY" not in idx and "IFCENERGYDEVICE" not in idx
    for name in ("IFCPIPESEGMENT", "IFCPIPEFITTING", "IFCAIRTERMINAL", "IFCVALVE",
                 "IFCPUMP", "IFCDUCTSEGMENT", "IFCBEAMSTANDARDCASE",
                 "IFCCOLUMNSTANDARDCASE", "IFCCHIMNEY", "IFCWALL"):
        assert name in idx, name
    try:
        from ifcopenshell import ifcopenshell_wrapper as _w
    except Exception:
        return
    sch = _w.schema_by_name("IFC4")
    prod = sch.declaration_by_name("IfcProduct")
    got = set()

    def _walk(d):
        for sub in d.subtypes() or []:
            _walk(sub)
            if not sub.is_abstract():
                got.add(sub.name().upper())

    _walk(prod)
    assert set(idx) == got, (set(idx) ^ got)


def main():
    test_bad_model_is_caught()
    test_clean_model_has_zero_counts()
    test_selfstop_count_keys_include_new_checks()
    test_orphan_shape_rep_is_wr11()
    test_valid_shared_mapping_origin_not_wr11()
    test_missing_placement_pipe_segment_is_caught()
    test_b4_pds_plus_repmap_is_wr11()
    test_b4_two_repmaps_sharing_rep_is_wr11()
    test_b4_pds_plus_shapeaspect_is_wr11()
    test_b4_xor_valid_single_shapeaspect_three_owners_two_pds_one_rm()
    test_rep_idx_covers_all_concrete_ifcproduct_subtypes()
    print("ok")


if __name__ == "__main__":
    main()
