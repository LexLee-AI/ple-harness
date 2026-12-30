"""Regression tests for the 83bb225e solar fixes (fixes branch, 12-22).

Covers:
  A. HC_PROBE_PY resolves a bare deliverable name under output/ (and by walk).
  B. solar instruction -> parse_contract_spec -> hc_contract_check defects == [].
  C. M6 fallback: first probe misses, candidate probe (output/<name>) finds it.
  D. verify(): step-budget exhaustion is INVALID, not PASS.

Run:  ../.venv/bin/python tests/test_fixes_solar_hc_regression.py  (repo root)
"""

import asyncio
import json
import os
import pathlib
import subprocess
import sys
import tempfile

os.environ.setdefault("MODEL_NAME", "deepseek-ai/DeepSeek-V3.2")
os.environ.setdefault("MODEL_BASE_URL", "https://example.invalid/v1")
os.environ.setdefault("MODEL_API_KEY", "dummy")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
import serve  # noqa: E402
from test_v4_rubric import FakeSession, make_reply  # noqa: E402

SOLAR_INST = (
    "Interconnection Studies needs the supplemental review memo of record for"
    " the Bramwick Commons Solar application on feeder ALN-214 before the file"
    " goes back to the applicant, and the earlier memo is already"
    " countersigned. Review Bramwick_Commons_Screening_Memo_v1.docx against"
    " ALN-214_AMI_Interval_Load_Export.xlsx and the DER Program records as they"
    " stand at 07/14/2025, and issue the memo the procedure calls for, with the"
    " disposition it produces. Return your work as a single Word document named"
    " Bramwick_Commons_Screen_Memo.docx, giving each determination with the"
    " basis you relied on, and the call made one way or the other."
)
MEMO = "Bramwick_Commons_Screen_Memo.docx"


