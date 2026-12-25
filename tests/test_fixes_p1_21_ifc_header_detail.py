"""P1-21: header typo detail quotes line 1 and does not hide body defects."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import serve  # noqa: E402

_NS = {"__name__": "hc_probe_test"}
exec(compile(serve.HC_PROBE_PY, "hc_probe.py", "exec"), _NS)  # noqa: S102
analyze_ifc = _NS["analyze_ifc"]


def main():
    # Plain non-STEP file: still exactly one C_IFC_BAD (existing contract).
    plain = analyze_ifc(b"not an ifc file")
    dp = serve._hc_ifc_defects("model.ifc", plain)
    assert len(dp) == 1 and dp[0].startswith("C_IFC_BAD:"), dp
    assert "not an ifc file" in dp[0], dp

    # Header typo on a STEP body: quote line 1 and report every hidden defect
    # in the same round (missing ENDSEC, illegal ref, no building, bad geometry).
    bad = (
        "ISO-10302-21;\nHEADER;\nFILE_SCHEMA(('IFC4'));\nENDSEC;\nDATA;\n"
        "#1=IFCEXTRUDEDAREASOLID(#9,#2,$);\n"
        "#2=IFCDIRECTION((1.,0.,0.));\n"
        "#9=IFCCARTESIANPOINT((0.,0.,0.));\n"
        "#12=IFCRELAGGREGATES('A',$,$.(#9),#1);\n"
    ).encode()
    r = analyze_ifc(bad)
    assert r["ifc_header_ok"] is False and r["ifc_step_body"] is True, r
    assert r["ifc_first_line"] == "ISO-10302-21;", r
    ds = serve._hc_ifc_defects("model.ifc", r)
    hdr = [d for d in ds if d.startswith("C_IFC_BAD:") and "第 1 行实际为" in d]
    assert hdr and "ISO-10302-21;" in hdr[0] and "ISO-10303-21;" in hdr[0], ds
    assert any(d.startswith("C_IFC_BAD:") and "ENDSEC" in d for d in ds), ds
    assert any(d.startswith("C_IFC_BAD:") and "第 9 行" in d for d in ds), ds
    assert any(d.startswith("C_IFC_NO_BUILDING:") for d in ds), ds
    assert any(d.startswith("C_IFC_GEOM:") for d in ds), ds

    # Header typo only: one C_IFC_BAD with the exact expected/actual line.
    goodbody = (
        "ISO-10302-21;\nHEADER;\nFILE_SCHEMA(('IFC4'));\nENDSEC;\nDATA;\n"
        "#1=IFCPROJECT('p',$,'n',$,$,$,$,$,#2);\n"
        "#2=IFCUNITASSIGNMENT((#3));\n"
        "#3=IFCSIUNIT(*,.LENGTHUNIT.,$,.METRE.);\n"
        "#4=IFCBUILDING('g',$,'B',$,$,$,$,$,$);\n"
        "#5=IFCRELAGGREGATES('r',$,$,$,#1,(#4));\n"
        "ENDSEC;\nEND-ISO-10303-21;\n"
    ).encode()
    rh = analyze_ifc(goodbody)
    dh = serve._hc_ifc_defects("model.ifc", rh)
    assert len(dh) == 1 and dh[0].startswith("C_IFC_BAD:") and "ISO-10302-21;" in dh[0], dh
    print("ok")


if __name__ == "__main__":
    main()
