"""P2-02 CFEC tests: deterministic EvidenceIR, format adapters, conflicts/gaps,
coverage, code-generated writers, IFC revalidation, trace audit and serve
wiring.  Runs without pytest (CI installs only requirements.txt + openpyxl)."""
import asyncio
import json
import os
import sys
import tempfile
import types
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("MODEL_NAME", "dummy")
os.environ.setdefault("MODEL_BASE_URL", "https://example.invalid/v1")
os.environ.setdefault("MODEL_API_KEY", "dummy")

import cfec
import cfec_evidence as ce
import serve


def _wd():
    return tempfile.mkdtemp()


def _write(path, data, mode="w"):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    if mode == "wb":
        with open(path, "wb") as fh:
            fh.write(data)
    else:
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(data)


def _pdf_with_text(sentence):
    stream = ("BT /F1 12 Tf 72 720 Td (%s) Tj ET" % sentence).encode("latin1")
    comp = zlib.compress(stream)
    return (b"%PDF-1.4\n1 0 obj\n<< /Length " + str(len(comp)).encode() +
            b" /Filter /FlateDecode >>\nstream\n" + comp +
            b"\nendstream\nendobj\ntrailer\n%%EOF\n")


def test_units_and_record_extraction():
    wd = _wd()
    _write(os.path.join(wd, "guide.txt"),
           "Wind pressure 0.55 kPa at the roof.\n"
           "Slab thickness 200 mm.\n"
           "Issue date 2026-03-12.\n"
           "Drawing S-201 rev B.\n")
    ir = ce.build_evidence_ir(wd)
    assert ir["schema_version"] == ce.CFEC_EVIDENCE_SCHEMA
    assert ir["status"] == "built"
    q = {(r["key"], r["unit"]): r for r in ir["records"] if r["kind"] == "quantity"}
    assert ("wind pressure", "kPa") in q
    assert abs(q[("wind pressure", "kPa")]["si_value"] - 550.0) < 1e-9
    assert ("slab thickness", "mm") in q
    assert abs(q[("slab thickness", "mm")]["si_value"] - 0.2) < 1e-12
    assert q[("slab thickness", "mm")]["dimension"] == "length"
    assert q[("slab thickness", "mm")]["locator"] == "guide.txt#L2"
    assert q[("slab thickness", "mm")]["fidelity"] == "exact"
    dates = [r for r in ir["records"] if r["kind"] == "date"]
    assert dates and dates[0]["value"] == "2026-03-12"
    ids = [r for r in ir["records"] if r["kind"] == "identifier"]
    assert any("S-201" in i["value"] for i in ids)
    assert ir["notes"]["deterministic"] and not ir["notes"]["model_used"]
    assert ir["notes"]["network_used"] is False


def test_format_adapters_stdlib():
    wd = _wd()
    _write(os.path.join(wd, "spec.docx"),
           cfec._minimal_docx_bytes("Spec", ["Thickness 200 mm", "Load 1.5 kN/m2"]), "wb")
    _write(os.path.join(wd, "plan.dxf"),
           "0\nSECTION\n2\nENTITIES\n0\nTEXT\n8\nNOTES\n1\nROOF LOAD 1.5 kN/m2\n"
           "0\nENDSEC\n0\nEOF\n")
    _write(os.path.join(wd, "note.pdf"), _pdf_with_text("Wind pressure 0.55 kPa"), "wb")
    _write(os.path.join(wd, "data.json"), json.dumps({"thickness": {"value": 0.2, "unit": "m"}}))
    _write(os.path.join(wd, "table.csv"), "item,value,unit\nslab,200,mm\n")
    ir = ce.build_evidence_ir(wd)
    by = {s["path"]: s for s in ir["sources"]}
    assert by["spec.docx"]["extractor"].startswith("docx-zipxml")
    assert by["spec.docx"]["ok"] and by["spec.docx"]["fidelity"] == "exact"
    assert by["plan.dxf"]["ok"] and by["plan.dxf"]["fidelity"] == "exact"
    assert by["note.pdf"]["ok"] and by["note.pdf"]["fidelity"] == "approx"
    assert ir["notes"]["pdf_text_approx"] is True
    recs = {(r["path"], r["unit"]): r for r in ir["records"] if r["kind"] == "quantity"}
    assert ("spec.docx", "mm") in recs and ("spec.docx", "kN/m2") in recs
    assert ("plan.dxf", "kN/m2") in recs
    assert ("note.pdf", "kPa") in recs
    assert all("#" in r["locator"] for r in ir["records"])


