"""P1-1 tests: workbook T_NONFINITE / T_RANGE pre-checks and R_PRECISION wording."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import serve  # noqa: E402

_NS = {}
exec(serve._HC_PRELUDE, _NS)
analyze_sheet = _NS["analyze_sheet"]


def test_nonfinite_and_error_cells():
    rows = [["item", "quantity", "cost_usd"],
            ["deck", 100, float("inf")],
            ["chord", 20, "#NUM!"],
            ["embed", 5, 12.5]]
    sh = analyze_sheet("Cost", rows)
    assert sh["nonfinite"], sh
    joined = " ".join(sh["nonfinite"])
    assert "cost_usd=inf" in joined and "#NUM!" in joined, sh["nonfinite"]
    rec = {"size": 5000, "sheets": [sh], "nonfinite": sh["nonfinite"], "range_hits": sh["range_hits"]}
    snap = {"files": {"submission.zip": {"size": 4000, "zip_ok": True}, "cost.xlsx": rec}}
    spec = {"archive": "submission.zip", "files": [{"name": "cost.xlsx", "role": "workbook", "sheets": []}]}
    d = serve.validate_contract(spec, snap)
    assert any(x.startswith("T_NONFINITE: `cost.xlsx`") for x in d), d


def test_range_outliers():
    rows = [["zone_id", "area_sf", "cost_usd"],
            ["Z01", 9600, 10335319.15],
            ["Z02", 5600, 6028936.17]]
    sh = analyze_sheet("DeckZones", rows)
    assert any("cost_usd" in h for h in sh["range_hits"]), sh["range_hits"]
    rows2 = [["scenario", "deflection_in"], ["W01", 0.45], ["W02", 146038.1]]
    sh2 = analyze_sheet("Drift", rows2)
    assert any("deflection_in" in h for h in sh2["range_hits"]), sh2["range_hits"]
    snap = {"files": {"submission.zip": {"size": 4000, "zip_ok": True},
                      "lateral_schedule.xlsx": {"size": 5000, "sheets": [sh, sh2],
                                                "range_hits": sh["range_hits"] + sh2["range_hits"]}}}
    spec = {"archive": "submission.zip", "files": [{"name": "lateral_schedule.xlsx", "role": "workbook", "sheets": []}]}
    d = serve.validate_contract(spec, snap)
    assert sum(x.startswith("T_RANGE:") for x in d) == 2, d


def test_normal_values_clean():
    rows = [["item", "quantity", "unit_cost_usd", "total_usd"],
            ["Roof deck", 43200, 3.48, 150336],
            ["TOTAL", None, None, 252819.6]]
    sh = analyze_sheet("Cost", rows)
    assert sh["nonfinite"] == [] and sh["range_hits"] == [], sh


def test_register_precision_wording():
    out = {"rows": 20, "verified": 8, "wrong": 10, "precision_est": 0.47,
           "floor": 0.6, "by_reason": {"num_not_in_doc": 10}, "suspects": []}
    d = serve._hc_register_defects(out)
    assert any(x.startswith("R_PRECISION") and "全部 family 不计分" in x for x in d), d


def test_wind_fixture_replay_when_available():
    zp = ("/home/user/Doubao/chats/38461066147510018/runs/sweep_logs/x/17251431662/ple/runs/"
          "lex-ple-harness-20261218-162012/attempt1/jobs/dev/wind-diaphragm-shear__bdgnJeQ/"
          "deliverables/files/filesystem/final_batch4__structural_task5_wind_diaphragm_shear__blind/"
          "output/submission.zip")
    if not os.path.exists(zp):
        return
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "output"))
        os.makedirs(os.path.join(d, "state"))
        shutil.copy(zp, os.path.join(d, "output", "submission.zip"))
        out = os.path.join(d, "state", "snap.json")
        env = dict(os.environ, PLE_HC_IN=json.dumps({"out": out, "deliverables": ["submission.zip"]}))
        r = subprocess.run([sys.executable, "-c", serve.HC_PROBE_PY], cwd=d, env=env,
                           capture_output=True, text=True, timeout=180)
        assert r.returncode == 0, r.stderr[-300:]
        snap = json.load(open(out))
        rec = snap["files"]["lateral_schedule.xlsx"]
        hits = [h for sh in rec.get("sheets") or [] for h in (sh.get("range_hits") or [])]
        assert any("cost_usd" in h for h in hits), hits
        spec = {"archive": "submission.zip", "files": [
            {"name": "lateral_schedule.xlsx", "role": "workbook", "sheets": []}]}
        d2 = serve.validate_contract(spec, snap)
        assert any(x.startswith("T_RANGE: `lateral_schedule.xlsx` cost_usd") for x in d2), d2


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for fn in fns:
        fn()
        print("PASS", fn.__name__)
    print("%d passed" % len(fns))
