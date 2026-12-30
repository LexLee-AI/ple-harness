"""P2-07: provenance closure (final IFC binding, gate fail semantics,
state-write elevation) + probe-level real fixtures (QA #199 B3)."""
import asyncio
import builtins
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
import zipfile
import zlib

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import cfec  # noqa: E402
import cfec_evidence as ce  # noqa: E402
import serve  # noqa: E402

FAILS = []


def check(cond, msg):
    if not cond:
        FAILS.append(msg)
        print("FAIL", msg)
        raise AssertionError(msg)
    else:
        print("PASS", msg)


WIND = ["lateral_schedule.xlsx", "diaphragm_plan.dxf",
        "constraint_register.xlsx", "calculations.pdf", "design_basis.md"]
SHA_A = "a" * 64
SHA_B = "b" * 64


# ---------------------------------------------------------------- provenance
def test_final_binding_equal():
    prov = cfec.ifc_run_provenance({
        "rc": 0, "script_path": "output/solution.py", "script_sha256": SHA_A,
        "command": "python3 solution.py /tmp/model.ifc",
        "model_path": "/tmp/model.ifc", "output_sha256": SHA_B,
        "output_size": 512, "ifs_available": True, "ifs_issues": 0,
        "baseline_ok": True,
        "final_output_path": "output/model.ifc",
        "final_output_sha256": SHA_B, "final_output_size": 512})
    check(prov["ok"] and prov["match"] is True and prov["final_present"],
          "temp==final hash -> ok, match=True")
    check(prov["temp_output_sha256"] == SHA_B
          and prov["final_output_sha256"] == SHA_B
          and prov["temp_output_path"] == "/tmp/model.ifc",
          "temp/final paths+hashes kept as separate fields")


def test_final_binding_mismatch():
    prov = cfec.ifc_run_provenance({
        "rc": 0, "script_sha256": SHA_A, "model_path": "/tmp/model.ifc",
        "output_sha256": SHA_A, "output_size": 512,
        "ifs_available": True, "ifs_issues": 0, "baseline_ok": True,
        "final_output_path": "output/model.ifc",
        "final_output_sha256": SHA_B, "final_output_size": 600})
    check(prov["match"] is False and not prov["ok"],
          "temp!=final hash -> match=False, not ok")
    check("GRADER_MODEL_IFC_INVALID" in prov["failure_codes"],
          "temp!=final -> GRADER_MODEL_IFC_INVALID")
    check(prov["final_output_sha256"] == SHA_B
          and prov["temp_output_sha256"] == SHA_A,
          "mismatch keeps both hashes (final is never replaced by temp)")


def test_final_binding_absent():
    prov = cfec.ifc_run_provenance({
        "rc": 0, "script_sha256": SHA_A, "model_path": "/tmp/model.ifc",
        "output_sha256": SHA_A, "output_size": 512,
        "ifs_available": True, "ifs_issues": 0, "baseline_ok": True})
    check(prov["ok"] and prov["final_present"] is False
          and prov["match"] is None,
          "solution.py-only delivery: final_present=False, match=None, pass")


def test_final_binding_read_error_unit():
    prov = cfec.ifc_run_provenance({
        "rc": 0, "script_sha256": SHA_A, "model_path": "/tmp/model.ifc",
        "output_sha256": SHA_B, "output_size": 512,
        "ifs_available": True, "ifs_issues": 0, "baseline_ok": True,
        "final_output_path": "output/model.ifc",
        "final_output_error": "Permission denied"})
    check(prov["final_present"] is True
          and prov["final_output_error"] == "Permission denied",
          "unreadable final IFC keeps path+error, final_present=True")
    check(not prov["ok"]
          and "GRADER_MODEL_IFC_INVALID" in prov["failure_codes"],
          "unreadable final IFC -> GRADER_MODEL_IFC_INVALID fail-closed")


