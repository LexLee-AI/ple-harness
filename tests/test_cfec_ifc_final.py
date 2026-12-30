"""P2-05: automatic IFC final revalidation for MEP `output/model.ifc`."""
import asyncio
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import cfec_evidence as ce  # noqa: E402
import serve  # noqa: E402

FAILS = []


def check(cond, msg):
    if not cond:
        FAILS.append(msg)
        print("FAIL", msg)
    else:
        print("PASS", msg)


def _model():
    return ce.build_minimal_ifc(
        elements=[{"name": "Wall", "width_m": 2.0, "height_m": 1.0,
                   "depth_m": 0.2}])


def _mutations():
    t = _model()
    lines = t.splitlines()
    return {
        "MEP-04": "\n".join(l for l in lines if "IFCPROJECT" not in l),
        "MEP-05": "\n".join(l for l in lines if not l.startswith("ISO-10303-21")),
        "MEP-06": t.replace("'0Dc6dhlKgUMFzGGKSSzKym'", "'BAD'"),
        "MEP-07": t.replace("'Wall',$,$,#28,#32,$,$);", "'Wall',$,$,$,#32,$,$);"),
        "MEP-08": t.replace(",0.2);", ",0.);"),
        "MEP-09": t.replace("(0.,0.,0.)", "(1e12,0.,0.)"),
        "MEP-10": t.replace(".LENGTHUNIT.,$,.METRE.", ".LENGTHUNIT.,$,.FOOT."),
    }


EXPECTED = {
    "MEP-04": "E_IFC_PROJECT",
    "MEP-05": "E_IFC_HEADER",
    "MEP-06": "E_IFC_GUID",
    "MEP-07": "E_IFC_NO_PLACEMENT",
    "MEP-08": "E_IFC_SOLID",
    "MEP-09": "E_IFC_POINT",
    "MEP-10": "E_IFC_UNIT",
}


class Stub:
    async def log(self, msg):
        self.logs.append(str(msg))

    async def read_file(self, path):
        # Test-only fake for the task container reader; production never
        # falls back to a harness-local open().
        with open(path, "rb") as fh:
            return fh.read()


def agent(wd):
    a = serve.Agent.__new__(serve.Agent)
    a.cfec_spec = {"status": "compiled",
                   "deliverables": [{"id": "D1", "name": "output/solution.py",
                                     "path": "output/solution.py",
                                     "ext": ".py"}],
                   "stats": {"obligations": 1, "checkable_obligations": 1}}
    a.session = Stub()
    a.session.logs = []
    a.messages = []
    a.cfec_bounces = 0
    a.cfec_evidence = None
    a.cfec_evidence_audit = None
    a._states = {}

    async def write_state(name, text):
        a._states[name] = text
    a.write_state = write_state
    return a


def _run(a, wd, res=None):
    res = res if res is not None else {
        "schema_version": "cfec-revalidation/1", "ok": True, "defects": [],
        "artifact_hashes": {}, "final_artifact_sha256": "p1hash",
        "checked_obligations": 1, "failed_obligations": 0}
    return asyncio.run(a.cfec_ifc_final_check(res, wd))


def test_base_valid_ifc():
    with tempfile.TemporaryDirectory() as wd:
        os.makedirs(os.path.join(wd, "output"))
        open(os.path.join(wd, "output", "model.ifc"), "w").write(_model())
        a = agent(wd)
        old_ev, old_ifc = serve.CFEC_EVIDENCE_ENABLED, serve.CFEC_IFC_FINAL_ENABLED
        serve.CFEC_EVIDENCE_ENABLED, serve.CFEC_IFC_FINAL_ENABLED = True, True
        try:
            res = _run(a, wd)
        finally:
            serve.CFEC_EVIDENCE_ENABLED, serve.CFEC_IFC_FINAL_ENABLED = old_ev, old_ifc
        check(res["ifc_final"]["present"] is True, "valid model.ifc detected")
        check(res["ok"] and not res["ifc_final"]["defects"],
              "valid model.ifc has zero defects")
        art = res["ifc_final"]["artifacts"][0]
        check(art["validator"] == "cfec_evidence.revalidate_ifc_text",
              "validator function name recorded")
        check(art["validator_version"] == ce.CFEC_IFC_VALIDATOR_VERSION,
              "validator version recorded for reproducibility")
        check(art["codes"] == [] and art["trigger"],
              "raw defect codes + trigger condition recorded")
        check(len(art["artifact_sha256"]) == 64 and art["baseline_ok"],
              "artifact sha256 + baseline recorded")
        check(serve.CFEC_IFC_FINAL_FILE in a._states,
              "ifc audit state written to cfec_ifc_final.json")


