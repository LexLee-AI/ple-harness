"""P1-20: hc_fix_prompt lists all defects with detail and requires tool verification."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import serve  # noqa: E402
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import test_fixes_p1_15_fatal_bounce as p15  # noqa: E402


def main():
    defects = [
        "C_IFC_BAD: `model.ifc` STEP 结构错误: 缺 ENDSEC; 段结束标记；第 33 行非法实体引用: `#27=... .$.(#19)`",
        "C_IFC_GEOM: `model.ifc` 有 3 个 IfcExtrudedAreaSolid 的 Position 不是 IfcAxis2Placement3D（#122 IFCDIRECTION）",
    ]
    p = serve.hc_fix_prompt(defects, 2, 2)
    assert "Fix ALL 2 defect(s)" in p and "not only the first one" in p, p
    assert "1. C_IFC_BAD" in p and "2. C_IFC_GEOM" in p, p
    assert "第 33 行" in p and "ENDSEC" in p and "#122 IFCDIRECTION" in p, p
    assert "Verify with tools before finishing" in p, p
    for tool in ("import ifcopenshell, ifcopenshell.validate", "ifcopenshell.validate.json_logger()", "ifcopenshell.validate.validate", "ezdxf.readfile", "python-docx",
                 "LibreOffice", "openpyxl.load_workbook"):
        assert tool in p, tool
    # convergence fatal bounce prompt carries the enhanced prompt + critical directive
    a = p15._agent(defects)
    import asyncio
    assert asyncio.run(a.hc_gate()) == "bounce", a.logs
    msg = a.messages[0]["content"]
    assert "Verify with tools before finishing" in msg and "ENDSEC" in msg, msg
    assert "fix EVERY listed fatal defect" in msg and "C_IFC_BAD, C_IFC_GEOM" in msg, msg
    print("ok")


if __name__ == "__main__":
    main()