def test_hc_gate_fails_on_final_read_error():
    with tempfile.TemporaryDirectory() as wd:
        _write_final_ifc(wd)
        a = _gate_agent(wd, SHA_B)
        real_open = builtins.open

        def blocked(path, *args, **kwargs):
            if str(path).endswith(os.path.join("output", "model.ifc")):
                raise PermissionError("final IFC is unreadable")
            return real_open(path, *args, **kwargs)

        builtins.open = blocked
        try:
            defects, info = asyncio.run(a.hc_contract_check())
        finally:
            builtins.open = real_open
        prov = info["ifc_run_provenance"]
        joined = " | ".join(defects)
        check("final IFC is unreadable" in prov.get("final_output_error", ""),
              "gate: read failure preserved in final_output_error")
        check(bool(prov.get("failure_codes"))
              and "GRADER_MODEL_IFC_INVALID" in prov["failure_codes"],
              "gate: read failure -> non-empty failure_codes INVALID")
        check(prov.get("gate_fail") is True and prov.get("ok") is False,
              "gate: read failure -> gate_fail=True, ok=False")
        check("C_CFEC_GRADER_PROVENANCE" in joined
              and "GRADER_MODEL_IFC_INVALID" in joined,
              "gate: read failure -> final C_CFEC_GRADER_PROVENANCE defect")


def test_provenance_defects_helper():
    bad = {"ok": False, "failure_codes": ["GRADER_MODEL_IFC_INVALID"],
           "match": False}
    ds = serve._hc_provenance_defects(bad)
    check(len(ds) == 1 and ds[0].startswith("C_CFEC_GRADER_PROVENANCE")
          and "GRADER_MODEL_IFC_INVALID" in ds[0]
          and "hash mismatch" in ds[0],
          "provenance failure -> explicit gate defect")
    check(serve._hc_provenance_defects({"ok": True, "failure_codes": []}) == [],
          "provenance ok -> no defect")
    sw = serve._hc_provenance_defects({
        "ok": False, "failure_codes": ["GRADER_MODEL_IFC_MISSING"],
        "state_write_error": "disk full"})
    check("grader state write failed" in sw[0],
          "state write error is carried into the gate defect")


# ----------------------------------------------------- HC gate integration
class Sess:
    def __init__(self, wd):
        self.workdir = wd
        self.instruction = (
            "Build the IFC model: output/solution.py writes the model to "
            "sys.argv[1].")
        self.logs = []

    async def log(self, msg):
        self.logs.append(str(msg))


def _gate_agent(wd, temp_sha, fail_grader_state=False):
    a = serve.Agent.__new__(serve.Agent)
    a.session = Sess(wd)
    a.hc_contract = {
        "archive": None,
        "files": [{"name": "output/solution.py", "role": "script",
                   "ext": ".py"}],
    }
    a.deliverables = ["output/solution.py"]
    a.hc_snapshot = None
    a.states = {}
    a.grader_state_fail = fail_grader_state

    async def probe():
        return {"files": {"solution.py": {
            "size": 120, "ext": ".py", "chars": 120}}}
    a.hc_probe = probe

    async def run_script(name, py, cfg, timeout):
        return {"ifc_run": {
            "script": cfg.get("script"), "ok": True, "rc": 0,
            "script_path": os.path.join(wd, "output", "solution.py"),
            "script_sha256": SHA_A,
            "command": "python3 output/solution.py /tmp/out/model.ifc",
            "model_path": "/tmp/out/model.ifc",
            "output_sha256": temp_sha, "output_size": 512,
            "ifs_available": True, "ifs_issues": 0, "baseline_ok": True}}
    a.hc_run_script = run_script

    async def write_state(name, text):
        if fail_grader_state and name == serve.CFEC_GRADER_FILE:
            raise RuntimeError("state dir read-only")
        a.states[name] = text
    a.write_state = write_state

    async def save(spec, snap, defects):
        return None
    a.hc_save_contract = save
    a.hc_save_contract = save

    async def syntax():
        return None
    a._latest_python_syntax_error = syntax
    return a