def test_seven_mep_defects_auto_detected():
    for name, text in _mutations().items():
        with tempfile.TemporaryDirectory() as wd:
            os.makedirs(os.path.join(wd, "output"))
            open(os.path.join(wd, "output", "model.ifc"), "w").write(text)
            a = agent(wd)
            old_ev, old_ifc = (serve.CFEC_EVIDENCE_ENABLED,
                               serve.CFEC_IFC_FINAL_ENABLED)
            serve.CFEC_EVIDENCE_ENABLED, serve.CFEC_IFC_FINAL_ENABLED = True, True
            try:
                res = _run(a, wd)
            finally:
                serve.CFEC_EVIDENCE_ENABLED, serve.CFEC_IFC_FINAL_ENABLED = (
                    old_ev, old_ifc)
            joined = " | ".join(res["ifc_final"]["defects"])
            check(EXPECTED[name] in joined, "%s auto-detected via %s" % (
                name, EXPECTED[name]))
            check(res["ok"] is False, "%s fails the final gate" % name)
            check(res["defect_sources"]["p2_ifc"] == len(res["ifc_final"]["defects"]),
                  "%s defect accounting separates p1/p2" % name)
        art = res["ifc_final"]["artifacts"][0]
        check(len(art["artifact_sha256"]) == 64 and art["codes"],
              "%s records artifact sha256 + raw E_IFC_* codes" % name)
        check(any(d in res["defects"] for d in res["ifc_final"]["defects"]),
              "%s IFC defects merged into cfec_revalidation defects" % name)


def test_no_model_ifc_unaffected():
    with tempfile.TemporaryDirectory() as wd:
        os.makedirs(os.path.join(wd, "output"))
        a = agent(wd)
        old_ev, old_ifc = serve.CFEC_EVIDENCE_ENABLED, serve.CFEC_IFC_FINAL_ENABLED
        serve.CFEC_EVIDENCE_ENABLED, serve.CFEC_IFC_FINAL_ENABLED = True, True
        try:
            res = _run(a, wd)
        finally:
            serve.CFEC_EVIDENCE_ENABLED, serve.CFEC_IFC_FINAL_ENABLED = old_ev, old_ifc
        check(res["ok"] is True and res["ifc_final"]["present"] is False,
              "no model.ifc -> present=False, gate unchanged")


def test_disabled_keeps_old_behavior():
    with tempfile.TemporaryDirectory() as wd:
        os.makedirs(os.path.join(wd, "output"))
        open(os.path.join(wd, "output", "model.ifc"), "w").write(
            "\n".join(l for l in _model().splitlines() if "IFCPROJECT" not in l))
        a = agent(wd)
        old_ev = serve.CFEC_EVIDENCE_ENABLED
        serve.CFEC_EVIDENCE_ENABLED = False
        try:
            res = _run(a, wd)
        finally:
            serve.CFEC_EVIDENCE_ENABLED = old_ev
        check("ifc_final" not in res and res["ok"] is True,
              "evidence OFF -> no IFC scan, old result untouched")