def test_xlsx_zipxml_fallback_and_table_headers():
    wd = _wd()
    ce.write_xlsx(os.path.join(wd, "calc.xlsx"),
                  [{"name": "QTO", "rows": [["Element", "Width (m)"],
                                             ["Wall A", 4.0], ["Wall B", 3.5]]}])
    ce.write_csv(os.path.join(wd, "quant.csv"),
                 ["Member", "Thickness (mm)", "Load (kN/m2)"],
                 [["W1", 150, 1.2], ["W2", 200, 0.9]])
    ir = ce.build_evidence_ir(wd, prefer_stdlib=True)
    assert ir["status"] == "built"
    widths = [r for r in ir["records"] if r["key"] == "width"]
    assert len(widths) == 2 and {w["value"] for w in widths} == {4.0, 3.5}
    assert all(w["locator"].startswith("calc.xlsx#QTO!B") for w in widths)
    thick = [r for r in ir["records"] if r["key"] == "thickness"]
    assert len(thick) == 2 and all(t["unit"] == "mm" for t in thick)
    assert any(t["locator"] == "quant.csv#R3c2" for t in thick)
    assert any(r["extractor"] == "zipxml-v1" for r in ir["sources"])


def test_conflicts_and_gaps_are_explicit():
    wd = _wd()
    _write(os.path.join(wd, "a.txt"), "Slab thickness 200 mm.\n")
    _write(os.path.join(wd, "b.txt"), "Slab thickness 250 mm per revised note.\n")
    _write(os.path.join(wd, "legacy.doc"), "binary-ish legacy")
    ir = ce.build_evidence_ir(wd)
    kinds = [c["kind"] for c in ir["conflicts"]]
    assert kinds == ["value_mismatch"]
    c = ir["conflicts"][0]
    assert c["key"] == "slab thickness" and len(c["values"]) == 2
    assert {v["unit"] for v in c["values"]} == {"mm"}
    codes = {g["code"] for g in ir["gaps"]}
    assert "E_LEGACY_DOC" in codes
    assert ir["stats"]["conflicts"] == 1


def test_coverage_supported_and_quote_missing():
    wd = _wd()
    _write(os.path.join(wd, "brief.txt"),
           "The membrane must resist uplift. Design wind pressure 0.55 kPa.\n")
    spec = {"obligations": [
        {"id": "O1", "source_quote": "Design wind pressure 0.55 kPa"},
        {"id": "O2", "source_quote": "fire rating two hours everywhere"},
        {"id": "O3"},
    ]}
    ir = ce.build_evidence_ir(wd, spec=spec)
    st = {o["id"]: o for o in ir["coverage"]["by_obligation"]}
    assert st["O1"]["status"] == "supported" and st["O1"]["support"]
    assert st["O2"]["status"] == "quote_missing"
    assert st["O3"]["status"] == "no_quote"
    assert ir["coverage"]["obligations_total"] == 3
    assert ir["coverage"]["obligations_supported"] == 1
    assert any(g["code"] == "EVIDENCE_QUOTE_NOT_FOUND" for g in ir["gaps"])


def test_digest_is_deterministic_and_citable():
    wd = _wd()
    _write(os.path.join(wd, "guide.txt"),
           "Allowable bearing pressure 150 kPa.\nGroundwater depth 2.5 m.\n")
    a = ce.build_evidence_ir(wd)
    b = ce.build_evidence_ir(wd)
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
    dg = ce.evidence_digest(a, 1200)
    assert "[harness CFEC evidence]" in dg
    assert "guide.txt#L1" in dg and "kPa" in dg
    assert "never retype a guide/table" in dg
    assert len(dg) <= 1200
    empty = ce.build_evidence_ir(_wd())
    assert empty["status"] == "empty"
    assert ce.evidence_digest(empty) == "" or "[harness CFEC evidence]" in ce.evidence_digest(empty)


