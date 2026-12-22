import json, os, subprocess, sys, tempfile, zipfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import serve

BAD = "0\nSECTION\n2\nENTITIES\n0\nLWPOLYLINE\nBuilding B - Continental Divide Data Center\n0\nENDSEC\n0\nEOF\n"


def test_bad_dxf_caught_even_without_drawing_role():
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "output"))
        with zipfile.ZipFile(os.path.join(d, "output", "submission.zip"), "w") as z:
            z.writestr("diaphragm_plan.dxf", BAD)
            z.writestr("design_record.json", "{}")
        out = os.path.join(d, "snap.json")
        env = dict(os.environ, PLE_HC_IN=json.dumps({"out": out, "deliverables": ["submission.zip"]}))
        r = subprocess.run([sys.executable, "-c", serve.HC_PROBE_PY], cwd=d, env=env,
                           capture_output=True, text=True, timeout=180)
        assert r.returncode == 0, r.stderr[-300:]
        snap = json.load(open(out))
        dxf = [v for k, v in snap["files"].items() if k.endswith("diaphragm_plan.dxf")][0]
        assert dxf.get("dxf_ok") is False, dxf
        spec = {"archive": "submission.zip", "files": [
            {"name": "design_record.json", "role": "json", "sheets": []}]}
        dd = serve.validate_contract(spec, snap)
        assert any(x.startswith("C_BAD_DXF:") and "diaphragm_plan.dxf" in x for x in dd), dd
        # role=drawing already reports it: no duplicate
        spec2 = {"archive": "submission.zip", "files": [
            {"name": "diaphragm_plan.dxf", "role": "drawing", "sheets": []}]}
        d2 = serve.validate_contract(spec2, snap)
        assert len([x for x in d2 if x.startswith("C_BAD_DXF:") and "diaphragm_plan.dxf" in x]) == 1, d2


if __name__ == "__main__":
    test_bad_dxf_caught_even_without_drawing_role(); print("ok")
