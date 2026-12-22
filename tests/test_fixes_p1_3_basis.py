import json, os, subprocess, sys, tempfile, zipfile
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import openpyxl
import serve


def test_basis_pg_vs_calcsummary_gravity_capacity():
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "output"))
        wb = openpyxl.Workbook()
        ws = wb.active; ws.title = "DesignBasis"
        for k, v in [("PG_PSF", "43.66 psf"), ("PF_PSF", "20 psf"), ("A_ZONE_FT", "43200 sf")]:
            ws.append([k, v])
        cs = wb.create_sheet("CalcSummary")
        cs.append(["zone_id", "gravity_capacity_psf"])
        cs.append(["Z-1", 43.66]); cs.append(["Z-2", 43.66])
        wb.save(os.path.join(d, "deck_design.xlsx"))
        with zipfile.ZipFile(os.path.join(d, "output", "submission.zip"), "w") as z:
            z.write(os.path.join(d, "deck_design.xlsx"), "deck_design.xlsx")
        out = os.path.join(d, "snap.json")
        env = dict(os.environ, PLE_HC_IN=json.dumps({"out": out, "deliverables": ["submission.zip"]}))
        r = subprocess.run([sys.executable, "-c", serve.HC_PROBE_PY], cwd=d, env=env,
                           capture_output=True, text=True, timeout=180)
        assert r.returncode == 0, r.stderr[-300:]
        snap = json.load(open(out))
        key = [k for k in snap["files"] if k.endswith("deck_design.xlsx")][0]
        e = snap["files"][key]
        db = [s for s in e["sheets"] if s["name"] == "DesignBasis"][0]
        assert db["kv_vals"].get("pg_psf") == "43.66 psf", db.get("kv_vals")
        spec = {"files": [{"name": "deck_design.xlsx", "role": "workbook", "sheets": []}]}
        d1 = serve.validate_contract(spec, snap)
        assert not any("PG_PSF" in x and x.startswith("T_REF") for x in d1), d1
        # mismatched gravity_capacity -> T_REF
        csrow = [s for s in e["sheets"] if s["name"] == "CalcSummary"][0]
        csrow["cols"]["gravity_capacity_psf"]["distinct"] = ["43.66", "52.0"]
        d2 = serve.validate_contract(spec, snap)
        assert any(x.startswith("T_REF:") and "PG_PSF=43.66" in x and "52.0" in x for x in d2), d2


if __name__ == "__main__":
    test_basis_pg_vs_calcsummary_gravity_capacity(); print("ok")