def test_writers_roundtrip_and_no_overwrite():
    wd = _wd()
    r1 = ce.write_csv("out/t.csv", ["a", "b"], [[1, "x"]], workdir=wd)
    assert r1["ok"] and os.path.exists(os.path.join(wd, "out/t.csv"))
    again = ce.write_csv("out/t.csv", ["a"], [[2]], workdir=wd)
    assert not again["ok"] and "E_EXISTS" in again["error"]
    r2 = ce.write_xlsx("out/t.xlsx", [{"name": "S", "rows": [["k", "v"], ["a", 1]]}], workdir=wd)
    assert r2["ok"] and r2["sha256"]
    back = ce.extract_source(open(os.path.join(wd, "out/t.xlsx"), "rb").read(),
                             name="t.xlsx", prefer_stdlib=True)
    assert back["ok"] and any(b["text"] in ("1", "1.0") for b in back["units"])
    r3 = ce.write_docx("out/t.docx", "Title", ["Methods", "Results"], workdir=wd)
    assert r3["ok"]
    dback = ce.extract_source(open(os.path.join(wd, "out/t.docx"), "rb").read(), name="t.docx")
    assert dback["ok"] and "Methods" in dback["text"]
    r4 = ce.write_json("out/t.json", {"b": 2, "a": 1}, workdir=wd)
    assert r4["ok"]
    escaped = ce.write_csv("../escape.csv", ["a"], [[1]], workdir=wd)
    assert not escaped["ok"] and "E_PATH_ESCAPE" in escaped["error"]


def test_ifc_model_and_revalidation_defects():
    text = ce.build_minimal_ifc(elements=[{"name": "Wall A", "width_m": 4,
                                           "height_m": 2.7, "depth_m": 0.2}])
    good = ce.revalidate_ifc_text(text)
    assert good["ok"], good["defects"]
    assert good["stats"]["products"] == 1
    assert good["stats"]["quantities"] == 3
    assert good["stats"]["si_length_units"] == 1
    # deterministic GlobalIds
    assert ce.build_minimal_ifc(elements=[{"name": "Wall A"}]) == ce.build_minimal_ifc(
        elements=[{"name": "Wall A"}])

    def mutate(pat, rep):
        import re
        out, n = re.subn(pat, rep, text, count=1, flags=re.M)
        assert n == 1, pat
        return out

    bad_ref = mutate(r"#(\d+)=IFCLOCALPLACEMENT\(\$,#(\d+)\)",
                     "#999=IFCLOCALPLACEMENT($,#888)")
    assert not ce.revalidate_ifc_text(bad_ref)["ok"]
    assert any("BAD_REF" in d for d in ce.revalidate_ifc_text(bad_ref)["defects"])
    no_rep = mutate(r"(IFCBUILDINGELEMENTPROXY\('[^']*',#\d+,'[^']*',\$,\$,#\d+),#\d+",
                    r"\1,$")
    res = ce.revalidate_ifc_text(no_rep)
    assert not res["ok"] and any("NO_REP" in d for d in res["defects"])
    zero_depth = mutate(r"(IFCEXTRUDEDAREASOLID\(#\d+,#\d+,#\d+,)[0-9.]+", r"\g<1>0.")
    res = ce.revalidate_ifc_text(zero_depth)
    assert not res["ok"] and any("SOLID" in d for d in res["defects"])
    no_units = mutate(r"#\d+=IFCUNITASSIGNMENT\(\([^)]*\)\);", "$")
    assert not ce.revalidate_ifc_text(no_units)["ok"]
    no_end = text.replace("END-ISO-10303-21;", "")
    res = ce.revalidate_ifc_text(no_end)
    assert not res["ok"] and any("ENDISO" in d for d in res["defects"])
    broken = text.replace("ISO-10303-21;", "", 1)
    assert not ce.revalidate_ifc_text(broken)["ok"]
    # optional: real schema/EXPRESS validation when ifcopenshell is installed
    try:
        import ifcopenshell
        import ifcopenshell.validate
        import logging
    except Exception:
        ifcopenshell = None
    if ifcopenshell is not None:
        import tempfile as _tf
        path = os.path.join(_tf.mkdtemp(), "m.ifc")
        with open(path, "w") as fh:
            fh.write(text)
        model = ifcopenshell.open(path)
        records = []

        class _H(logging.Handler):
            def emit(self, rec):
                records.append(rec.getMessage())

        lg = logging.getLogger("cfec_p202_express")
        lg.handlers = [_H()]
        lg.setLevel(logging.DEBUG)
        ifcopenshell.validate.validate(model, logger=lg)
        assert not records, records[:3]
        ex = ce.ifc_express_validate(text)
        assert ex["available"] and ex["ok"], ex.get("errors")
        # swapping the profile's 2D placement for a 3D one is schema-legal to
        # the static subset but invalid EXPRESS; full validation must catch it.
        import re as _re
        axis_id = _re.search(r"#(\d+)=IFCAXIS2PLACEMENT3D", text).group(1)
        prof_id = _re.search(r"#(\d+)=IFCAXIS2PLACEMENT2D", text).group(1)
        broken_prof = text.replace("IFCRECTANGLEPROFILEDEF(.AREA.,$,#" + prof_id,
                                   "IFCRECTANGLEPROFILEDEF(.AREA.,$,#" + axis_id)
        assert broken_prof != text
        ex2 = ce.ifc_express_validate(broken_prof)
        assert ex2["available"] and not ex2["ok"]


