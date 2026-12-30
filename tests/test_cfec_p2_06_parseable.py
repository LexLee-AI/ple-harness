"""P2-06: parseable hardening (ZIP root manifest, py syntax, PDF text, DOCX XML,
IFC missing state, host grader provenance)."""
import asyncio
import io
import os
import sys
import tempfile
import zipfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import cfec  # noqa: E402
import cfec_evidence as ce  # noqa: E402
import serve  # noqa: E402

FAILS = []


def check(cond, msg):
    if not cond:
        FAILS.append(msg)
        print("FAIL", msg)
    else:
        print("PASS", msg)


WIND = ["lateral_schedule.xlsx", "diaphragm_plan.dxf",
        "constraint_register.xlsx", "calculations.pdf", "design_basis.md"]


def _zip(path, names):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with zipfile.ZipFile(path, "w") as z:
        for n in names:
            z.writestr(n, b"x" if not n.endswith("/") else b"")


def _archive_spec(archive_path="output/submission.zip"):
    return {
        "status": "compiled", "archive": "submission.zip",
        "archive_path": archive_path, "deliverables": [],
        "obligations": [{"kind": "archive_contains", "target": "archive",
                         "checkable": True, "params": {"members": WIND}}],
    }


def _reval(spec, wd, snap=None):
    if snap is None and spec.get("archive"):
        p = os.path.join(wd, spec.get("archive_path") or "output/submission.zip")
        names = []
        if os.path.isfile(p):
            with zipfile.ZipFile(p) as z:
                names = [x for x in z.namelist() if not x.endswith("/")]
        snap = {"files": {"submission.zip": {"zip_ok": True, "members": names}}}
    return cfec.revalidate_deliverable_spec(spec, snap or {}, workdir=wd)


def test_zip_valid_root_five():
    with tempfile.TemporaryDirectory() as wd:
        _zip(os.path.join(wd, "output", "submission.zip"), WIND)
        res = _reval(_archive_spec(), wd)
        check(res["ok"] and not res["defects"], "valid 5-root ZIP has no defects")


def test_zip_nested_and_extra():
    with tempfile.TemporaryDirectory() as wd:
        _zip(os.path.join(wd, "output", "submission.zip"),
             ["nested/constraint_register.xlsx", WIND[0], WIND[1], WIND[3],
              WIND[4], "extra_note.txt"])
        res = _reval(_archive_spec(), wd)
        joined = " | ".join(res["defects"])
        # nested constraint_register means root misses it AND extra exists
        check("CFEC_ARCHIVE_ROOT_MISMATCH" in joined or
              "CFEC_ARCHIVE_MEMBER" in joined,
              "nested member -> root/member defect")
        check("CFEC_ARCHIVE_EXTRA_MEMBER" in joined,
              "extra root member -> CFEC_ARCHIVE_EXTRA_MEMBER")
        check(not res["ok"], "WIND-02 fails the gate")


def test_zip_extra_only_and_case():
    with tempfile.TemporaryDirectory() as wd:
        _zip(os.path.join(wd, "output", "submission.zip"), WIND + ["extra_note.txt"])
        res = _reval(_archive_spec(), wd)
        check(any("CFEC_ARCHIVE_EXTRA_MEMBER" in d for d in res["defects"]),
              "extra-only archive -> CFEC_ARCHIVE_EXTRA_MEMBER")
    with tempfile.TemporaryDirectory() as wd:
        _zip(os.path.join(wd, "output", "submission.zip"),
             [WIND[0].upper()] + WIND[1:])
        res = _reval(_archive_spec(), wd)
        check(any("CFEC_ARCHIVE_ROOT_MISMATCH" in d for d in res["defects"]),
              "case variant -> CFEC_ARCHIVE_ROOT_MISMATCH")


def _format_spec(name):
    return {"status": "compiled", "archive": None,
            "deliverables": [{"id": "D1", "name": name,
                              "path": name, "ext": os.path.splitext(name)[1]}],
            "obligations": [{"kind": "format_valid", "target": "D1",
                             "checkable": True,
                             "params": {"ext": os.path.splitext(name)[1]}}]}


