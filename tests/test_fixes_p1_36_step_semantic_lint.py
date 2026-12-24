"""P1-36-2: M6 STEP semantic lint for standalone IFC deliverables.

Covers the three batch Y data-center defects that slipped past the earlier
structural lint: duplicated spatial GlobalIds, `$(#...)` null/list syntax,
and IfcRelDefinesByProperties.RelatingPropertyDefinition pointing at an
IfcRelAggregates instead of a property set.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import serve  # noqa: E402

_NS = {"__name__": "hc_probe_test"}
exec(compile(serve.HC_PROBE_PY, "hc_probe.py", "exec"), _NS)  # noqa: S102
analyze_ifc = _NS["analyze_ifc"]


IFC_OK = """ISO-10303-21;
HEADER;
FILE_SCHEMA(('IFC4'));
ENDSEC;
DATA;
#1=IFCPROJECT('0CCCCCCCCCCCCCCCCCCCCC',$,'dcbim_p6_002',$,$,$,$,$,#5);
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
#16=IFCCARTESIANPOINTLIST2D(((0.,0.),(10.,0.),(10.,10.),(0.,10.),(0.,0.)));
#17=IFCINDEXEDPOLYCURVE(#16,(IFCLINEINDEX((1,2,3,4,5,1))),$);
#18=IFCARBITRARYCLOSEDPROFILEDEF(.AREA.,$,#17);
#19=IFCAXIS2PLACEMENT3D(#6,#7,#8);
#20=IFCEXTRUDEDAREASOLID(#18,#19,#7,4.);
#21=IFCSHAPEREPRESENTATION(#11,'Body','SweptSolid',(#20));
#22=IFCPRODUCTDEFINITIONSHAPE($,$,(#21));
#23=IFCPROPERTYSET('0PSET00000000000000000',$,'P',$,(#24));
#24=IFCPROPERTYSINGLEVALUE('Height',$,$,IFCINTEGER(4));
#25=IFCRELDEFINESBYPROPERTIES('0RELDEFPROPS0000000001',$,$,$,(#14),#23);
#26=IFCSPACE('0SPACE0000000000000001',$,'ROOM',$,$,$,#22,$,$);
ENDSEC;
END-ISO-10303-21;
"""


def test_valid_model_has_no_new_defects():
    e = analyze_ifc(IFC_OK.encode())
    assert e["ifc_guid_bad"] == 0, e
    assert e["ifc_guid_dup"] == 0, e
    assert e["ifc_rel_pset_bad"] == 0, e
    assert e["ifc_bad_ref_line"] == 0, e
    dd = serve._hc_ifc_defects("model.ifc", e)
    assert not any("GlobalId 重复" in d for d in dd), dd
    assert not any("RelatingPropertyDefinition" in d for d in dd), dd


def test_duplicate_spatial_globalid_flagged():
    bad = IFC_OK.replace(
        "#12=IFCSITE('0AAAAAAAAAAAAAAAAAAAAA',$,'SITE'",
        "#12=IFCSITE('0BBBBBBBBBBBBBBBBBBBBB',$,'SITE'",
    )
    e = analyze_ifc(bad.encode())
    assert e["ifc_guid_dup"] == 1, e
    assert "IFCBUILDING GlobalId='0BBBBBBBBBBBBBBBBBBBBB'" in e["ifc_guid_dup_first"][0], e
    assert "与 #12 重复" in e["ifc_guid_dup_first"][0], e
    dd = serve._hc_ifc_defects("model.ifc", e)
    assert any(d.startswith("C_IFC_SCHEMA:") and "GlobalId 重复" in d for d in dd), dd


def test_dollar_paren_null_list_flagged():
    bad = IFC_OK.replace(
        "#23=IFCPROPERTYSET('0PSET00000000000000000',$,'P',$,(#24));",
        "#23=IFCPROPERTYSET('0PSET00000000000000000',$,'P',$(#24));",
    )
    assert bad != IFC_OK
    e = analyze_ifc(bad.encode())
    assert e["ifc_bad_ref_line"] > 0, e
    assert "$(#24)" in e["ifc_bad_ref"], e
    dd = serve._hc_ifc_defects("model.ifc", e)
    assert any(d.startswith("C_IFC_BAD:") and "非法实体引用" in d for d in dd), dd


def test_rel_defines_by_properties_bad_target_flagged():
    bad = IFC_OK.replace(
        "#25=IFCRELDEFINESBYPROPERTIES('0RELDEFPROPS0000000001',$,$,$,(#14),#23);",
        "#25=IFCRELDEFINESBYPROPERTIES('0RELDEFPROPS0000000001',$,$,$,(#14),#13);",
    )
    e = analyze_ifc(bad.encode())
    assert e["ifc_rel_pset_bad"] == 1, e
    assert "RelatingPropertyDefinition->#13 IFCRELAGGREGATES" in e["ifc_rel_pset_bad_first"][0], e
    dd = serve._hc_ifc_defects("model.ifc", e)
    assert any(d.startswith("C_IFC_SCHEMA:") and "RelatingPropertyDefinition" in d for d in dd), dd


def test_rel_defines_by_properties_ifcspace_target_flagged():
    bad = IFC_OK.replace(
        "#25=IFCRELDEFINESBYPROPERTIES('0RELDEFPROPS0000000001',$,$,$,(#14),#23);",
        "#25=IFCRELDEFINESBYPROPERTIES('0RELDEFPROPS0000000001',$,$,$,(#14),#26);",
    )
    assert bad != IFC_OK
    e = analyze_ifc(bad.encode())
    assert e["ifc_rel_pset_bad"] == 1, e
    assert "RelatingPropertyDefinition->#26 IFCSPACE" in e["ifc_rel_pset_bad_first"][0], e
    dd = serve._hc_ifc_defects("model.ifc", e)
    assert any(d.startswith("C_IFC_SCHEMA:") and "RelatingPropertyDefinition" in d
               and "IFCSPACE" in d for d in dd), dd


def test_rel_defines_by_properties_quantity_set_allowed():
    good = IFC_OK.replace(
        "#23=IFCPROPERTYSET('0PSET00000000000000000',$,'P',$,(#24));",
        "#23=IFCELEMENTQUANTITY('0PSET00000000000000000',$,'Q',$,.,(#24));",
    )
    assert good != IFC_OK
    e = analyze_ifc(good.encode())
    assert e["ifc_rel_pset_bad"] == 0, e


def test_rel_defines_by_properties_permeable_covering_allowed():
    good = IFC_OK.replace(
        "#23=IFCPROPERTYSET('0PSET00000000000000000',$,'P',$,(#24));",
        "#23=IFCPERMEABLECOVERINGPROPERTIES('0PSET00000000000000000',$,'PC',$,.WINDOW.,.LEFT.,.LEFT.,0.1,0.05,$);",
    )
    assert good != IFC_OK
    e = analyze_ifc(good.encode())
    assert e["ifc_rel_pset_bad"] == 0, e
    dd = serve._hc_ifc_defects("model.ifc", e)
    assert not any("RelatingPropertyDefinition" in d for d in dd), dd


if __name__ == "__main__":
    test_valid_model_has_no_new_defects()
    test_duplicate_spatial_globalid_flagged()
    test_dollar_paren_null_list_flagged()
    test_rel_defines_by_properties_bad_target_flagged()
    test_rel_defines_by_properties_ifcspace_target_flagged()
    test_rel_defines_by_properties_quantity_set_allowed()
    test_rel_defines_by_properties_permeable_covering_allowed()
    print("ok")
