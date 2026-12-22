"""P0-4 tests: heat schedule DXF parse + T_REF, _P plant placeholders,
constraint_register.csv role (M4), key/value workbook sheets."""
import json
import os
import subprocess
import sys
import tempfile
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import serve  # noqa: E402

DXF_HEAD = "999\n" + "P" * 180 + "\n0\nSECTION\n2\nENTITIES\n"


def _dxf(rows):
    out = [DXF_HEAD]
    for tag, key, val in rows:
        out.append("0\nTEXT\n8\nM-CTWR-SCHD\n1\n%s %s %s\n" % (tag, key, val))
    out.append("0\nENDSEC\n0\nEOF\n")
    return "".join(out).encode()


def _probe(cwd, out):
    env = dict(os.environ)
    env["PLE_HC_IN"] = json.dumps({"out": out, "deliverables": ["submission.zip"]})
    r = subprocess.run([sys.executable, "-c", serve.HC_PROBE_PY], cwd=cwd, env=env,
                       capture_output=True, text=True, timeout=180)
    assert r.returncode == 0, r.stderr[-400:]
    with open(out) as f:
        return json.load(f)


def test_parse_dxf_schedule_rows():
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "output"))
        os.makedirs(os.path.join(d, "state"))
        with zipfile.ZipFile(os.path.join(d, "output", "submission.zip"), "w") as z:
            z.writestr("CT_SCHEDULE_CUP.dxf", _dxf([
                ("CT-1", "MODEL", "CTX-250"), ("CT-1", "GPM", "1500"),
                ("CT-2", "MODEL", "CTX-250"), ("PLANT", "CELLS", "2")]))
        snap = _probe(d, os.path.join(d, "state", "snap.json"))
        sched = snap["files"]["ct_schedule_cup.dxf"]["schedule"]
        assert sched["cells"]["CT-1"]["MODEL"] == "CTX-250"
        assert sched["cells"]["CT-1"]["GPM"] == "1500"
        assert sched["cells"]["CT-2"]["MODEL"] == "CTX-250"
        assert sched["plant"]["CELLS"] == "2"


def test_t_ref_missing_model_not_in_workspace_catalogue():
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "output"))
        os.makedirs(os.path.join(d, "state"))
        os.makedirs(os.path.join(d, "vendor_data"))
        with open(os.path.join(d, "vendor_data", "tower_submittal.txt"), "w") as f:
            f.write("Reviewed cooling tower submittal: model CTX-400 only.\n")
        with zipfile.ZipFile(os.path.join(d, "output", "submission.zip"), "w") as z:
            z.writestr("CT_SCHEDULE_CUP.dxf", _dxf([
                ("CT-1", "MODEL", "CTX-250"), ("PLANT", "CELLS", "1")]))
        snap = _probe(d, os.path.join(d, "state", "snap.json"))
        miss = snap["files"]["ct_schedule_cup.dxf"].get("schedule_missing") or []
        assert any("CT-1 MODEL 'CTX-250' not in catalogue" in m for m in miss), miss
        spec = {"files": [{"name": "CT_SCHEDULE_CUP.dxf", "role": "drawing"}], "archive": "submission.zip"}
        defects = serve.validate_contract(spec, snap)
        assert any(x.startswith("T_REF: CT_SCHEDULE_CUP.dxf: CT-1 MODEL 'CTX-250'") for x in defects), defects


def test_t_ref_clean_when_model_in_catalogue():
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "output"))
        os.makedirs(os.path.join(d, "state"))
        os.makedirs(os.path.join(d, "vendor_data"))
        with open(os.path.join(d, "vendor_data", "tower_submittal.txt"), "w") as f:
            f.write("Reviewed cooling tower submittal: model CTX-250.\n")
        with zipfile.ZipFile(os.path.join(d, "output", "submission.zip"), "w") as z:
            z.writestr("CT_SCHEDULE_CUP.dxf", _dxf([("CT-1", "MODEL", "CTX-250")]))
        snap = _probe(d, os.path.join(d, "state", "snap.json"))
        assert not (snap["files"]["ct_schedule_cup.dxf"].get("schedule_missing") or [])
        spec = {"files": [{"name": "CT_SCHEDULE_CUP.dxf", "role": "drawing"}], "archive": "submission.zip"}
        assert serve.validate_contract(spec, snap) == []


