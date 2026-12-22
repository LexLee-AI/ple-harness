import os, sys, types
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import serve


def _agent(instruction, contract):
    a = serve.Agent.__new__(serve.Agent)
    a.session = types.SimpleNamespace(instruction=instruction)
    a.hc_contract = contract
    a.hc_snapshot = {"files": {}}
    return a


def test_ifc_timeout_clamped_below_outer_cap():
    old = serve.HC_IFC_RUN_TIMEOUT
    serve.HC_IFC_RUN_TIMEOUT = 540
    try:
        a = _agent("write script, run it to produce model.ifc", {"files": [
            {"name": "output/build_model.py", "role": "script", "runtime_sec": 600}]})
        cfg = a._hc_ifc_run_cfg()
        assert cfg["script"] == "output/build_model.py" and cfg["timeout"] == 510, cfg
        a.hc_contract = {"files": [{"name": "output/build_model.py", "role": "script", "runtime_sec": 300}]}
        assert a._hc_ifc_run_cfg()["timeout"] == 300
        # fallback branch (no parsed contract): solution.py in instruction
        a2 = _agent("run solution.py to emit model.ifc", {"files": []})
        cfg2 = a2._hc_ifc_run_cfg()
        assert cfg2["script"] == "output/solution.py" and cfg2["timeout"] <= 510, cfg2
        a3 = _agent("emit model.ifc", {"files": [{"name": "s.py", "role": "script", "runtime_sec": 900}]})
        assert a3._hc_ifc_run_cfg()["timeout"] == 510
    finally:
        serve.HC_IFC_RUN_TIMEOUT = old
    # tiny outer cap never drops below the 30s floor
    serve.HC_IFC_RUN_TIMEOUT = 40
    try:
        assert serve.Agent._hc_ifc_timeout(600) == 30
    finally:
        serve.HC_IFC_RUN_TIMEOUT = old


if __name__ == "__main__":
    test_ifc_timeout_clamped_below_outer_cap(); print("ok")