def test_python_syntax_gate():
    with tempfile.TemporaryDirectory() as wd:
        p = os.path.join(wd, "output", "solution.py")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        bad = "def build(:\n    return 1\n" + "# pad to 147B\n" * 10
        open(p, "w").write(bad)
        snap = {"files": {"solution.py": {
            "size": len(bad), "ext": ".py",
            "py_syntax_error": {"line": 1, "error": "SyntaxError: invalid syntax"}}}}
        res = _reval(_format_spec("output/solution.py"), wd, snap)
        check(any("CFEC_BAD_SCRIPT" in d for d in res["defects"]),
              "syntax error -> CFEC_BAD_SCRIPT (not size-only pass)")
        good = "def main():\n    print('ok')\n\nif __name__ == '__main__':\n    main()\n"
        open(p, "w").write(good)
        snap2 = {"files": {"solution.py": {"size": len(good), "ext": ".py"}}}
        res2 = _reval(_format_spec("output/solution.py"), wd, snap2)
        check(not any("CFEC_BAD_SCRIPT" in d for d in res2["defects"]),
              "valid script passes the syntax gate")


def test_pdf_text_layer_gate():
    with tempfile.TemporaryDirectory() as wd:
        p = os.path.join(wd, "output", "calculations.pdf")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "wb").write(b"%PDF-1.4\n%%EOF\n")
        snap = {"files": {"calculations.pdf": {
            "size": 15, "ext": ".pdf", "magic": "%PDF-",
            "pdf_text_ok": False, "pdf_err": "E_PDF_ENCRYPTED"}}}
        res = _reval(_format_spec("output/calculations.pdf"), wd, snap)
        check(any("CFEC_BAD_PDF" in d and "E_PDF_ENCRYPTED" in d
                  for d in res["defects"]),
              "encrypted PDF -> CFEC_BAD_PDF E_PDF_ENCRYPTED")
        snap["files"]["calculations.pdf"].update(
            {"pdf_text_ok": False, "pdf_err": "E_PDF_NO_TEXT_LAYER"})
        res = _reval(_format_spec("output/calculations.pdf"), wd, snap)
        check(any("E_PDF_NO_TEXT_LAYER" in d for d in res["defects"]),
              "magic-only PDF -> E_PDF_NO_TEXT_LAYER")
        snap["files"]["calculations.pdf"].update(
            {"pdf_text_ok": True, "pdf_chars": 1200})
        res = _reval(_format_spec("output/calculations.pdf"), wd, snap)
        check(not any("CFEC_BAD_PDF" in d for d in res["defects"]),
              "text-layer PDF passes")


def test_docx_xml_gate():
    with tempfile.TemporaryDirectory() as wd:
        p = os.path.join(wd, "output", "memo.docx")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "wb").write(b"PK\x03\x04broken")
        snap = {"files": {"memo.docx": {
            "size": 10, "ext": ".docx", "docx_ok": False,
            "docx_err": "E_XML word/document.xml: mismatched tag"}}}
        res = _reval(_format_spec("output/memo.docx"), wd, snap)
        check(any("CFEC_BAD_DOCX" in d and "E_XML" in d
                  for d in res["defects"]),
              "malformed DOCX XML -> CFEC_BAD_DOCX E_XML")
        snap["files"]["memo.docx"].update({"docx_ok": True, "chars": 900})
        res = _reval(_format_spec("output/memo.docx"), wd, snap)
        check(not any("CFEC_BAD_DOCX" in d for d in res["defects"]),
              "valid DOCX passes")


def test_base_validate_contract_zip_root():
    snap = {"files": {"submission.zip": {
        "zip_ok": True, "members": ["constraint_register.xlsx"] + WIND[2:]
        + ["extra_note.txt"], "dir_members": ["templates/"]}},
        "dirs": ["templates/"]}
    spec = {"archive": "submission.zip", "dirs": ["templates/"],
            "files": [{"name": n, "role": "other"} for n in WIND]}
    defects = serve.validate_contract(spec, snap)
    joined = " | ".join(defects)
    check("C_ARCHIVE_ROOT_MISMATCH" in joined,
          "base gate: dir entries/nested -> C_ARCHIVE_ROOT_MISMATCH (dirs ignored)")
    check("C_ARCHIVE_EXTRA_MEMBER" in joined,
          "base gate: extra member -> C_ARCHIVE_EXTRA_MEMBER")


class Stub:
    async def log(self, msg):
        self.logs.append(str(msg))


def _agent(wd, fail_state=False):
    a = serve.Agent.__new__(serve.Agent)
    a.cfec_spec = {"status": "compiled", "deliverables": [], "stats": {}}
    a.session = Stub()
    a.session.logs = []
    a.cfec_evidence = None
    a.cfec_bounces = 0
    a._states = {}

    async def write_state(name, text):
        if fail_state and name == serve.CFEC_IFC_FINAL_FILE:
            raise RuntimeError("state disk full")
        a._states[name] = text
    a.write_state = write_state
    return a