def _write_docx(path: str, n: int = 4000) -> None:
    import io, zipfile
    os.makedirs(os.path.dirname(path), exist_ok=True)
    body = "memo text " * (n // 10 + 1)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("[Content_Types].xml", "<Types/>")
        z.writestr("_rels/.rels", "<Relationships/>")
        z.writestr("word/document.xml",
                   '<w:document xmlns:w="http://schemas.openxmlformats.org/'
                   'wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>'
                   + body + "</w:t></w:r></w:p></w:body></w:document>")
    with open(path, "wb") as f:
        f.write(buf.getvalue())


def _run_probe(cfg: dict, cwd: str) -> dict:
    spath = os.path.join(cwd, "_probe.py")
    with open(spath, "w") as f:
        f.write(serve.HC_PROBE_PY)
    env = dict(os.environ)
    env["PLE_HC_IN"] = json.dumps(cfg)
    p = subprocess.run([sys.executable, spath], cwd=cwd, env=env,
                       capture_output=True, text=True, timeout=120)
    assert p.returncode == 0, p.stderr[-600:]
    return json.load(open(cfg["out"]))


def test_probe_resolves_bare_name_in_output():
    tmp = tempfile.mkdtemp(prefix="ple_fx_probe_")
    _write_docx(os.path.join(tmp, "output", MEMO))
    key = MEMO.lower()
    # (i) bare basename -> output/<name>
    data = _run_probe({"out": os.path.join(tmp, "p1.json"),
                       "deliverables": [MEMO]}, tmp)
    assert key in data["files"], data["files"].keys()
    assert data["files"][key]["size"] > 0
    # (ii) file two levels deep -> walk by basename
    tmp2 = tempfile.mkdtemp(prefix="ple_fx_probe2_")
    _write_docx(os.path.join(tmp2, "deliverables", "sub", MEMO))
    data2 = _run_probe({"out": os.path.join(tmp2, "p2.json"),
                        "deliverables": [MEMO]}, tmp2)
    assert key in data2["files"], data2["files"].keys()
    # (iii) absolute path still works
    tmp3 = tempfile.mkdtemp(prefix="ple_fx_probe3_")
    abs_p = os.path.join(tmp3, "output", MEMO)
    _write_docx(abs_p)
    data3 = _run_probe({"out": os.path.join(tmp3, "p3.json"),
                        "deliverables": [abs_p]}, tmp3)
    assert key in data3["files"], data3["files"].keys()
    print("  A probe resolves bare name in output/ + walk + abs ok")


def test_contract_solar_probe_validate_roundtrip():
    old = (serve.STATE_DIR, serve.HC_ROUNDS, serve.HC_MIN_SECONDS,
           serve.HARDCHECK_ENABLED)
    try:
        spec = serve.parse_contract_spec(SOLAR_INST)
        names = [f["name"] for f in spec["files"]]
        assert names == [MEMO], names
        tmp = tempfile.mkdtemp(prefix="ple_fx_m6_")
        os.makedirs(os.path.join(tmp, "ple_state"))
        _write_docx(os.path.join(tmp, "output", MEMO))
        serve.STATE_DIR = os.path.join(tmp, "ple_state")
        sess = FakeSession(tmp, SOLAR_INST, seconds=3600)
        ag = serve.Agent(sess)
        # deliverables parsed from the instruction carries the bare basename
        assert MEMO in ag.deliverables, ag.deliverables

        async def main():
            defects, info = await ag.hc_contract_check()
            assert defects == [], defects
            assert info["codes"] == [], info
            # cached snapshot must contain the resolved file
            assert MEMO.lower() in (ag.hc_snapshot or {}).get("files", {})
            await ag.hc_gate()  # full gate must not bounce on a present file
        asyncio.run(main())
        print("  B solar contract roundtrip (output/<bare name>) defects=[] ok")
    finally:
        (serve.STATE_DIR, serve.HC_ROUNDS, serve.HC_MIN_SECONDS,
         serve.HARDCHECK_ENABLED) = old


def test_contract_missing_file_fallback_probe():
    old = (serve.STATE_DIR, serve.HC_ROUNDS, serve.HC_MIN_SECONDS,
           serve.HARDCHECK_ENABLED)
    tmp = tempfile.mkdtemp(prefix="ple_fx_fb_")
    os.makedirs(os.path.join(tmp, "ple_state"))
    serve.STATE_DIR = os.path.join(tmp, "ple_state")
    calls = []

    async def fake_run_script(self, script_name, body, cfg, timeout):
        calls.append(list(cfg.get("deliverables") or []))
        if any("/" in str(p) for p in (cfg.get("deliverables") or [])):
            # fallback probe with output/<name> candidate finds the file
            return {"files": {MEMO.lower(): {"base": MEMO.lower(), "size": 4000,
                                             "ext": ".docx"}}, "dirs": []}
        return {"files": {}, "dirs": []}

    orig = serve.Agent.hc_run_script
    serve.Agent.hc_run_script = fake_run_script
    try:
        sess = FakeSession(tmp, SOLAR_INST, seconds=3600)
        ag = serve.Agent(sess)

        async def main():
            defects, info = await ag.hc_contract_check()
            assert defects == [], defects
            # first probe (bare) + one fallback probe with candidates
            assert len(calls) == 2, calls
            assert calls[0] == [MEMO], calls[0]
            assert "output/" + MEMO in calls[1], calls[1]
            assert any("fallback probe" in l for l in sess.logs), sess.logs
            # a truly missing file still yields C_MISSING_FILE after fallback
            calls.clear()
            sess2 = FakeSession(tmp, SOLAR_INST, seconds=3600)
            ag2 = serve.Agent(sess2)
            ag2.hc_probe_fallback = lambda cand: _none()
            d2, _ = await ag2.hc_contract_check()
            assert any(str(d).startswith("C_MISSING_FILE") for d in d2), d2
        asyncio.run(main())
        print("  C missing-file fallback probe ok")
    finally:
        serve.Agent.hc_run_script = orig
        (serve.STATE_DIR, serve.HC_ROUNDS, serve.HC_MIN_SECONDS,
         serve.HARDCHECK_ENABLED) = old


async def _none():
    return None


def test_verifier_step_budget_invalid_not_pass():
    old = serve.VERIFY_MAX_STEPS
    try:
        serve.VERIFY_MAX_STEPS = 3
        tmp = tempfile.mkdtemp(prefix="ple_fx_vinv_")
        pathlib.Path(tmp, "output").mkdir()
        pathlib.Path(tmp, "output/report.md").write_text("the answer is 42")
        sess = FakeSession(tmp, "Save the report to `output/report.md`.", 3600)

        async def fake_complete(self, tool_choice="auto", reserve=None, head=None):
            return make_reply(calls=[("bash", {"command": "cat output/report.md"})])

        async def main():
            agent = serve.Agent(sess)
            orig = serve.Agent.complete
            serve.Agent.complete = fake_complete
            try:
                return await agent.verify()
            finally:
                serve.Agent.complete = orig

        passed, issues, _ = asyncio.run(main())
        assert passed is False, (passed, issues)
        assert serve.verify_invalid(issues), issues
        assert any("verdict = INVALID" in l for l in sess.logs), sess.logs
        assert not any("verdict = PASS" in l for l in sess.logs), sess.logs
        # a real FAIL list is not mistaken for the INVALID sentinel
        assert not serve.verify_invalid(["1. wrong number"])
        print("  D verifier step-budget INVALID (not PASS) ok")
    finally:
        serve.VERIFY_MAX_STEPS = old


if __name__ == "__main__":
    test_probe_resolves_bare_name_in_output()
    test_contract_solar_probe_validate_roundtrip()
    test_contract_missing_file_fallback_probe()
    test_verifier_step_budget_invalid_not_pass()
    print("all solar regression fixes tests passed")