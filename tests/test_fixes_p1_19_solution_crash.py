"""P1-19: pre-run checks solution.py; rc!=0/timeout -> C_SOLUTION_CRASH fatal."""
import json
import os
import subprocess
import sys
import tempfile
import types

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import serve  # noqa: E402


def _run_probe(td, cfg, timeout=30):
    cfg = dict(cfg, out=os.path.join(td, "out.json"))
    env = dict(os.environ, PLE_HC_IN=json.dumps(cfg))
    r = subprocess.run([sys.executable, "-c", serve.HC_IFC_RUN_PY], cwd=td,
                       env=env, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr[-300:]
    return json.load(open(cfg["out"]))["ifc_run"]


def main():
    # direct defect formatting: rc!=0 keeps last 800 chars of stderr and is fatal
    tail = "Traceback (most recent call last):\n  File \"solution.py\", line 153\n" + "x" * 900 + "\nAttributeError: 'IfcColumn' object has no attribute 'OverallHeight'"
    d = serve._hc_ifc_run_defects({"script": "output/solution.py", "ok": False,
                                   "rc": 1, "sec": 12.3, "error": "no output at argv[1]",
                                   "stderr_tail": tail[-800:]})
    assert len(d) == 1 and d[0].startswith("C_SOLUTION_CRASH:"), d
    assert "OverallHeight" in d[0] and "rc=1" in d[0], d
    assert "C_SOLUTION_CRASH" in serve.HC_FATAL_CODES
    # timeout also C_SOLUTION_CRASH
    dt = serve._hc_ifc_run_defects({"script": "output/solution.py", "ok": False,
                                    "error": "timeout after 30s", "sec": 30.1})
    assert dt and dt[0].startswith("C_SOLUTION_CRASH:") and "超时" in dt[0], dt
    # missing output with rc=0 stays C_IFC_NO_OUTPUT (existing contract)
    dn = serve._hc_ifc_run_defects({"script": "output/solution.py", "ok": False,
                                    "rc": 0, "error": "no output at argv[1]"})
    assert dn and dn[0].startswith("C_IFC_NO_OUTPUT:"), dn

    # real probe: generic (expect_ifc=False) solution.py crash -> stderr_tail + C_SOLUTION_CRASH
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "output"))
        with open(os.path.join(td, "output", "solution.py"), "w") as f:
            f.write("raise AttributeError(\"'IfcColumn' object has no attribute 'OverallHeight'\")\n")
        ir = _run_probe(td, {"script": "output/solution.py", "timeout": 30,
                             "expect_ifc": False})
        assert ir["rc"] != 0 and ir["ok"] is False, ir
        assert "OverallHeight" in ir.get("stderr_tail", ""), ir
        dd = serve._hc_ifc_run_defects(ir)
        assert len(dd) == 1 and dd[0].startswith("C_SOLUTION_CRASH:"), dd
        assert "OverallHeight" in dd[0], dd

    # generic probe with rc=0 -> ok, no defect even without IFC output
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "output"))
        with open(os.path.join(td, "output", "solution.py"), "w") as f:
            f.write("print('ok')\n")
        ir = _run_probe(td, {"script": "output/solution.py", "timeout": 30,
                             "expect_ifc": False})
        assert ir["ok"] is True and ir["rc"] == 0, ir
        assert serve._hc_ifc_run_defects(ir) == [], serve._hc_ifc_run_defects(ir)

    # cfg enable gate: non-IFC only with explicit solution.py + sys.argv[1]
    inst = "Deliver output/solution.py; the grader runs it and passes sys.argv[1] as output path."
    a = types.SimpleNamespace(hc_contract={"files": []}, hc_snapshot=None,
                              session=types.SimpleNamespace(instruction=inst))
    cfg = serve.Agent._hc_ifc_run_cfg(a)
    assert cfg and cfg["script"] == "output/solution.py" and cfg.get("expect_ifc") is False, cfg
    b = types.SimpleNamespace(hc_contract={"files": []}, hc_snapshot=None,
                              session=types.SimpleNamespace(instruction="Deliver output/solution.py for grading."))
    assert serve.Agent._hc_ifc_run_cfg(b) is None
    c = types.SimpleNamespace(hc_contract={"files": []}, hc_snapshot=None,
                              session=types.SimpleNamespace(instruction="just a csv"))
    assert serve.Agent._hc_ifc_run_cfg(c) is None
    print("ok")


if __name__ == "__main__":
    main()