def test_ifc_missing_state_and_write_error():
    with tempfile.TemporaryDirectory() as wd:
        a = _agent(wd)
        old = (serve.CFEC_EVIDENCE_ENABLED, serve.CFEC_IFC_FINAL_ENABLED)
        serve.CFEC_EVIDENCE_ENABLED = serve.CFEC_IFC_FINAL_ENABLED = True
        try:
            res = asyncio.run(a.cfec_ifc_final_check(
                {"ok": True, "defects": []}, wd))
        finally:
            serve.CFEC_EVIDENCE_ENABLED, serve.CFEC_IFC_FINAL_ENABLED = old
        st = res["ifc_final"]
        check(st["present"] is False and st["validated"] is False
              and st["status"] == "missing_expected_product",
              "missing model.ifc -> present=False validated=False status")
        check(st["validator_version"] == ce.CFEC_IFC_VALIDATOR_VERSION
              and "CFEC_IFC_FINAL_ENABLED=1" in st["trigger"],
              "missing state carries validator_version + full trigger")
    with tempfile.TemporaryDirectory() as wd:
        os.makedirs(os.path.join(wd, "output"))
        open(os.path.join(wd, "output", "model.ifc"), "w").write(
            ce.build_minimal_ifc(elements=[{"name": "W", "width_m": 1,
                                            "height_m": 1, "depth_m": 0.2}]))
        a = _agent(wd, fail_state=True)
        old = (serve.CFEC_EVIDENCE_ENABLED, serve.CFEC_IFC_FINAL_ENABLED)
        serve.CFEC_EVIDENCE_ENABLED = serve.CFEC_IFC_FINAL_ENABLED = True
        try:
            res = asyncio.run(a.cfec_ifc_final_check(
                {"ok": True, "defects": []}, wd))
        finally:
            serve.CFEC_EVIDENCE_ENABLED, serve.CFEC_IFC_FINAL_ENABLED = old
        check(res["ifc_final"].get("state_write_error"),
              "state write failure recorded, not silently swallowed")
        check(any("state write failed" in m for m in a.session.logs),
              "state write failure logged")


def test_ifc_run_provenance():
    ok = cfec.ifc_run_provenance({
        "rc": 0, "script_path": "output/solution.py",
        "script_sha256": "a" * 64, "command": "python3 solution.py model.ifc",
        "output_sha256": "b" * 64, "output_size": 2048,
        "ifs_available": True, "ifs_issues": 0, "baseline_ok": True})
    check(ok["ok"] and not ok["failure_codes"] and ok["output_sha256"] == "b" * 64,
          "grader success records script/output hashes + baseline_ok")
    failed = cfec.ifc_run_provenance({
        "rc": 1, "error": "traceback", "script_sha256": "a" * 64,
        "output_sha256": "", "output_size": 0})
    check("GRADER_SCRIPT_EXEC_FAILED" in failed["failure_codes"] and
          "GRADER_MODEL_IFC_MISSING" in failed["failure_codes"],
          "rc!=0 + no product -> EXEC_FAILED + MODEL_IFC_MISSING")
    missing = cfec.ifc_run_provenance({
        "rc": 0, "script_sha256": "a" * 64, "output_sha256": "",
        "output_size": 0, "ifs_available": False})
    check("GRADER_MODEL_IFC_MISSING" in missing["failure_codes"],
          "rc=0 but no output -> GRADER_MODEL_IFC_MISSING")
    invalid = cfec.ifc_run_provenance({
        "rc": 0, "script_sha256": "a" * 64, "output_sha256": "c" * 64,
        "output_size": 100, "ifs_available": True, "ifs_issues": 3,
        "baseline_ok": False})
    check("GRADER_MODEL_IFC_INVALID" in invalid["failure_codes"],
          "product fails baseline -> GRADER_MODEL_IFC_INVALID")
    check("output_sha256" in serve.HC_IFC_RUN_PY
          and "script_sha256" in serve.HC_IFC_RUN_PY
          and "baseline_ok" in serve.HC_IFC_RUN_PY,
          "hc_ifc_run helper emits provenance fields")
    check(serve.CFEC_GRADER_FILE == "cfec_grader.json",
          "C1-readable provenance state file registered")


def main():
    test_zip_valid_root_five()
    test_zip_nested_and_extra()
    test_zip_extra_only_and_case()
    test_python_syntax_gate()
    test_pdf_text_layer_gate()
    test_docx_xml_gate()
    test_base_validate_contract_zip_root()
    test_ifc_missing_state_and_write_error()
    test_ifc_run_provenance()
    if FAILS:
        print("STAGE_P2_06_PARSEABLE_FAIL", len(FAILS))
        return 1
    print("STAGE_P2_06_PARSEABLE_OK 9")
    return 0


if __name__ == "__main__":
    sys.exit(main())
