"""P1-2 tests: roof Zones combination consistency + support_pattern format/catalogue."""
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

HDR = ["zone_id", "x0_ft", "y0_ft", "x1_ft", "y1_ft", "gage", "support_pattern",
       "sidelap_type", "sidelap_per_span"]
ROWS = [
    HDR,
    ["Z-1", 0, 0, 60, 60, "22", "36/7", "SCREW-10", 3],
    ["Z-1", 60, 0, 120, 60, "22", "36/7", "SCREW-10", 3],
    ["Z-2", 120, 0, 180, 60, "20", "36/8", "SCREW-10", 2],
    ["Z-3", 180, 0, 240, 60, "22", "36x8", "SCREW-10", 3],
]


GOOD_ROWS = ROWS[:4]  # no malformed pattern


def _wb_zip(path, rows=GOOD_ROWS, sheet="Zones"):
    from openpyxl import Workbook
    wb = Workbook()
    ws = wb.active
    ws.title = sheet
    for r in rows:
        ws.append(r)
    os.makedirs(os.path.join(path, "output"), exist_ok=True)
    os.makedirs(os.path.join(path, "state"), exist_ok=True)
    xp = os.path.join(path, "deck_design.xlsx")
    wb.save(xp)
    with zipfile.ZipFile(os.path.join(path, "output", "submission.zip"), "w") as z:
        z.write(xp, "deck_design.xlsx")


def _probe(cwd, out):
    env = dict(os.environ, PLE_HC_IN=json.dumps({"out": out, "deliverables": ["submission.zip"]}))
    r = subprocess.run([sys.executable, "-c", serve.HC_PROBE_PY], cwd=cwd, env=env,
                       capture_output=True, text=True, timeout=180)
    assert r.returncode == 0, r.stderr[-400:]
    return json.load(open(out))


SPEC = {"archive": "submission.zip", "files": [
    {"name": "deck_design.xlsx", "role": "workbook", "sheets": [
        {"name": "Zones", "key": "zones", "columns": []}]}]}


def test_zone_conflict_and_bad_pattern_format():
    rows = [HDR,
            ["Z-1", 0, 0, 60, 60, "22", "36/7", "SCREW-10", 3],
            ["Z-1", 60, 0, 120, 60, "22", "36/8", "SCREW-10", 3],   # conflict
            ["Z-2", 120, 0, 180, 60, "20", "36x8", "SCREW-10", 2],   # bad format
            ["Z-3", 180, 0, 240, 60, "22", "36/40", "SCREW-10", 2]]  # n out of range
    sh = analyze_sheet("Zones", rows)
    assert sh["zone_conflicts"] == ["Z-1"], sh["zone_conflicts"]
    assert "36x8" in sh["pattern_bad"] and "36/40" in sh["pattern_bad"], sh["pattern_bad"]
    snap = {"files": {"submission.zip": {"size": 4000, "zip_ok": True}, "deck_design.xlsx": {"size": 5000, "sheets": [sh]}}}
    d = serve.validate_contract(SPEC, snap)
    assert any("zone `Z-1`" in x and x.startswith("T_REF:") for x in d), d
    assert any("support pattern '36x8' not in 36/n format" in x for x in d), d


def test_pattern_not_in_catalogue():
    with tempfile.TemporaryDirectory() as d:
        _wb_zip(d)
        os.makedirs(os.path.join(d, "vendor_data"))
        open(os.path.join(d, "vendor_data", "deck_catalogue.txt"), "w").write(
            "Approved deck catalogue combinations: 22 gage / 36/7; 20 gage / 36/9.\n")
        snap = _probe(d, os.path.join(d, "state", "snap.json"))
        d2 = serve.validate_contract(SPEC, snap)
        assert any("support pattern '36/8' not in catalogue" in x for x in d2), d2
        assert not any("'36/7' not in catalogue" in x for x in d2), d2


def test_pattern_in_catalogue_clean_and_empty_fail_open():
    with tempfile.TemporaryDirectory() as d:
        _wb_zip(d)
        os.makedirs(os.path.join(d, "vendor_data"))
        open(os.path.join(d, "vendor_data", "deck_catalogue.txt"), "w").write(
            "Catalogue: 36/7, 36/8, 36/9.\n")
        snap = _probe(d, os.path.join(d, "state", "snap.json"))
        assert serve.validate_contract(SPEC, snap) == [], serve.validate_contract(SPEC, snap)
    with tempfile.TemporaryDirectory() as d:
        _wb_zip(d)
        snap = _probe(d, os.path.join(d, "state", "snap.json"))
        d3 = serve.validate_contract(SPEC, snap)
        assert not any("not in catalogue" in x for x in d3), d3  # fail-open with no inputs


def test_roof_fixture_replay_when_available():
    zp = ("/home/user/Doubao/chats/38461066147510018/runs/sweep_logs/x/17265213400/ple/runs/"
          "lex-ple-harness-20261218-193529/attempt1/jobs/dev/roof-deck-design__siyW9yK/"
          "deliverables/files/filesystem/final_batch4__structural_task7_roof_deck_design__blind/"
          "output/submission.zip")
    if not os.path.exists(zp):
        return
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "output"))
        os.makedirs(os.path.join(d, "state"))
        os.makedirs(os.path.join(d, "vendor_data"))
        open(os.path.join(d, "vendor_data", "deck_catalogue.txt"), "w").write(
            "Deck catalogue: 22 gage 36/7; 24 gage 36/9.\n")
        shutil.copy(zp, os.path.join(d, "output", "submission.zip"))
        snap = _probe(d, os.path.join(d, "state", "snap.json"))
        sh = [x for x in snap["files"]["deck_design.xlsx"]["sheets"] if x["name"] == "Zones"][0]
        assert "36/8" in (sh.get("patterns") or []), sh.get("patterns")
        d2 = serve.validate_contract(SPEC, snap)
        assert any("support pattern '36/8' not in catalogue" in x for x in d2), d2


def test_prose_design_basis_not_flagged_and_drift_locations():
    snap = {"files": {
        "submission.zip": {"size": 4000, "zip_ok": True},
        "deck_design.xlsx": {"size": 5000, "sheets": [
            {"name": "Drifts", "key": "drifts",
             "cols": {"location": {"distinct": ["MEP-PH-1", "SCR-N", "PARAPET", "RTU-1"]}}}]},
        "design_basis.md": {"size": 4000, "chars": 3000,
                            "head": "# Roof deck design basis\nMEP-PH-1, PARAPET, RTU-1 drifts described.\n"}}}
    spec = {"archive": "submission.zip", "files": [
        {"name": "design_basis.md", "role": "memo"}]}
    d = serve.validate_contract(spec, snap)
    assert not any("C_BAD_DESIGN_BASIS" in x for x in d), d
    assert any("SCR-N" in x and x.startswith("T_REF:") for x in d), d
    snap["files"]["design_basis.md"]["head"] += " SCR-N face S drift.\n"
    d2 = serve.validate_contract(spec, snap)
    assert not any(x.startswith("T_REF:") for x in d2), d2
    # foundation-strategy spec (has foundation_geometry.json) keeps the fenced-json rule
    spec2 = {"archive": "submission.zip", "files": [
        {"name": "foundation_geometry.json", "role": "json"},
        {"name": "design_basis.md", "role": "memo"}]}
    d3 = serve.validate_contract(spec2, snap)
    assert any("C_BAD_DESIGN_BASIS" in x for x in d3), d3


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for fn in fns:
        fn()
        print("PASS", fn.__name__)
    print("%d passed" % len(fns))