def test_snapshot_does_not_pollute_catalogue():
    """A previous snapshot sitting next to the temp workspace must not count as input."""
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "output"))
        os.makedirs(os.path.join(d, "vendor_data"))
        with open(os.path.join(d, "vendor_data", "submittal.txt"), "w") as f:
            f.write("Cooling tower submittal: model CTX-400.\n")
        with zipfile.ZipFile(os.path.join(d, "output", "submission.zip"), "w") as z:
            z.writestr("CT_SCHEDULE_CUP.dxf", _dxf([("CT-1", "MODEL", "CTX-777")]))
        out = os.path.join(d, "snap.json")  # out lives in cwd root on purpose
        snap = _probe(d, out)
        assert snap["files"]["ct_schedule_cup.dxf"].get("schedule_missing")
        snap2 = _probe(d, os.path.join(d, "snap2.json"))
        assert snap2["files"]["ct_schedule_cup.dxf"].get("schedule_missing")


def test_empty_corpus_skips_t_ref_fail_open():
    """QA R104: no readable task-input text -> fail-open (no T_REF false positives)."""
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "output"))
        os.makedirs(os.path.join(d, "state"))
        with zipfile.ZipFile(os.path.join(d, "output", "submission.zip"), "w") as z:
            z.writestr("CT_SCHEDULE_CUP.dxf", _dxf([("CT-1", "MODEL", "CTX-250")]))
        snap = _probe(d, os.path.join(d, "state", "snap.json"))
        assert not (snap["files"]["ct_schedule_cup.dxf"].get("schedule_missing") or [])


def test_plant_placeholder_variants():
    assert serve._hc_plant_variants("CT_SCHEDULE_P.dxf") == [
        "CT_SCHEDULE_CUP.dxf", "CT_SCHEDULE_ANNEX.dxf", "CT_SCHEDULE_LAB.dxf"]
    assert serve._hc_plant_variants("CT_SCHEDULE_P.dxf".replace("SCHEDULE", "CALC").replace("dxf", "xlsx")) == [
        "CT_CALC_CUP.xlsx", "CT_CALC_ANNEX.xlsx", "CT_CALC_LAB.xlsx"]
    assert serve._hc_plant_variants("design_basis.md") == ["design_basis.md"]
    snap = {"files": {
        "submission.zip": {"base": "submission.zip", "zip_ok": True, "size": 4000},
        "ct_schedule_cup.dxf": {"base": "ct_schedule_cup.dxf", "size": 900, "dxf_ok": True},
        "ct_schedule_annex.dxf": {"base": "ct_schedule_annex.dxf", "size": 900, "dxf_ok": True},
    }}
    spec = {"files": [{"name": "CT_SCHEDULE_P.dxf", "role": "drawing"}], "archive": "submission.zip"}
    d = serve.validate_contract(spec, snap)
    assert d == ["C_MISSING_FILE: `submission.zip` 中缺 `CT_SCHEDULE_LAB.dxf`"], d


def test_csv_register_role_and_probe_sheets():
    assert serve._hc_role("constraint_register.csv", ".csv", "") == "register"
    assert serve._hc_role("takeoff.csv", ".csv", "") == "file"
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "output"))
        os.makedirs(os.path.join(d, "state"))
        csv_body = ("id,document,clause,requirement,value,items_bound\n"
                    "R1,DC-02,5.2,Design wet bulb,78 F,plant\n"
                    "R2,DC-02,6.2,Cycles of concentration,5,plant\n")
        with zipfile.ZipFile(os.path.join(d, "output", "submission.zip"), "w") as z:
            z.writestr("constraint_register.csv", csv_body)
        snap = _probe(d, os.path.join(d, "state", "snap.json"))
        rec = snap["files"]["constraint_register.csv"]
        sh = rec["sheets"][0]
        assert sh["headers"] == ["id", "document", "clause", "requirement", "value", "items_bound"]
        assert sh["n_rows"] == 2