def _write_final_ifc(wd, data=b"ISO-10303-21;\nHEADER;\nENDSEC;\n"):
    p = os.path.join(wd, "output", "model.ifc")
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as f:
        f.write(data)
    return hashlib.sha256(data).hexdigest()


def test_hc_gate_fails_on_mismatch():
    with tempfile.TemporaryDirectory() as wd:
        final_sha = _write_final_ifc(wd)
        a = _gate_agent(wd, SHA_A)
        defects, info = asyncio.run(a.hc_contract_check())
        joined = " | ".join(defects)
        check("C_CFEC_GRADER_PROVENANCE" in joined
              and "GRADER_MODEL_IFC_INVALID" in joined,
              "HC gate: temp/final mismatch -> final gate defect")
        prov = info["ifc_run_provenance"]
        check(prov["match"] is False
              and prov["final_output_sha256"] == final_sha
              and prov["temp_output_sha256"] == SHA_A,
              "HC gate: provenance carries final sha and mismatch flag")


def test_hc_gate_passes_on_match():
    with tempfile.TemporaryDirectory() as wd:
        final_sha = _write_final_ifc(wd)
        a = _gate_agent(wd, final_sha)
        defects, info = asyncio.run(a.hc_contract_check())
        check(not any("C_CFEC_GRADER_PROVENANCE" in d for d in defects),
              "HC gate: identical temp/final IFC -> no provenance defect")
        check(info["ifc_run_provenance"]["match"] is True,
              "HC gate: match=True recorded")


def test_hc_gate_fails_on_grader_state_write():
    with tempfile.TemporaryDirectory() as wd:
        final_sha = _write_final_ifc(wd)
        a = _gate_agent(wd, final_sha, fail_grader_state=True)
        defects, info = asyncio.run(a.hc_contract_check())
        joined = " | ".join(defects)
        check("C_CFEC_GRADER_PROVENANCE" in joined
              and "grader state write failed" in joined,
              "HC gate: cfec_grader.json write failure -> gate defect")
        check("cfec_grader.json" in " ".join(
            info.get("state_write_errors") or []),
            "HC gate: write failure also in info.state_write_errors")


# ------------------------------------------------ cfec state-write elevation
class Stub:
    def __init__(self):
        self.logs = []

    async def log(self, msg):
        self.logs.append(str(msg))


def test_ifc_final_state_write_is_final_defect():
    with tempfile.TemporaryDirectory() as wd:
        os.makedirs(os.path.join(wd, "output"))
        with open(os.path.join(wd, "output", "model.ifc"), "w") as f:
            f.write(ce.build_minimal_ifc(elements=[
                {"name": "W", "width_m": 1, "height_m": 1, "depth_m": 0.2}]))
        a = serve.Agent.__new__(serve.Agent)
        a.cfec_spec = {"status": "compiled", "deliverables": [], "stats": {}}
        a.session = Stub()
        a.cfec_evidence = None

        async def write_state(name, text):
            raise RuntimeError("state disk full")
        a.write_state = write_state
        old = (serve.CFEC_EVIDENCE_ENABLED, serve.CFEC_IFC_FINAL_ENABLED)
        serve.CFEC_EVIDENCE_ENABLED = serve.CFEC_IFC_FINAL_ENABLED = True
        try:
            res = asyncio.run(a.cfec_ifc_final_check(
                {"ok": True, "defects": []}, wd))
        finally:
            serve.CFEC_EVIDENCE_ENABLED, serve.CFEC_IFC_FINAL_ENABLED = old
        check(res["ok"] is False,
              "ifc_final state write failure -> res.ok=False")
        check(any(str(d).startswith("CFEC_IFC_STATE_WRITE_ERROR")
                  for d in res["defects"]),
              "ifc_final state write failure -> final defect")
        check(any("cfec_ifc_final.json" in e
                  for e in res.get("state_write_errors") or []),
              "ifc_final state write failure -> state_write_errors summary")


