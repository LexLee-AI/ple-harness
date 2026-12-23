"""P1-13: clause abbreviations like "cl.3.3" normalize to the bare clause."""
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import serve  # noqa: E402


def test_cl_abbrev_verifies_against_document_clause():
    with tempfile.TemporaryDirectory() as d:
        with open(os.path.join(d, "Spec 23 25 16.txt"), "w") as f:
            f.write("3.3 Flushing velocity minimum 4.0 ft/s\n3.4 Chemical cleaning 1.5 gal\n")
        with open(os.path.join(d, "constraint_register.csv"), "w") as f:
            f.write("id,document,clause,requirement,value,items_bound\n")
            f.write("CR-01,Spec 23 25 16,cl.3.3,Flushing velocity minimum,4.0 ft/s,flow\n")
            f.write("CR-02,Spec 23 25 16,cl. 3.4,Chemical cleaning,1.5 gal,dose\n")
        out = os.path.join(d, "m4.json")
        cfg = {"out": out, "roots": [d], "state_dir": "", "deliverables": ["constraint_register.csv"],
               "register": {"file": "constraint_register.csv", "sheet": "Register",
                            "columns": ["document", "clause", "requirement", "value", "units", "items"]},
               "floor": 0.6, "max_clauses": 3, "max_numbers": 8, "max_prose": 300,
               "row_cap": 150, "max_files": 50, "max_bytes": 1024 * 1024}
        env = dict(os.environ, PLE_HC_IN=json.dumps(cfg))
        r = subprocess.run([sys.executable, "-c", serve.HC_REGISTER_PY], cwd=d, env=env,
                           capture_output=True, text=True, timeout=120)
        assert r.returncode == 0, r.stderr[-400:]
        res = json.load(open(out))
        assert res["rows"] == 2, res
        assert res["verified"] == 2 and res["wrong"] == 0, res
        assert res["precision_gate"] == 1.0, res
        assert not serve._hc_register_defects(res), serve._hc_register_defects(res)


if __name__ == "__main__":
    test_cl_abbrev_verifies_against_document_clause(); print("ok")