def test_kv_sheet_accepts_key_value_layout():
    """DesignPoint-style two-column key/value sheet must not be flagged as missing columns."""
    with tempfile.TemporaryDirectory() as d:
        from openpyxl import Workbook
        wb = Workbook()
        ws = wb.active
        ws.title = "DesignPoint"
        for k, v in [("DesignWetBulb_F", 78), ("DesignLoad_tons", 1000), ("CWFlow_gpm", 3000)]:
            ws.append([k, v])
        xp = os.path.join(d, "CT_CALC_CUP.xlsx")
        wb.save(xp)
        os.makedirs(os.path.join(d, "output"))
        os.makedirs(os.path.join(d, "state"))
        with zipfile.ZipFile(os.path.join(d, "output", "submission.zip"), "w") as z:
            z.write(xp, "CT_CALC_CUP.xlsx")
        snap = _probe(d, os.path.join(d, "state", "snap.json"))
        spec = {"archive": "submission.zip", "files": [
            {"name": "CT_CALC_CUP.xlsx", "role": "workbook", "sheets": [
                {"name": "DesignPoint", "key": "designpoint",
                 "columns": ["DesignWetBulb_F", "DesignLoad_tons", "CWFlow_gpm"]}]}]}
        assert serve.validate_contract(spec, snap) == []
        spec["files"][0]["sheets"][0]["columns"].append("Range_F")
        d2 = serve.validate_contract(spec, snap)
        assert any("C_MISSING_COLUMN" in x and "Range_F" in x for x in d2), d2


def test_register_py_reads_csv():
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "output"))
        with zipfile.ZipFile(os.path.join(d, "output", "submission.zip"), "w") as z:
            z.writestr("constraint_register.csv",
                       "id,document,clause,requirement,value,items_bound\n"
                       "R1,DC-02,5.2,Design wet bulb,78 F,plant\n")
        out = os.path.join(d, "reg.json")
        cfg = {"out": out, "archive": "submission.zip", "deliverables": [os.path.join(d, "output", "submission.zip")],
               "register": {"file": "constraint_register.csv", "sheet": "Register",
                            "columns": ["id", "document", "clause", "requirement", "value", "items_bound"]},
               "floor": 0.6, "max_files": 4, "max_bytes": 200000}
        env = dict(os.environ, PLE_HC_IN=json.dumps(cfg))
        r = subprocess.run([sys.executable, "-c", serve.HC_REGISTER_PY], cwd=d, env=env,
                           capture_output=True, text=True, timeout=120)
        assert r.returncode == 0, r.stderr[-300:]
        res = json.load(open(out))
        assert res.get("error") == "", res
        assert res["rows"] >= 1, res


def test_heat_fixture_replay_when_available():
    """Optional replay of the real heat fixture (skipped when the sweep log is absent)."""
    base = ("/home/user/Doubao/chats/38461066147510018/runs/sweep_logs/x/17278981950/ple/runs/"
            "lex-ple-harness-20261218-215811/attempt1/jobs/dev/heat-rejection-life-cycle-cost__mUd4Jjr")
    zp = os.path.join(base, "deliverables/files/filesystem/final_batch4__mechanical_task3_ct_heat_lcc__blind/output/submission.zip")
    if not os.path.exists(zp):
        return
    msg = json.load(open(os.path.join(base, "agent/trajectory.json")))["steps"][0]["message"]
    spec = serve.parse_contract_spec(msg)
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "output"))
        os.makedirs(os.path.join(d, "state"))
        os.makedirs(os.path.join(d, "vendor_data"))
        with open(os.path.join(d, "vendor_data", "tower_submittal.txt"), "w") as f:
            f.write("Reviewed cooling tower cell submittals (catalogue excerpt: CTX-400).\n")
        import shutil
        shutil.copy(zp, os.path.join(d, "output", "submission.zip"))
        snap = _probe(d, os.path.join(d, "state", "snap.json"))
        defects = serve.validate_contract(spec, snap)
        assert any("T_REF: CT_SCHEDULE_CUP.dxf: CT-1 MODEL 'CTX-250'" in x for x in defects), defects
        assert not any("C_MISSING_FILE" in x for x in defects), defects
        assert not any("C_MISSING_COLUMN" in x for x in defects), defects
        assert not any("C_BAD_DXF" in x for x in defects), defects


