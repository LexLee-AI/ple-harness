"""P1-14: document label resolution for numeric section files and superseded siblings."""
import json
import os
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import serve  # noqa: E402


def _run(d, register, docs):
    for name, text in docs.items():
        with open(os.path.join(d, name), "w") as f:
            f.write(text)
    with open(os.path.join(d, "constraint_register.csv"), "w") as f:
        f.write("id,document,clause,requirement,value,items_bound\n")
        for r in register:
            f.write(",".join(r) + "\n")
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
    return json.load(open(out))


def test_numeric_section_label_resolves():
    # batch C cooling: register cites "Spec 23 25 16"; real file is
    # "23_25_16_PCW_Cleaning_Flushing_and_Passivation_Rev3.docx".
    with tempfile.TemporaryDirectory() as d:
        res = _run(d, [("CR-01", "Spec 23 25 16", "cl.3.3", "Flushing velocity minimum", "4.0 ft/s", "flow")],
                   {"23_25_16_PCW_Cleaning_Flushing_and_Passivation_Rev3.txt":
                    "3.3 Flushing velocity minimum 4.0 ft/s\n"})
        assert res["rows"] == 1 and res["verified"] == 1 and res["wrong"] == 0, res
        assert res["precision_gate"] == 1.0, res


def test_live_revision_beats_superseded_sibling_without_rev_citation():
    # batch D wind: citation has no rev; longer Rev0_SUPERSEDED filename used to
    # outrank the live Rev2 file and charge 6 good rows as superseded.
    with tempfile.TemporaryDirectory() as d:
        body = "3.3 All quantities reported are ASD 0.6W\n"
        res = _run(d, [("W-01", "EOR-NDDC-A2-S01", "3.3", "All quantities reported are ASD", "ASD", "all")],
                   {"EOR-NDDC-A2-S01_Structural_Design_Criteria_Rev0_SUPERSEDED.txt": body,
                    "EOR-NDDC-A2-S01_Structural_Design_Criteria_Rev2.txt": body})
        assert res["rows"] == 1 and res["verified"] == 1 and res["wrong"] == 0, res
        assert not res.get("by_reason"), res


if __name__ == "__main__":
    test_numeric_section_label_resolves()
    test_live_revision_beats_superseded_sibling_without_rev_citation()
    print("ok")
