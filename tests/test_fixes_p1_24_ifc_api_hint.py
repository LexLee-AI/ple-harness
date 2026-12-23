"""P1-24: IFC/solution-crash fix prompts include concrete ifcopenshell API facts."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import serve  # noqa: E402


def main():
    crash = ["C_SOLUTION_CRASH: `solution.py` 运行失败 rc=1（sec 0.4）；stderr 末尾:\nTypeError: Incorrect function arguments provided for root.create_entity"]
    p = serve.hc_fix_prompt(crash, 2, 2)
    assert "IFC/ifcopenshell quick facts" in p, p
    assert "import ifcopenshell.api" in p, p
    assert "IfcCartesianPoint" in p and "Coordinates" in p, p
    assert "root.create_entity" in p and "relating_structure" in p, p
    assert "ifcopenshell.open(path)" in p, p

    geom = ["C_IFC_GEOM: `model.ifc` Position 不是 IfcAxis2Placement3D"]
    assert "IFC/ifcopenshell quick facts" in serve.hc_fix_prompt(geom, 1, 2)

    # Non-IFC defects keep the prompt free of the IFC hint.
    other = ["C_BAD_DOCX: `memo.docx` bad zip"]
    q = serve.hc_fix_prompt(other, 1, 2)
    assert "IFC/ifcopenshell quick facts" not in q and "C_BAD_DOCX" in q

    # Existing P1-20 requirements remain after the hint.
    assert "Verify with tools before finishing" in p and "Fix ALL 1 defect(s)" in p
    print("ok")


if __name__ == "__main__":
    main()