def test_pseudo_dxf_flagged_bad_dxf():
    """Batch A s0 (XdsES9Y): pseudo-DXF text with SECTION/ENTITIES words but no DXF structure."""
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "output"))
        os.makedirs(os.path.join(d, "state"))
        pseudo = ("COOLING TOWER SCHEDULE\n" + "SECTION ENTITIES LAYER M-CTWR-SCHD\n" * 12).encode()
        with zipfile.ZipFile(os.path.join(d, "output", "submission.zip"), "w") as z:
            z.writestr("CT_SCHEDULE_CUP.dxf", pseudo)
        snap = _probe(d, os.path.join(d, "state", "snap.json"))
        rec = snap["files"]["ct_schedule_cup.dxf"]
        assert rec["dxf_ok"] is False and rec.get("dxf_err"), rec
        spec = {"files": [{"name": "CT_SCHEDULE_CUP.dxf", "role": "drawing"}], "archive": "submission.zip"}
        defects = serve.validate_contract(spec, snap)
        assert any(x.startswith("C_BAD_DXF: `CT_SCHEDULE_CUP.dxf`") for x in defects), defects


def test_schedule_layer_without_rows():
    """A structurally valid DXF with the schedule layer but no TEXT rows → T_REF."""
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "output"))
        os.makedirs(os.path.join(d, "state"))
        os.makedirs(os.path.join(d, "vendor_data"))
        with open(os.path.join(d, "vendor_data", "submittal.txt"), "w") as f:
            f.write("Cooling tower submittal model CTX-250.\n")
        dxf = ("999\n" + "P" * 180 + "\n0\nSECTION\n2\nENTITIES\n"
               "0\nLINE\n8\nM-CTWR-SCHD\n10\n0\n20\n0\n0\nENDSEC\n0\nEOF\n").encode()
        with zipfile.ZipFile(os.path.join(d, "output", "submission.zip"), "w") as z:
            z.writestr("CT_SCHEDULE_CUP.dxf", dxf)
        snap = _probe(d, os.path.join(d, "state", "snap.json"))
        rec = snap["files"]["ct_schedule_cup.dxf"]
        assert rec["dxf_ok"] is True and rec.get("schedule_layer") is True, rec
        spec = {"files": [{"name": "CT_SCHEDULE_CUP.dxf", "role": "drawing"}], "archive": "submission.zip"}
        defects = serve.validate_contract(spec, snap)
        assert any("M-CTWR-SCHD" in x and x.startswith("T_REF:") for x in defects), defects


def test_bom_prefixed_dxf_still_valid():
    """UTF-8 BOM (latin1 \xef\xbb\xbf) before the first group code must not break dxf_structure."""
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "output"))
        os.makedirs(os.path.join(d, "state"))
        os.makedirs(os.path.join(d, "vendor_data"))
        with open(os.path.join(d, "vendor_data", "submittal.txt"), "w") as f:
            f.write("Cooling tower submittal model CTX-250.\n")
        body = "999\n" + "P" * 180 + "\n" + "\n".join(
            ["0", "SECTION", "2", "ENTITIES",
             "0", "TEXT", "8", "M-CTWR-SCHD", "1", "CT-1 MODEL CTX-250",
             "0", "ENDSEC", "0", "EOF"]) + "\n"
        with zipfile.ZipFile(os.path.join(d, "output", "submission.zip"), "w") as z:
            z.writestr("CT_SCHEDULE_CUP.dxf", b"\xef\xbb\xbf" + body.encode())
        snap = _probe(d, os.path.join(d, "state", "snap.json"))
        rec = snap["files"]["ct_schedule_cup.dxf"]
        assert rec["dxf_ok"] is True, rec
        assert rec["schedule"]["cells"]["CT-1"]["MODEL"] == "CTX-250", rec.get("schedule")


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for fn in fns:
        fn()
        print("PASS", fn.__name__)
    print("%d passed" % len(fns))