# ------------------------------------------------- probe-level real fixtures
def _run_script(script, cfg, wd):
    sp = os.path.join(wd, "_probe_run.py")
    with open(sp, "w") as f:
        f.write(script)
    env = dict(os.environ)
    env["PLE_HC_IN"] = json.dumps(cfg)
    p = subprocess.run([sys.executable, sp], cwd=wd, env=env,
                       capture_output=True, text=True, timeout=180)
    assert p.returncode == 0, p.stderr[-800:]
    with open(cfg["out"]) as f:
        return json.load(f)


def _probe(name, data, wd):
    p = os.path.join(wd, "output", name)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as f:
        f.write(data)
    cfg = {"out": os.path.join(wd, "probe_%s.json" % abs(hash(name))),
           "deliverables": [name]}
    data_out = _run_script(serve.HC_PROBE_PY, cfg, wd)
    rec = data_out["files"].get(name.lower())
    assert rec, (name, data_out["files"].keys())
    return rec


def test_probe_encrypted_pdf():
    with tempfile.TemporaryDirectory() as wd:
        pdf = (b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
               b"2 0 obj<</Type/Pages/Count 0/Kids[]>>endobj\n"
               b"trailer<</Root 1 0 R/Encrypt 9 0 R>>\n%%EOF\n")
        rec = _probe("encrypted.pdf", pdf, wd)
        check(rec.get("pdf_text_ok") is False
              and rec.get("pdf_err") == "E_PDF_ENCRYPTED",
              "probe: encrypted PDF -> E_PDF_ENCRYPTED")


def test_probe_no_text_pdf():
    with tempfile.TemporaryDirectory() as wd:
        pdf = (b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
               b"2 0 obj<</Type/Pages/Count 1/Kids[3 0 R]>>endobj\n"
               b"3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 10 10]"
               b"/Contents 4 0 R>>endobj\n"
               b"4 0 obj<</Length 0>>stream\n\nendstream endobj\n"
               b"trailer<</Root 1 0 R>>\n%%EOF\n")
        rec = _probe("blank.pdf", pdf, wd)
        check(rec.get("pdf_text_ok") is False
              and rec.get("pdf_err") == "E_PDF_NO_TEXT_LAYER",
              "probe: no text layer -> E_PDF_NO_TEXT_LAYER")


def test_probe_text_pdf_passes():
    with tempfile.TemporaryDirectory() as wd:
        body = b"BT /F1 12 Tf (Hello memo body) Tj ET"
        comp = zlib.compress(body)
        pdf = (b"%PDF-1.4\n1 0 obj<</Type/Catalog/Pages 2 0 R>>endobj\n"
               b"2 0 obj<</Type/Pages/Count 1/Kids[3 0 R]>>endobj\n"
               b"3 0 obj<</Type/Page/Parent 2 0 R/MediaBox[0 0 200 200]"
               b"/Contents 4 0 R>>endobj\n"
               b"4 0 obj<</Length " + str(len(comp)).encode()
               + b"/Filter/FlateDecode>>stream\n"
               + comp + b"\nendstream endobj\n"
               b"trailer<</Root 1 0 R>>\n%%EOF\n")
        rec = _probe("text.pdf", pdf, wd)
        check(rec.get("pdf_text_ok") is True and rec.get("pdf_chars", 0) > 5,
              "probe: text PDF passes text-layer gate")