def _spec_docx(section="Methods"):
    return {"deliverables": [{"id": "D1", "name": "report.docx", "ext": ".docx"}],
            "obligations": [{"id": "O1", "kind": "required_section", "target": "D1",
                             "params": {"section": section},
                             "source_quote": "Slab thickness 200 mm"}]}


def test_audit_trace_advisory_vs_strict():
    wd = _wd()
    _write(os.path.join(wd, "guide.txt"),
           "Slab thickness 200 mm. Wind pressure 0.55 kPa.\n")
    ir = ce.build_evidence_ir(wd)
    data = cfec._minimal_docx_bytes("Report", ["Methods: slab 200 mm, wind 0.55 kPa"])
    _write(os.path.join(wd, "report.docx"), data, "wb")
    snap = {"report.docx": {"size": len(data), "sha256": "x", "docx_ok": True}}
    spec = _spec_docx()
    clean = ce.audit_final(spec, snap, ir, workdir=wd, strict=True)
    assert clean["ok"], clean["defects"]
    assert clean["traced_values"] >= 2

    data2 = cfec._minimal_docx_bytes("Report", ["Methods: slab 200 mm, nail 12.5 kN"])
    _write(os.path.join(wd, "report.docx"), data2, "wb")
    snap2 = {"report.docx": {"size": len(data2), "sha256": "y", "docx_ok": True}}
    adv = ce.audit_final(spec, snap2, ir, workdir=wd, strict=False)
    assert adv["ok"] and not adv["defects"]
    assert any("EVIDENCE_UNTRACED_VALUE" in a for a in adv["advisory"])
    strict = ce.audit_final(spec, snap2, ir, workdir=wd, strict=True)
    assert not strict["ok"]
    assert any("12.5 kN" in d for d in strict["defects"])
    assert strict["stats"]["untraced"] >= 1