def test_fail_closed_on_exception():
    with tempfile.TemporaryDirectory() as wd:
        os.makedirs(os.path.join(wd, "output"))
        open(os.path.join(wd, "output", "model.ifc"), "w").write(_model())
        a = agent(wd)
        old_ev, old_ifc = serve.CFEC_EVIDENCE_ENABLED, serve.CFEC_IFC_FINAL_ENABLED
        old_fn = ce.audit_ifc_artifact

        def boom(*args, **kwargs):
            raise RuntimeError("forced audit failure")
        serve.CFEC_EVIDENCE_ENABLED, serve.CFEC_IFC_FINAL_ENABLED = True, True
        ce.audit_ifc_artifact = boom
        try:
            res = _run(a, wd)
        finally:
            ce.audit_ifc_artifact = old_fn
            serve.CFEC_EVIDENCE_ENABLED, serve.CFEC_IFC_FINAL_ENABLED = old_ev, old_ifc
        joined = " | ".join(res["ifc_final"]["defects"])
        check("CFEC_IFC_REVALIDATION_ERROR" in joined,
              "audit exception -> explicit defect (fail-closed)")
        check(res["ok"] is False, "audit exception cannot pass silently")


def test_declared_ifc_not_double_scanned():
    with tempfile.TemporaryDirectory() as wd:
        os.makedirs(os.path.join(wd, "output"))
        open(os.path.join(wd, "output", "model.ifc"), "w").write(_model())
        a = agent(wd)
        a.cfec_spec["deliverables"].append(
            {"id": "D2", "name": "output/model.ifc", "path": "output/model.ifc",
             "ext": ".ifc"})
        old_ev, old_ifc = serve.CFEC_EVIDENCE_ENABLED, serve.CFEC_IFC_FINAL_ENABLED
        serve.CFEC_EVIDENCE_ENABLED, serve.CFEC_IFC_FINAL_ENABLED = True, True
        try:
            res = _run(a, wd)
        finally:
            serve.CFEC_EVIDENCE_ENABLED, serve.CFEC_IFC_FINAL_ENABLED = old_ev, old_ifc
        check(res["ifc_final"]["present"] is False,
              "spec-declared .ifc is left to audit_final (no double scan)")


def test_final_check_chain_calls_ifc_audit():
    """The real cfec_final_check path must reach the IFC audit (not manual)."""
    with tempfile.TemporaryDirectory() as wd:
        os.makedirs(os.path.join(wd, "output"))
        open(os.path.join(wd, "output", "model.ifc"), "w").write(
            "\n".join(l for l in _model().splitlines() if "IFCPROJECT" not in l))
        a = agent(wd)
        a.session.instruction = "Write output/solution.py and the model it emits."
        a.session.workdir = wd
        a.deliverables = []

        async def probe():
            return {}
        a.hc_probe = probe
        old_ev, old_ifc = serve.CFEC_EVIDENCE_ENABLED, serve.CFEC_IFC_FINAL_ENABLED
        old_cfec = serve.CFEC_ENABLED
        old_reval = serve.cfec.revalidate_deliverable_spec

        def fake_reval(spec, snap, **kwargs):
            return {"schema_version": "cfec-revalidation/1", "ok": True,
                    "defects": [], "artifact_hashes": {},
                    "final_artifact_sha256": "p1hash",
                    "checked_obligations": 1, "failed_obligations": 0}
        serve.CFEC_EVIDENCE_ENABLED, serve.CFEC_IFC_FINAL_ENABLED = True, True
        serve.CFEC_ENABLED = True
        serve.cfec.revalidate_deliverable_spec = fake_reval
        try:
            ok, defects, res = asyncio.run(a.cfec_final_check())
        finally:
            serve.cfec.revalidate_deliverable_spec = old_reval
            serve.CFEC_ENABLED = old_cfec
            serve.CFEC_EVIDENCE_ENABLED, serve.CFEC_IFC_FINAL_ENABLED = old_ev, old_ifc
        check(ok is False and res["ifc_final"]["present"],
              "cfec_final_check reaches IFC audit and fails the gate")
        check(any("E_IFC_PROJECT" in d for d in defects),
              "MEP-04 defect surfaces from the automatic final_check chain")


def main():
    test_base_valid_ifc()
    test_seven_mep_defects_auto_detected()
    test_no_model_ifc_unaffected()
    test_disabled_keeps_old_behavior()
    test_fail_closed_on_exception()
    test_declared_ifc_not_double_scanned()
    test_final_check_chain_calls_ifc_audit()
    if FAILS:
        print("STAGE_P2_05_IFC_FINAL_FAIL", len(FAILS))
        return 1
    print("STAGE_P2_05_IFC_FINAL_OK 8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