def test_probe_docx_xml():
    with tempfile.TemporaryDirectory() as wd:
        bad = io.BytesIO()
        with zipfile.ZipFile(bad, "w") as z:
            z.writestr("[Content_Types].xml", "<Types/>")
            z.writestr("_rels/.rels", "<Relationships/>")
            z.writestr("word/document.xml",
                       "<w:document><w:body><w:p>broken</w:p></w:body>"
                       "</w:document>")
        rec = _probe("bad.docx", bad.getvalue(), wd)
        check(rec.get("docx_ok") is False and "E_XML" in rec.get("docx_err", ""),
              "probe: malformed DOCX XML -> docx_ok=False E_XML")
        good = io.BytesIO()
        with zipfile.ZipFile(good, "w") as z:
            z.writestr("[Content_Types].xml", "<Types/>")
            z.writestr("_rels/.rels", "<Relationships/>")
            z.writestr("word/document.xml",
                       '<w:document xmlns:w="http://schemas.openxmlformats.org/'
                       'wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>'
                       'valid memo body text</w:t></w:r></w:p></w:body>'
                       '</w:document>')
        rec2 = _probe("good.docx", good.getvalue(), wd)
        check(rec2.get("docx_ok") is True and rec2.get("chars", 0) > 5,
              "probe: valid DOCX passes XML gate")


def test_probe_zip_root_and_extra():
    with tempfile.TemporaryDirectory() as wd:
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as z:
            z.writestr("nested/constraint_register.xlsx", b"x")
            for n in (WIND[0], WIND[1], WIND[3], WIND[4]):
                z.writestr(n, b"x")
            z.writestr("extra_note.txt", b"x")
        rec = _probe("submission.zip", buf.getvalue(), wd)
        check(rec.get("zip_ok") is True and "extra_note.txt" in rec.get("members"),
              "probe: ZIP members enumerated for the gate")
        spec = {"archive": "submission.zip", "dirs": [], "files": [
            {"name": n, "role": "other"} for n in WIND]}
        defects = serve.validate_contract(spec, {"files": {"submission.zip": rec}})
        joined = " | ".join(defects)
        check("C_ARCHIVE_ROOT_MISMATCH" in joined,
              "probe->gate: nested member -> C_ARCHIVE_ROOT_MISMATCH")
        check("C_ARCHIVE_EXTRA_MEMBER" in joined,
              "probe->gate: extra root member -> C_ARCHIVE_EXTRA_MEMBER")


def test_ifc_run_syntax_error_probe():
    with tempfile.TemporaryDirectory() as wd:
        os.makedirs(os.path.join(wd, "output"))
        with open(os.path.join(wd, "output", "solution.py"), "w") as f:
            f.write("def build(:\n    return 1\n")
        out = os.path.join(wd, "ifc_run.json")
        data = _run_script(serve.HC_IFC_RUN_PY,
                           {"out": out, "script": "output/solution.py"}, wd)
        ir = data["ifc_run"]
        check(isinstance(ir.get("py_syntax_error"), dict)
              and ir["py_syntax_error"].get("line") == 1,
              "hc_ifc_run: real syntax-error .py -> py_syntax_error line 1")
        check(ir.get("script_sha256") and "py_syntax_error" in ir,
              "hc_ifc_run: script hash recorded before compile gate")


def main():
    test_final_binding_equal()
    test_final_binding_mismatch()
    test_final_binding_absent()
    test_final_binding_read_error_unit()
    test_hc_gate_fails_on_final_read_error()
    test_provenance_defects_helper()
    test_hc_gate_fails_on_mismatch()
    test_hc_gate_passes_on_match()
    test_hc_gate_fails_on_grader_state_write()
    test_ifc_final_state_write_is_final_defect()
    test_probe_encrypted_pdf()
    test_probe_no_text_pdf()
    test_probe_text_pdf_passes()
    test_probe_docx_xml()
    test_probe_zip_root_and_extra()
    test_ifc_run_syntax_error_probe()
    if FAILS:
        print("STAGE_P2_07_PROVENANCE_FAIL", len(FAILS))
        return 1
    print("STAGE_P2_07_PROVENANCE_OK 16")
    return 0


if __name__ == "__main__":
    sys.exit(main())
