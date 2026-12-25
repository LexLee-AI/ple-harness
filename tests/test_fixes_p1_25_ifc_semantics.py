"""P1-25 follow-up: flag IfcProduct.Representation pointing at non-IfcProductDefinitionShape."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import serve  # noqa: E402

_NS = {"__name__": "hc_probe_test"}
exec(compile(serve.HC_PROBE_PY, "hc_probe.py", "exec"), _NS)  # noqa: S102
analyze_ifc = _NS["analyze_ifc"]


IFC_BAD_REP = """ISO-10303-21;
HEADER;
FILE_SCHEMA(('IFC4'));
ENDSEC;
DATA;
#1=IFCPROJECT('0CCCCCCCCCCCCCCCCCCCCC',$,'dcbim_p6_002',$,$,$,$,$,#5);
#2=IFCSIUNIT(*,.LENGTHUNIT.,$,.METRE.);
#3=IFCSIUNIT(*,.AREAUNIT.,$,.SQUARE_METRE.);
#4=IFCSIUNIT(*,.VOLUMEUNIT.,$,.CUBIC_METRE.);
#5=IFCUNITASSIGNMENT((#3,#4,#2));
#10=IFCGEOMETRICREPRESENTATIONCONTEXT($,'Model',3,1.E-05,#9,$);
#11=IFCGEOMETRICREPRESENTATIONSUBCONTEXT('Body','Model',*,*,*,*,#10,$,.MODEL_VIEW.,$);
#12=IFCSITE('0AAAAAAAAAAAAAAAAAAAAA',$,'SITE',$,$,$,$,$,$,$,$,$,$,$,$,$);
#13=IFCRELAGGREGATES('0AGGREGATES00000000001',$,$,$,#1,(#12));
#14=IFCBUILDING('0BBBBBBBBBBBBBBBBBBBBB',$,'EX_DH1',$,$,$,#26,$,$,$,$,$);
#15=IFCRELAGGREGATES('0AGGREGATES00000000002',$,$,$,#12,(#14));
#16=IFCCARTESIANPOINTLIST2D(((0.,0.),(10.,0.),(10.,10.),(0.,10.),(0.,0.)));
#17=IFCINDEXEDPOLYCURVE(#16,(IFCLINEINDEX((1,2,3,4,5,1))),$);
#18=IFCARBITRARYCLOSEDPROFILEDEF(.AREA.,$,#17);
#19=IFCAXIS2PLACEMENT3D((5.,5.,0.),(1.,0.,0.),(0.,0.,1.));
#20=IFCEXTRUDEDAREASOLID(#18,#19,#7,4.);
#21=IFCSHAPEREPRESENTATION(#11,'Body','SweptSolid',(#20));
#22=IFCPRODUCTDEFINITIONSHAPE($,$,(#21));
#26=IFCINDEXEDPOLYCURVE(#16,(IFCLINEINDEX((1,2,3,4,5,1))),$);
#7=IFCDIRECTION((0.,0.,1.));
#9=IFCAXIS2PLACEMENT3D(#6,#7,#8);
#6=IFCCARTESIANPOINT((0.,0.,0.));
#8=IFCDIRECTION((1.,0.,0.));
ENDSEC;
END-ISO-10303-21;
"""


def main():
    # Bad: Representation -> IfcIndexedPolyCurve (the batch O data-center bug).
    e = analyze_ifc(IFC_BAD_REP.encode())
    assert e["ifc_rep_bad"] == 1, e
    assert "IFCBUILDING Representation->#26 IFCINDEXEDPOLYCURVE" in e["ifc_rep_bad_first"][0], e
    assert "第 15 行" in e["ifc_rep_bad_first"][0], e
    assert e["ifc_guid_bad"] == 0, e
    dd = serve._hc_ifc_defects("model.ifc", e)
    hit = [d for d in dd if d.startswith("C_IFC_GEOM:") and "Representation" in d]
    assert hit and "IfcProductDefinitionShape" in hit[0], dd
    assert "EX_DH1" not in hit[0] or "IFCBUILDING" in hit[0], dd

    # Good: Representation -> IfcProductDefinitionShape; no rep defect.
    good = IFC_BAD_REP.replace("#14=IFCBUILDING('0BBBBBBBBBBBBBBBBBBBBB',$,'EX_DH1',$,$,$,#26,$,$,$,$,$);",
                               "#14=IFCBUILDING('0BBBBBBBBBBBBBBBBBBBBB',$,'EX_DH1',$,$,#27,#22,$,$,$,$,$);").replace(
        "ENDSEC;\nEND-ISO-10303-21;", "#27=IFCLOCALPLACEMENT($,#9);\nENDSEC;\nEND-ISO-10303-21;")
    e2 = analyze_ifc(good.encode())
    assert e2["ifc_rep_bad"] == 0, e2
    assert e2["ifc_guid_bad"] == 0, e2
    assert not any("Representation" in d for d in serve._hc_ifc_defects("model.ifc", e2)), e2

    # Bad GlobalId (the batch O data-center string) is flagged with line/id/type.
    badg = IFC_BAD_REP.replace("'0BBBBBBBBBBBBBBBBBBBBB'", "'#4EX_DH1'", 1)
    eg = analyze_ifc(badg.encode())
    assert eg["ifc_guid_bad"] == 1 and "#14 IFCBUILDING GlobalId='#4EX_DH1'" in eg["ifc_guid_bad_first"][0], eg
    assert any("C_IFC_SCHEMA" in d and "GlobalId" in d for d in serve._hc_ifc_defects("model.ifc", eg)), eg


    # Hint no longer tells the model to prefer positional args, and states the
    # Representation semantic check explicitly.
    h = serve.HC_IFC_API_HINT
    assert "prefer positional" not in h
    assert "IfcProductDefinitionShape" in h
    assert "read the attributes back" in h
    assert "IfcBuilding` has 12 attributes" in h
    assert "is_a('IfcProductDefinitionShape')" in h
    print("ok")


if __name__ == "__main__":
    main()