def test_audit_accepts_computed_values_and_flags_ifc_defects():
    wd = _wd()
    _write(os.path.join(wd, "guide.txt"),
           "Bay width 4 m. Bay width 6 m.\n")
    ir = ce.build_evidence_ir(wd)
    data = cfec._minimal_docx_bytes("Report", ["Methods: total width 10 m"])
    _write(os.path.join(wd, "report.docx"), data, "wb")
    spec = {"deliverables": [{"id": "D1", "name": "report.docx", "ext": ".docx"}]}
    snap = {"report.docx": {"size": len(data), "sha256": "x", "docx_ok": True}}
    adv = ce.audit_final(spec, snap, ir, workdir=wd, strict=True)
    assert adv["ok"], adv["defects"]

    ifc = ce.build_minimal_ifc(elements=[{"name": "Wall A", "width_m": 4,
                                          "height_m": 2.7, "depth_m": 0.2}])
    _write(os.path.join(wd, "model.ifc"), ifc)
    spec2 = {"deliverables": [{"id": "D2", "name": "model.ifc", "ext": ".ifc"}]}
    snap2 = {"model.ifc": {"size": len(ifc), "sha256": "z",
                           "ifc_header_ok": True, "ifc_step_body": True}}
    ok = ce.audit_final(spec2, snap2, ir, workdir=wd, strict=True)
    assert ok["ok"], ok["defects"]
    bad = ifc.replace("IFCQUANTITYLENGTH('Width','Width',$,4.,$)",
                      "IFCQUANTITYLENGTH('Width','Width',$,-4.,$)")
    assert bad != ifc
    _write(os.path.join(wd, "model.ifc"), bad)
    res = ce.audit_final(spec2, snap2, ir, workdir=wd, strict=True)
    assert not res["ok"] and any("CFEC_IFC" in d for d in res["defects"])


def test_serve_evidence_wiring():
    loop = asyncio.new_event_loop()
    try:
        wd = _wd()
        _write(os.path.join(wd, "brief.txt"),
               "Wind pressure 0.55 kPa. Slab thickness 200 mm.\n")
        instr = ("## Deliverables\n\nCreate `report.docx` with sections "
                 "\"Methods\" and \"Results\".\n")
        a = serve.Agent.__new__(serve.Agent)
        a.session = types.SimpleNamespace(
            instruction=instr, workdir=wd,
            log=lambda *args, **kw: asyncio.sleep(0))
        a.deliverables = ["report.docx"]
        a.messages = []
        writes = []
        async def fake_write(name, content):
            writes.append((name, content))
        a.write_state = fake_write
        a.cfec_spec = None
        a.cfec_preflight = None
        a.cfec_revalidation = None
        a.cfec_evidence = None
        a.cfec_evidence_audit = None
        a.cfec_bounces = 0
        a.cfec_pass = False
        a.cfec_last_round = -1
        a.tool_rounds = 1
        a.bits = 0
        a.convergence = False
        a.finish_margin = 60
        old_en = serve.CFEC_ENABLED
        old_ev = serve.CFEC_EVIDENCE_ENABLED
        old_tr = serve.CFEC_EVIDENCE_TRACE
        serve.CFEC_ENABLED = True
        serve.CFEC_EVIDENCE_ENABLED = True
        serve.CFEC_EVIDENCE_TRACE = "strict"
        try:
            loop.run_until_complete(a.cfec_init())
            assert a.cfec_spec["status"] == "compiled"
            assert any(w[0] == "cfec_evidence_ir.json" for w in writes)
            assert a.cfec_evidence and a.cfec_evidence["status"] == "built"
            digests = [m["content"] for m in a.messages
                       if "[harness CFEC evidence]" in m["content"]]
            assert digests and "brief.txt" in digests[0]
            # an untraced hard number in the final docx becomes a strict defect
            data = cfec._minimal_docx_bytes("Report", ["Methods: nail 12.5 kN"])
            _write(os.path.join(wd, "output", "report.docx"), data, "wb")
            a.hc_snapshot = None
            async def fake_probe():
                return {"report.docx": {"size": len(data), "sha256": "s",
                                        "docx_ok": True}}
            a.hc_probe = fake_probe
            ok, defects, res = loop.run_until_complete(a.cfec_final_check())
            assert not ok
            assert any("EVIDENCE_UNTRACED_VALUE" in d for d in defects)
            assert res["evidence"]["strict"] is True
            assert any(w[0] == "cfec_evidence_audit.json" for w in writes)
        finally:
            serve.CFEC_ENABLED = old_en
            serve.CFEC_EVIDENCE_ENABLED = old_ev
            serve.CFEC_EVIDENCE_TRACE = old_tr
    finally:
        loop.close()


