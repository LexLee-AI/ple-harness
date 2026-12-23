"""P1-18: STEP structural defects (missing ENDSEC/END-ISO, bad refs, no building) are fatal M6 defects."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import serve  # noqa: E402

_NS = {"__name__": "hc_probe_test"}
exec(compile(serve.HC_PROBE_PY, "hc_probe.py", "exec"), _NS)  # noqa: S102
analyze_ifc = _NS["analyze_ifc"]


def main():
    good = (
        "ISO-10303-21;\nHEADER;\nFILE_SCHEMA(('IFC4'));\nENDSEC;\nDATA;\n"
        "#1=IFCBUILDING('g',$,'B',$,$,$,$,$,$);\nENDSEC;\nEND-ISO-10303-21;\n"
    ).encode()
    rg = analyze_ifc(good)
    assert rg["ifc_header_ok"] and rg["ifc_has_endsec"] and rg["ifc_has_end_iso"], rg
    assert rg["ifc_buildings"] == 1 and not rg["ifc_bad_ref_line"], rg

    bad = (
        "ISO-10303-21;\nHEADER;\nFILE_SCHEMA(('IFC4'));\n"
        "#136=IFCRELAGGREGATES('A_set_RET',$,$.(#12),#124);\n"
        "END-ISO-10303-21;\n"
    ).encode()
    rb = analyze_ifc(bad)
    assert rb["ifc_header_ok"] and rb["ifc_buildings"] == 0, rb
    assert rb["ifc_has_endsec"] is False and rb["ifc_has_end_iso"] is True, rb
    assert rb["ifc_bad_ref_line"] == 4 and ".(#12)" in rb["ifc_bad_ref"], rb
    defects = serve._hc_ifc_defects("model.ifc", rb)
    assert any(d.startswith("C_IFC_BAD:") and "ENDSEC" in d and "第 4 行" in d for d in defects), defects
    assert any(d.startswith("C_IFC_NO_BUILDING:") for d in defects), defects
    assert "C_IFC_NO_BUILDING" in serve.HC_FATAL_CODES
    assert "C_IFC_BAD" in serve.HC_FATAL_CODES

    # ifcopenshell parse error is a C_IFC_BAD even if static markers exist
    rp = dict(rg, ifs_available=False, ifs_error="parse failure: bad entity")
    dp = serve._hc_ifc_defects("model.ifc", rp)
    assert any(d.startswith("C_IFC_BAD:") and "ifcopenshell 解析失败" in d for d in dp), dp

    # missing module must not false-positive
    rm = dict(rg, ifs_available=False, ifs_error="No module named 'ifcopenshell'")
    dm = serve._hc_ifc_defects("model.ifc", rm)
    assert not any("ifcopenshell 解析失败" in d for d in dm), dm
    print("ok")


if __name__ == "__main__":
    main()
