import json, os, subprocess, sys, tempfile, zipfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import serve


def test_register_defects_r_recall_soft_hint():
    out = {"rows": 24, "verified": 24, "wrong": 0, "precision_est": 1.0, "floor": 0.6,
           "by_reason": {}, "suspects": [],
           "grader_recall": {"ids": ["R03", "R16", "R21"], "families": ["H02_flow_regime"],
                             "sources": ["evaluation_details.json"]}}
    d = serve._hc_register_defects(out)
    r = [x for x in d if x.startswith("R_RECALL:")]
    assert len(r) == 1 and "R03" in r[0] and "H02_flow_regime" in r[0], d
    out.pop("grader_recall")
    assert not any(x.startswith("R_RECALL:") for x in serve._hc_register_defects(out))


def test_register_py_passes_through_grader_missing_hard_ids():
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "output"))
        with zipfile.ZipFile(os.path.join(d, "output", "submission.zip"), "w") as z:
            z.writestr("constraint_register.csv",
                       "id,document,clause,requirement,value,items_bound\n"
                       "R1,DC-02,5.2,Design wet bulb,78 F,plant\n")
        out = os.path.join(d, "reg.json")
        cfg = {"out": out, "archive": "submission.zip",
               "deliverables": [os.path.join(d, "output", "submission.zip")],
               "roots": [d],
               "register": {"file": "constraint_register.csv", "sheet": "Register",
                            "columns": ["id", "document", "clause", "requirement", "value", "items_bound"]},
               "floor": 0.6, "max_files": 4, "max_bytes": 200000}
        env = dict(os.environ, PLE_HC_IN=json.dumps(cfg))
        # without grader artifact: no grader_recall / R_RECALL
        r = subprocess.run([sys.executable, "-c", serve.HC_REGISTER_PY], cwd=d, env=env,
                           capture_output=True, text=True, timeout=120)
        assert r.returncode == 0, r.stderr[-300:]
        res = json.load(open(out))
        assert res.get("error") == "" and "grader_recall" not in res, res
        assert not any(x.startswith("R_RECALL") for x in serve._hc_register_defects(res))
        # grader artifact present -> ids/families passed through and surfaced as R_RECALL
        with open(os.path.join(d, "evaluation_details.json"), "w") as f:
            json.dump({"details": {"items": [{"missing_hard": ["R03", "R16"]}],
                                   "unregistered_families": {"G3_SFRS_PERMITTED": ["R01", "R07"]}}}, f)
        r = subprocess.run([sys.executable, "-c", serve.HC_REGISTER_PY], cwd=d, env=env,
                           capture_output=True, text=True, timeout=120)
        assert r.returncode == 0, r.stderr[-300:]
        res = json.load(open(out))
        gr = res.get("grader_recall") or {}
        assert set(gr.get("ids") or []) >= {"R03", "R16", "R01", "R07"}, gr
        assert "G3_SFRS_PERMITTED" in (gr.get("families") or []), gr
        d2 = serve._hc_register_defects(res)
        rr = [x for x in d2 if x.startswith("R_RECALL:")]
        assert rr and "R03" in rr[0] and "evaluation_details.json" in rr[0], d2


if __name__ == "__main__":
    for k, v in list(globals().items()):
        if k.startswith("test_"):
            v(); print("ok", k)
