"""P1-51: IFCPROJECT slot 8/9 swap static lint + fix hint.

IFC4 IFCPROJECT has 9 fixed slots: slot 8 = RepresentationContexts (#ctx),
slot 9 = UnitsInContext (#units, IFCUNITASSIGNMENT).  Wave1 data-center put
IFCUNITASSIGNMENT at slot 8 and IFCAXIS2PLACEMENT3D at slot 9.  This file
locks in:
  - analyze_ifc (no ifcopenshell, static) flags the swap with slot refs;
  - _hc_ifc_defects emits a C_IFC_UNIT defect with the correct 9-slot order,
    copyable STEP template and Python attribute fix;
  - a correct IFCPROJECT is not flagged;
  - slot 8 = IFCUNITASSIGNMENT + slot 9 = context/axis is also flagged.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import serve  # noqa: E402

_NS = {"__name__": "hc_ifc_run_test"}
exec(compile(serve.HC_IFC_RUN_PY, "hc_ifc_run.py", "exec"), _NS)  # noqa: S102
analyze_ifc = _NS["analyze_ifc"]
assert len(serve.HC_IFC_RUN_PY.encode()) < 131072, len(serve.HC_IFC_RUN_PY.encode())

IFC_OK = """ISO-10303-21;
HEADER;
FILE_SCHEMA(('IFC4'));
ENDSEC;
DATA;
#1=IFCPROJECT('0CCCCCCCCCCCCCCCCCCCCC',$,'dcbim_p6_002',$,$,$,$,#10,#5);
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
ENDSEC;
END-ISO-10303-21;
"""

IFC_SWAPPED = IFC_OK.replace(
    "#1=IFCPROJECT('0CCCCCCCCCCCCCCCCCCCCC',$,'dcbim_p6_002',$,$,$,$,#10,#5);",
    "#1=IFCPROJECT('0CCCCCCCCCCCCCCCCCCCCC',$,'dcbim_p6_002',$,$,$,$,(#5),#9);",
)
assert IFC_SWAPPED != IFC_OK


def test_analyze_ifc_flags_swapped_slots():
    e = analyze_ifc(IFC_SWAPPED.encode())
    assert e["ifc_project_slots_swapped_n"] == 1, e
    first = e["ifc_project_slots_swapped_first"][0]
    assert "#1" in first and "第8参=(#5)" in first and "第9参=#9" in first
    assert e["ifc_project_units_ok"] is False


def test_correct_project_not_flagged():
    e = analyze_ifc(IFC_OK.encode())
    assert e["ifc_project_slots_swapped_n"] == 0, e
    assert e["ifc_project_slots_swapped_first"] == []
    assert e["ifc_project_units_ok"] is True


def test_slot8_unit_slot9_context_is_flagged():
    bad = IFC_OK.replace(
        "#1=IFCPROJECT('0CCCCCCCCCCCCCCCCCCCCC',$,'dcbim_p6_002',$,$,$,$,#10,#5);",
        "#1=IFCPROJECT('0CCCCCCCCCCCCCCCCCCCCC',$,'dcbim_p6_002',$,$,$,$,#5,#10);",
    )
    e = analyze_ifc(bad.encode())
    assert e["ifc_project_slots_swapped_n"] == 1, e
    assert "#1" in e["ifc_project_slots_swapped_first"][0]


def test_defect_has_slot_order_template_and_python_fix():
    e = analyze_ifc(IFC_SWAPPED.encode())
    dd = serve._hc_ifc_defects("model.ifc", e)
    hit = [d for d in dd if "第 8/9 参槽位写反" in d]
    assert hit, dd
    d = hit[0]
    assert d.startswith("C_IFC_UNIT:")
    assert "#1" in d and "第8参=(#5)" in d and "第9参=#9" in d
    assert "#units=IFCUNITASSIGNMENT((#si));" in d
    assert "#1=IFCPROJECT(guid,$,'P',$,$,$,$,(#ctx),#units);" in d
    assert "project.RepresentationContexts=[ctx]" in d
    assert "project.UnitsInContext=units" in d
    # Existing generic units message also remains, but the swap hint is first.
    assert dd.index(d) < next(
        i for i, x in enumerate(dd) if "单位上下文不合法" in x)