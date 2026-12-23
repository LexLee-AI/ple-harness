"""P1-23: STEP entity ids must be decimal integers (no #37b style ids)."""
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
    "#1=IFCSIUNIT(*,.LENGTHUNIT.,$,.METRE.);\n"
    "#19=IFCBUILDING('#19',$,'DH_P1',$,$,$,#18,$,$,$,$,$);\n"
    "#37b=IFCBUILDINGSTOREY('#37b',$,'DH_P1_S1',$,$,$,$,$,$,0.);\n"
    "ENDSEC;\n"
    "END-ISO-10303-21;\n"
)


def main():
    rec = analyze_ifc(BAD.encode("latin1"))
    assert rec["ifc_bad_entity_id_line"] == 10, rec
    assert "#37b=IFCBUILDINGSTOREY" in rec["ifc_bad_entity_id_snip"], rec
    defects = serve._hc_ifc_defects("model.ifc", rec)
    joined = "\n".join(defects)
    assert "C_IFC_BAD" in joined and "第 10 行非法实体号" in joined and "#37b" in joined, defects

    # valid decimal ids, and a quoted string containing '#37b=' must not trigger
    good = BAD.replace("#37b=IFCBUILDINGSTOREY('#37b'", "#38=IFCBUILDINGSTOREY('#38'")
    good += "#39=IFCPROPERTYSINGLEVALUE('note',$,IFCLABEL('#37b=fake'),$);\n"
    rec2 = analyze_ifc(good.encode("latin1"))
    assert rec2["ifc_bad_entity_id_line"] == 0, rec2
    assert not any("非法实体号" in d for d in serve._hc_ifc_defects("model.ifc", rec2))
    print("ok")


if __name__ == "__main__":
    main()