def test_evidence_off_keeps_old_behaviour():
    loop = asyncio.new_event_loop()
    try:
        wd = _wd()
        _write(os.path.join(wd, "brief.txt"), "Wind pressure 0.55 kPa.\n")
        a = serve.Agent.__new__(serve.Agent)
        a.session = types.SimpleNamespace(
            instruction="Create `report.docx` with section \"Methods\".\n",
            workdir=wd, log=lambda *args, **kw: asyncio.sleep(0))
        a.deliverables = ["report.docx"]
        a.messages = []
        writes = []
        async def fake_write(name, content):
            writes.append((name, content))
        a.write_state = fake_write
        a.cfec_spec = None
        a.cfec_preflight = None
        a.cfec_evidence = None
        a.cfec_evidence_audit = None
        old_en, old_ev = serve.CFEC_ENABLED, serve.CFEC_EVIDENCE_ENABLED
        serve.CFEC_ENABLED = True
        serve.CFEC_EVIDENCE_ENABLED = False
        try:
            loop.run_until_complete(a.cfec_init())
        finally:
            serve.CFEC_ENABLED, serve.CFEC_EVIDENCE_ENABLED = old_en, old_ev
        assert not any(w[0].startswith("cfec_evidence") for w in writes)
        assert not any("[harness CFEC evidence]" in m["content"] for m in a.messages)
        assert a.cfec_evidence is None
    finally:
        loop.close()


def test_structure_scan_includes_evidence_module():
    import importlib.util
    p = os.path.join(ROOT, "tools", "cfec_structure_scan.py")
    spec = importlib.util.spec_from_file_location("cfec_scan_p202", p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    rep = mod.scan_files()
    assert rep["ok"], rep["hits"][:5]
    assert any("cfec_evidence.py" in x["file"] for x in rep["scanned"])
    # a task literal and a secret are still caught (guard is live)
    hits = mod.scan_text("if task_name == 'les-mesh-resolution': pass\n"
                         "key = OPENAI_API_KEY\n", task_names=["les-mesh-resolution"])
    groups = {h["group"] for h in hits}
    assert "hardcoded_task_or_output" in groups and "secret_or_env" in groups


def test_lookup_render_and_build_from_evidence():
    wd = _wd()
    _write(os.path.join(wd, "guide.txt"),
           "Bay width 4 m. Bay width 6 m. Slab thickness 200 mm.\n")
    ir = ce.build_evidence_ir(wd)
    assert ir["schema_version"] == "evidence-ir/1"
    assert ir.get("ir_sha256")
    hit = ce.lookup(ir, "bay width")
    assert hit["records"] and all("bay width" in r["key"] for r in hit["records"])
    assert ce.lookup(ir, "guide.txt")["sources"]
    prompt = ce.render_evidence_prompt(ir, max_items=2, max_chars=1500)
    assert "[harness CFEC evidence]" in prompt and len(prompt) <= 1500
    assert prompt.count(" = ") <= 2 + 2  # only max_items quantities listed
    built = ce.build_from_evidence(ir, {"deliverables": []}, workdir=wd)
    assert built["ok"] and built["builder_used"]
    assert os.path.exists(os.path.join(wd, "evidence", "evidence_register.csv"))
    again = ce.build_from_evidence(ir, {"deliverables": []}, workdir=wd)
    assert not again["ok"] and any("E_EXISTS" in e for e in again["errors"])
    wd2 = _wd()
    _write(os.path.join(wd2, "guide.txt"), "Bay width 4 m.\n")
    ir2 = ce.build_evidence_ir(wd2)
    spec_ifc = {"deliverables": [{"id": "D1", "name": "model.ifc",
                                  "path": "model.ifc", "ext": ".ifc"}]}
    built2 = ce.build_from_evidence(ir2, spec_ifc, workdir=wd2)
    assert built2["ok"] and os.path.exists(os.path.join(wd2, "model.ifc"))
    ifc = open(os.path.join(wd2, "model.ifc")).read()
    assert ce.revalidate_ifc_text(ifc)["ok"]


def main():
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for fn in fns:
        fn()
        print("PASS", fn.__name__)
    print("STAGE_P2_02_EVIDENCE_OK", len(fns))


if __name__ == "__main__":
    main()
