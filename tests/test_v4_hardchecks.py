"""Unit + scripted-loop tests for the v4 hard-check layer (M3-M7).

Groups (analysis/V4_PLAN.md section 2, analysis/V4_HARDCHECK_IMPL.md):
  1. parse_contract_spec (wind-like, roof-like, script-like, empty)
  2. validate_contract (M6 missing / bad files, sheets, columns, kinds)
  3. HC_PROBE_PY on real xlsx + zip + loose dir (container helper script)
  4. HC_REGISTER_PY on a synthetic corpus + register (M4 reasons, verdicts)
  5. validate_truth (M5 grid, scenario, sign, frac, placeholder, ref, stale)
  6. conflict_discipline_check (M3)
  7. hc_gate round controller (bounce -> pass, rounds spent, inert, time)
  8. M7 budget / convergence (reason, enter_convergence, run() integration)

Run:  python tests/test_v4_hardchecks.py   (from the repo root, in the venv)
"""

import asyncio
import copy
import io
import json
import os
import subprocess
import sys
import tempfile
import zipfile

os.environ.setdefault("MODEL_NAME", "deepseek-ai/DeepSeek-V3.2")
os.environ.setdefault("MODEL_BASE_URL", "https://example.invalid/v1")
os.environ.setdefault("MODEL_API_KEY", "dummy")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
import serve  # noqa: E402
from test_v4_rubric import FakeSession, make_reply  # noqa: E402

WIND_INST = """# Wind diaphragm shear

## What you must deliver

Write **`output/submission.zip`** containing exactly these five files.

**1. `lateral_schedule.xlsx`** — nine worksheets.

* `DeckZones`: one row per deck zone — `zone_id, deck_code, capacity_plf, cost_usd`.
* `ShearWalls`: one row per wind scenario per wall line — `scenario, line, line_load_plf, reaction_kips`.
* `Drift`: one row per wind scenario per global axis — `scenario, direction, deflection_in`.
* `Cost`: one row per cost item — `item, quantity, total_usd`.

**2. `diaphragm_plan.dxf`**

**3. `constraint_register.xlsx`** — sheet `Register`, columns `document, clause, requirement, value, units, items`

**4. `calculations.pdf`**

**5. `design_basis.md`**

## Scoring

Check the twelve wind scenarios on every wall line. Report all results as
**magnitudes**. A register whose precision falls below 0.60 is voided entirely.
"""

ROOF_INST = """## Deliverable

Write one file, `output/submission.zip`, containing at its root:

### 1. `deck_design.xlsx` — the design (sheet names and column headers exactly as below)

* **Zones**: `zone_id`, `x0_ft`, `y0_ft`, `x1_ft`
* **BOM**: `item`, `quantity`, `unit`

### 2. `constraint_register.xlsx` — the requirements you designed to

Sheet `Register` with columns `document`, `clause`, `value`, `applies_to`
"""

MEP_INST = """## Expected output

One self-contained Python script at `output/solution.py` that builds the model
and writes one IFC4 file to `sys.argv[1]` (default `output/model.ifc`).

## Constraints

The script must run headless in 300 s, deterministically, with no network.
Use `ifcopenshell==0.8.4` (+ numpy only).
"""

SMALL_INST = """Write the package to `output/submission.zip`.

## What you must deliver

Write **`output/submission.zip`** containing exactly these two files:

**1. `notes.xlsx`** — two worksheets.
* `Items`: one row per item — `item_id, value, units`.
* `Totals`: one row per item — `item_id, total_usd`.

**2. `basis.md`** — the basis memo.
"""

SHEET_COLS = {
    "DeckZones": ["zone_id", "deck_code", "capacity_plf", "cost_usd"],
    "ShearWalls": ["scenario", "line", "line_load_plf", "reaction_kips"],
    "Drift": ["scenario", "direction", "deflection_in"],
    "Cost": ["item", "quantity", "total_usd"],
}


def build_notes_xlsx(good=True, path=None):
    """notes.xlsx (Items + optional Totals) written with openpyxl."""
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Items"
    ws.append(["item_id", "value", "units"])
    ws.append(["I01", 1.5, "ft"])
    ws.append(["I02", 2.0, "ft"])
    if good:
        ws2 = wb.create_sheet("Totals")
        ws2.append(["item_id", "total_usd"])
        ws2.append(["I01", 10])
        ws2.append(["I02", 20])
    if path:
      wb.save(path)
      return path
    bio = io.BytesIO()
    wb.save(bio)
    return bio.getvalue()


def build_small_zip(path, good=True):
    memo = (
        b"# Basis\n\nThe basis memo states the method, the inputs and the "
        b"result of the calculation in full sentences.\n"
    )
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
      z.writestr("notes.xlsx", build_notes_xlsx(good=good))
      z.writestr("basis.md", memo)
    return path


def _sheet(name, headers, n_rows, cols=None, **kw):
    d = {
        "name": name, "key": serve._hc_key(name), "headers": list(headers),
        "n_rows": n_rows, "placeholders": 0, "dup_headers": [],
        "cols": cols or {},
    }
    for h in headers:
      d["cols"].setdefault(h, {
          "n_distinct": max(1, n_rows), "distinct": [], "n_null": 0,
          "n_neg": 0, "min": 0.0, "max": 1.0, "numeric": True,
      })
    d.update(kw)
    return d


def _col(vals, numeric=True, neg=0, mn=0.0, mx=1.0):
    return {
        "n_distinct": len(set(vals)), "distinct": sorted(set(vals))[:30],
        "n_null": 0, "n_neg": neg, "min": mn, "max": mx, "numeric": numeric,
    }


def wind_snap():
    """A valid M6/M5 snapshot for WIND_INST."""
    sheets = []
    for name, cols in SHEET_COLS.items():
      if name == "DeckZones":
        cols_d = {
            "zone_id": _col(["Z01", "Z02", "Z03", "Z04", "Z05", "Z06"], numeric=False),
            "deck_code": _col(["D1"], numeric=False),
            "capacity_plf": _col(["100", "110", "120", "130", "140", "150"], mn=100, mx=150),
            "cost_usd": _col(["10", "20", "30", "40", "50", "60"], mn=10, mx=60),
        }
        sheets.append(_sheet(name, cols, 6, cols_d))
      elif name == "ShearWalls":
        cols_d = {
            "scenario": _col([f"S{i:02d}" for i in range(1, 13)], numeric=False),
            "line": _col(["N", "S", "E", "W"], numeric=False),
            "line_load_plf": _col(["100", "110"], mn=100, mx=110),
            "reaction_kips": _col(["10", "20"], mn=10, mx=20),
        }
        sheets.append(_sheet(name, cols, 48, cols_d))
      elif name == "Drift":
        cols_d = {
            "scenario": _col([f"S{i:02d}" for i in range(1, 13)], numeric=False),
            "direction": _col(["EW", "NS"], numeric=False),
            "deflection_in": _col(["0.1", "0.2"], mn=0.1, mx=0.2),
        }
        sheets.append(_sheet(name, cols, 24, cols_d))
      else:  # Cost
        cols_d = {
            "item": _col(["A", "B", "C", "D"], numeric=False),
            "quantity": _col(["1", "2", "3", "4"], mn=1, mx=4),
            "total_usd": _col(["10", "20", "30", "40"], mn=10, mx=40),
        }
        sheets.append(_sheet(name, cols, 4, cols_d))
    for extra in ("ChordSchedule", "Piers", "Chords", "Diaphragm", "Convergence"):
      sheets.append(_sheet(extra, ["id"], 2, {"id": _col(["A", "B"], numeric=False)}))
    return {"files": {
        "submission.zip": {"base": "submission.zip", "size": 5000, "ext": ".zip",
                           "zip_ok": True, "entries": 5},
        "lateral_schedule.xlsx": {"base": "lateral_schedule.xlsx", "size": 9000,
                                  "ext": ".xlsx", "sheets": sheets},
        "constraint_register.xlsx": {"base": "constraint_register.xlsx", "size": 5000,
                                     "ext": ".xlsx", "sheets": [
            _sheet("Register", ["document", "clause", "requirement", "value",
                                "units", "items"], 5)]},
        "diaphragm_plan.dxf": {"base": "diaphragm_plan.dxf", "size": 5000,
                               "ext": ".dxf", "dxf_ok": True},
        "calculations.pdf": {"base": "calculations.pdf", "size": 5000,
                             "ext": ".pdf", "magic": "%PDF-1.7"},
        "design_basis.md": {"base": "design_basis.md", "size": 5000,
                            "ext": ".md", "chars": 2500},
    }}


def _snap_with(sheet_name, **kw):
    sn = wind_snap()
    for s in sn["files"]["lateral_schedule.xlsx"]["sheets"]:
      if s["name"] == sheet_name:
        s.update(kw)
    return sn


# ---------------------------------------------------------------------------
# Group 1: parse_contract_spec
# ---------------------------------------------------------------------------

def test_parse_contract():
    spec = serve.parse_contract_spec(WIND_INST)
    assert spec["archive"] == "submission.zip", spec
    names = [f["name"] for f in spec["files"]]
    assert names == ["lateral_schedule.xlsx", "diaphragm_plan.dxf",
                     "constraint_register.xlsx", "calculations.pdf",
                     "design_basis.md"], names
    roles = {f["name"]: f["role"] for f in spec["files"]}
    assert roles == {
        "lateral_schedule.xlsx": "workbook", "diaphragm_plan.dxf": "drawing",
        "constraint_register.xlsx": "register", "calculations.pdf": "pdf",
        "design_basis.md": "memo",
    }, roles
    wb = spec["files"][0]
    assert wb["sheet_count"] == 9, wb.get("sheet_count")
    smap = {s["name"]: s for s in wb["sheets"]}
    assert set(smap) == set(SHEET_COLS), set(smap)
    assert smap["ShearWalls"]["columns"] == SHEET_COLS["ShearWalls"]
    assert "scenario" in smap["ShearWalls"]["row_rule"]
    assert "wall line" in smap["ShearWalls"]["row_rule"]
    reg = spec["files"][2]
    assert reg["sheets"][0]["columns"] == [
        "document", "clause", "requirement", "value", "units", "items"]
    assert serve._hc_expected_scenarios(WIND_INST) == 12

    roof = serve.parse_contract_spec(ROOF_INST)
    rnames = [f["name"] for f in roof["files"]]
    assert rnames == ["deck_design.xlsx", "constraint_register.xlsx"], rnames
    rwb = roof["files"][0]
    assert [s["name"] for s in rwb["sheets"]] == ["Zones", "BOM"]
    assert rwb["sheets"][0]["columns"] == ["zone_id", "x0_ft", "x1_ft"] or \
        rwb["sheets"][0]["columns"] == ["zone_id", "x0_ft", "y0_ft", "x1_ft"]
    assert roof["files"][1]["sheets"][0]["columns"] == [
        "document", "clause", "value", "applies_to"]

    mep = serve.parse_contract_spec(MEP_INST)
    assert mep["archive"] is None
    assert [f["name"] for f in mep["files"]] == ["solution.py"]
    sc = mep["files"][0]
    assert sc["role"] == "script" and sc["runtime_sec"] == 300, sc
    assert sc["deps"] == ["ifcopenshell==0.8.4"], sc.get("deps")
    assert sc["argv_output"] is True and sc["default_output"] == "model.ifc"

    # plain numbered entries (cooling-water shape), no bold/marker around file
    cool = (
        "## Deliverable\nProduce `output/submission.zip` containing the files below.\n"
        "1. `flush_plan.csv` \u2014 one row per circuit and stage.\n"
        "2. `chemistry_plan.csv` \u2014 one row per chemical.\n"
        "3. `MOP.md` \u2014 the method of procedure.\n"
    )
    cs = serve.parse_contract_spec(cool)
    assert cs["archive"] == "submission.zip", cs
    assert [f["name"] for f in cs["files"]] == [
        "flush_plan.csv", "chemistry_plan.csv", "MOP.md"], cs["files"]
    assert cs["files"][2]["role"] == "memo"
    # numbered directory skipped, numbered workbook after it still parsed,
    # and markdown-table sheet spec parsed (division-26 shape)
    div = (
        "## What to deliver\n`output/submission.zip` containing:\n"
        "1. `specs/`: **one `.docx` per section.**\n"
        "2. `design_basis.xlsx`: the design basis workbook, with these sheets:\n\n"
        "| sheet | columns | |---|---| | `Sections` | `number`, `title`, `basis` | "
        "| `Feeders` | `feeder`, `size`, `fill_pct` |\n"
    )
    ds = serve.parse_contract_spec(div)
    assert ds["archive"] == "submission.zip", ds
    assert [f["name"] for f in ds["files"]] == ["design_basis.xlsx"], ds["files"]
    dwb = ds["files"][0]
    assert dwb["role"] == "workbook", dwb
    assert [sh["name"] for sh in dwb["sheets"]] == ["Sections", "Feeders"], dwb["sheets"]
    assert dwb["sheets"][1]["columns"] == ["feeder", "size", "fill_pct"]
    # no Deliverable heading: fallback anchors on "Hand back ... containing"
    # (not on the earlier "Write a first COMPLETE version ..." paragraph)
    dev = (
        "Write a first COMPLETE version of `output/submission.zip` within your first "
        "~100 steps.\n\n# Device takeoff\n\nProse about counting devices.\n\n"
        "Hand back `output/submission.zip` containing\n\n"
        "- `takeoff.csv` -- one row per device type.\n"
        "- `basis.md` -- the counting convention.\n\n"
        "## Verifier access (blind variant)\n\nNothing else.\n"
    )
    vs = serve.parse_contract_spec(dev)
    assert vs["archive"] == "submission.zip", vs
    assert [f["name"] for f in vs["files"]] == ["takeoff.csv", "basis.md"], vs["files"]
    assert vs["files"][1]["role"] == "memo"
    empty = serve.parse_contract_spec("Write a memo about the weather.")
    assert empty["files"] == [] and empty["archive"] is None
    assert serve._hc_expected_scenarios("ten wind scenarios") == 10
    assert serve._hc_expected_scenarios("no cases") is None
    print("  group 1 parse_contract_spec ok")


def test_parse_contract_single_file():
    # Q-007: real pre-application instruction (50578222679 trajectory step 0).
    # No Deliverable heading/bullets/backticks: only "Save it as ...docx".
    preapp = (
        "The DER Program Office needs the written response to Northline "
        "Renewables' pre-application request dated 07/02/2025 on Feeder "
        "ALN-108, which asks for written confirmation of available capacity "
        "for a 3 MW pure-generation project, before the 08/15/2025 League "
        "response. Review 2025-07-02_PreApp_Request_ALN-108.pdf against "
        "2025-07-14_Active_Queue_Report.xlsx and the DER Program records as "
        "they stand at 07/14/2025, including the Program Office's own case "
        "tracking, and issue the response the Program Office should send, "
        "with whatever it has to say about the figure. Record the call on "
        "the request's case in the case tracking, log any follow-up the "
        "response requires there, and close the case. Return your work as a "
        "single Word document, filed in the Program Office's correspondence "
        "folder in the document store, giving each determination with the "
        "basis you relied on, and the call made one way or the other.\n\n"
        "Save it as /filesystem/ALN-108_PreApplication_Response.docx."
    )
    sp = serve.parse_contract_spec(preapp)
    assert sp["archive"] is None and len(sp["files"]) == 1, sp
    f = sp["files"][0]
    assert f["name"] == "ALN-108_PreApplication_Response.docx", f
    assert f["ext"] == ".docx" and f["role"] == "file" and f["shorthand"], f
    # M6 now actually checks the named file instead of passing with files=[].
    d = serve.validate_contract(sp, {"files": {}})
    assert len(d) == 1 and d[0].startswith("C_MISSING_FILE") and "ALN-108" in d[0], d
    ok = serve.validate_contract(sp, {"files": {
        "aln-108_preapplication_response.docx": {"size": 12345, "ext": ".docx"}}})
    assert ok == [], ok

    # Real fire-solve wording ("Save as /filesystem/...docx please.") and
    # real solar wording ("... single Word document named Memo.docx").
    fire = ("Then the run I am authorizing, as I will run it.\n\nSave as "
            "/filesystem/CFDME-2025-041_transient_solve_disposition_revA.docx please.")
    sf = serve.parse_contract_spec(fire)
    assert [x["name"] for x in sf["files"]] == [
        "CFDME-2025-041_transient_solve_disposition_revA.docx"], sf
    solar = ("Review Bramwick_Commons_Screening_Memo_v1.docx against the "
             "records, and issue the memo. Return your work as a single Word "
             "document named Bramwick_Commons_Screen_Memo.docx, giving each "
             "determination with its basis.")
    ss = serve.parse_contract_spec(solar)
    assert [x["name"] for x in ss["files"]] == ["Bramwick_Commons_Screen_Memo.docx"], ss

    # Template/input mention must not be taken over the explicitly saved file.
    templ = ("Use `template.docx` as the format; save the finished record as "
             "`/filesystem/Record.docx`.")
    st = serve.parse_contract_spec(templ)
    assert [x["name"] for x in st["files"]] == ["Record.docx"], st

    # Same fallback covers single-file .md and .csv deliverables.
    md = serve.parse_contract_spec("Write your report to `output/summary.md` and stop.")
    assert [x["name"] for x in md["files"]] == ["summary.md"], md
    assert md["files"][0]["role"] == "file", md
    csv = serve.parse_contract_spec("Deliver a single CSV file named `tables/results.csv`.")
    assert [x["name"] for x in csv["files"]] == ["results.csv"], csv
    assert csv["files"][0]["ext"] == ".csv" and csv["files"][0]["role"] == "file", csv

    # No extension file named -> still no contract, not a false positive.
    none = serve.parse_contract_spec("Write a memo about the weather.")
    assert none["files"] == [] and none["archive"] is None, none
    print("  group 1b parse_contract_spec single file ok")


def test_parse_contract_table_deliverables():
    # Q-009: real frame-extension-method shape (50594459090 kit(2)): the six
    # deliverables are markdown-table rows under "## What to deliver", and the
    # packaging zip sentence sits in a later section, outside that block.
    frame = "" + (
        "You are working in `/filesystem/field_eng__constructability_4d__blind`.\n"
        "Write the final deliverable to `/filesystem/field_eng__constructability_4d__blind/output/submission.zip`.\n\n"
        "## What to deliver\n"
        "Write these six files into the output directory (`output/`), not into the input tree.\n\n"
        "| File | Required columns |\n|---|---|\n"
        "| `construction_sequence.csv` | `activity_id`, `zone`, `level`, `predecessors` |\n"
        "| `stability_check.csv` | `stage_id`, `zone`, `demand_lb`, `capacity_lb`, `verdict` |\n"
        "| `occupancy_report.csv` | `zone_lift`, `crane_hours_total`, `laydown_units` |\n"
        "| `temporary_works.json` | see below |\n"
        "| `constraint_register.csv` | `requirement`, `document`, `clause`, `value` |\n"
        "| `method_note.md` | prose, at least **200 words** |\n\n"
        "### temporary_works.json\n\n"
        "A single JSON object with `designer`, `drawing_reference` and `zone_lifts`.\n\n"
        "## How your package is checked\n\n"
        "Your programme is re-simulated.\n\n"
        "## Packaging your deliverable\n\n"
        "Write the deliverable files named above into `output/`, exactly as the brief describes.\n"
        "Then package them into a single zip at `output/submission.zip` — that archive is what gets graded.\n"
    )
    sp = serve.parse_contract_spec(frame)
    assert sp["archive"] == "submission.zip", sp
    assert [(f["name"], f["role"]) for f in sp["files"]] == [
        ("construction_sequence.csv", "file"),
        ("stability_check.csv", "file"),
        ("occupancy_report.csv", "file"),
        ("temporary_works.json", "json"),
        ("constraint_register.csv", "register"),
        ("method_note.md", "memo"),
    ], sp["files"]
    tj = [f for f in sp["files"] if f["name"] == "temporary_works.json"][0]
    assert tj["_body_chars"] > 80, tj  # body from the later heading was merged
    # M6 must now fail on the missing archive and on each missing loose file.
    miss = serve.validate_contract(sp, {"files": {}})
    assert any(x.startswith("C_MISSING_ARCHIVE") for x in miss), miss
    only_zip = serve.validate_contract(sp, {"files": {
        "submission.zip": {"size": 1234, "ext": ".zip"}}})
    assert len([x for x in only_zip if x.startswith("C_MISSING_FILE")]) == 6, only_zip
    full = {"files": {"submission.zip": {"size": 1234, "ext": ".zip"}}}
    for f in sp["files"]:
        full["files"][f["name"].lower()] = {
            "size": 100, "ext": f["ext"], "chars": 300}
    full["files"]["constraint_register.csv"]["sheets"] = [{
        "name": "Register", "key": "register", "n_rows": 3,
        "headers": ["requirement", "document", "clause", "value"], "kv_keys": []}]
    assert serve.validate_contract(sp, full) == [], serve.validate_contract(sp, full)

    # A non-deliverable input zip must not become the archive when there is
    # no explicit output/packaging verb pointing at it.
    benign = (
        "## What to deliver\n"
        "- `memo.md` — the final memo.\n\n"
        "## Notes\nThe support archive `inputs.zip` is read-only reference material.\n"
    )
    sb = serve.parse_contract_spec(benign)
    assert sb["archive"] is None, sb
    assert [f["name"] for f in sb["files"]] == ["memo.md"], sb
    print("  group 1c parse_contract_spec table deliverables ok")


# ---------------------------------------------------------------------------
# Group 2: validate_contract (M6)
# ---------------------------------------------------------------------------

def test_validate_contract():
    spec = serve.parse_contract_spec(WIND_INST)
    sn = wind_snap()
    assert serve.validate_contract(spec, sn) == []

    d = serve.validate_contract(spec, {"files": {}})
    assert len(d) == 1 and d[0].startswith("C_MISSING_ARCHIVE"), d

    bad = wind_snap()
    bad["files"]["submission.zip"] = {"zip_ok": False, "error": "bad zip", "size": 10}
    d = serve.validate_contract(spec, bad)
    assert len(d) == 1 and d[0].startswith("C_BAD_ARCHIVE"), d

    # missing workbook + missing memo
    sn2 = wind_snap()
    sn2["files"].pop("lateral_schedule.xlsx")
    d = serve.validate_contract(spec, sn2)
    assert len(d) == 1 and d[0].startswith("C_MISSING_FILE") and "lateral_schedule" in d[0], d
    sn2.pop("design_basis.md", None)
    sn2["files"].pop("design_basis.md")
    d = serve.validate_contract(spec, sn2)
    assert any(x.startswith("C_MISSING_FILE") and "design_basis" in x for x in d), d

    # sheet count + missing sheet + missing column + empty sheet
    sn3 = wind_snap()
    wb = sn3["files"]["lateral_schedule.xlsx"]
    sheets = wb["sheets"]
    drift = [s for s in sheets if s["name"] == "Drift"][0]
    drift["n_rows"] = 0
    for s in sheets:
      if s["name"] == "ShearWalls":
        s["headers"] = ["scenario", "line", "line_load_plf"]  # drops reaction_kips
    wb["sheets"] = [s for s in sheets if s["name"] != "Cost"]
    d = serve.validate_contract(spec, sn3)
    codes = [x.split(":", 1)[0] for x in d]
    assert "C_SHEET_COUNT" in codes and "C_MISSING_SHEET" in codes, d
    assert "C_MISSING_COLUMN" in codes and "C_EMPTY_SHEET" in codes, d

    # pdf / dxf / memo
    sn4 = wind_snap()
    sn4["files"]["calculations.pdf"]["magic"] = "HTML"
    sn4["files"]["diaphragm_plan.dxf"] = {"size": 20, "ext": ".dxf"}
    sn4["files"]["design_basis.md"]["chars"] = 3
    d = serve.validate_contract(spec, sn4)
    assert [x.split(":", 1)[0] for x in d] == ["C_BAD_DXF", "C_BAD_PDF", "C_EMPTY_MEMO"], d
    sn4 = wind_snap()
    sn4["files"]["diaphragm_plan.dxf"]["dxf_ok"] = False
    d = serve.validate_contract(spec, sn4)
    assert len(d) == 1 and d[0].startswith("C_BAD_DXF"), d

    # script entry (mep): too small
    mep = serve.parse_contract_spec(MEP_INST)
    d = serve.validate_contract(mep, {"files": {"solution.py": {"size": 10, "ext": ".py"}}})
    assert len(d) == 1 and d[0].startswith("C_TOO_SMALL"), d
    d = serve.validate_contract(mep, {"files": {"solution.py": {"size": 900, "ext": ".py"}}})
    assert d == [], d
    print("  group 2 validate_contract ok")


# ---------------------------------------------------------------------------
# Group 3: HC_PROBE_PY
# ---------------------------------------------------------------------------

def _run_py_script(body, cfg, tmp):
    spath = os.path.join(tmp, "_probe.py")
    with open(spath, "w") as f:
      f.write(body)
    env = dict(os.environ)
    env["PLE_HC_IN"] = json.dumps(cfg)
    p = subprocess.run([sys.executable, spath], cwd=tmp, env=env,
                       capture_output=True, text=True, timeout=120)
    assert p.returncode == 0, p.stderr[-600:]
    return json.load(open(cfg["out"]))


def test_probe_script():
    tmp = tempfile.mkdtemp(prefix="ple_hc_probe_")
    out = os.path.join(tmp, "output")
    os.makedirs(out)
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Items"
    ws.append(["item_id", "value", "units"])
    ws.append(["I01", 1.5, "ft"])
    ws.append(["I02", -2.0, None])
    ws.append(["I03", "TBD", "ft"])
    ws2 = wb.create_sheet("Totals")
    ws2.append(["item_id", "total_usd"])
    ws2.append(["I01", 10])
    ws2.append(["I02", 20])
    wb.save(os.path.join(out, "notes.xlsx"))
    with open(os.path.join(out, "memo.md"), "w") as f:
      f.write("# Memo\n\n" + "word " * 40 + "\n")
    with open(os.path.join(out, "plan.dxf"), "w") as f:
      f.write("0\nSECTION\n2\nHEADER\n0\nENDSEC\n0\nSECTION\n2\nENTITIES\n"
              + "0\nLINE\n" * 30 + "0\nENDSEC\n0\nEOF\n")
    with open(os.path.join(out, "calcs.pdf"), "wb") as f:
      f.write(b"%PDF-1.4\n% fake\n")
    zpath = os.path.join(out, "submission.zip")
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
      z.write(os.path.join(out, "notes.xlsx"), "notes.xlsx")
      z.write(os.path.join(out, "memo.md"), "memo.md")

    # (i) a zip deliverable
    cfg = {"out": os.path.join(tmp, "probe_zip.json"),
           "deliverables": ["output/submission.zip"]}
    data = _run_py_script(serve.HC_PROBE_PY, cfg, tmp)
    files = data["files"]
    assert "submission.zip" in files and files["submission.zip"]["zip_ok"] is True, files.keys()
    assert files["submission.zip"]["entries"] == 2
    rec = files["notes.xlsx"]
    smap = {s["name"]: s for s in rec["sheets"]}
    assert set(smap) == {"Items", "Totals"}, set(smap)
    items = smap["Items"]
    assert items["headers"] == ["item_id", "value", "units"], items["headers"]
    assert items["n_rows"] == 3, items["n_rows"]
    assert items["cols"]["value"]["n_neg"] == 1, items["cols"]["value"]
    assert items["cols"]["value"]["min"] == -2.0 and items["cols"]["value"]["max"] == 1.5
    assert items["placeholders"] == 2, items["placeholders"]
    assert items["cols"]["item_id"]["n_distinct"] == 3
    assert smap["Totals"]["n_rows"] == 2
    assert files["memo.md"]["chars"] > 100

    # (ii) a loose output directory
    cfg = {"out": os.path.join(tmp, "probe_dir.json"), "deliverables": ["output"]}
    data = _run_py_script(serve.HC_PROBE_PY, cfg, tmp)
    f2 = data["files"]
    assert {"notes.xlsx", "memo.md", "plan.dxf", "calcs.pdf"} <= set(f2), f2.keys()
    assert f2["plan.dxf"]["dxf_ok"] is True
    assert f2["calcs.pdf"]["magic"].startswith("%PDF")
    assert f2["notes.xlsx"]["sheets"][0]["n_rows"] == 3
    print("  group 3 HC_PROBE_PY ok")


# ---------------------------------------------------------------------------
# Group 4: HC_REGISTER_PY + _hc_register_defects (M4)
# ---------------------------------------------------------------------------

def test_register_analysis():
    tmp = tempfile.mkdtemp(prefix="ple_hc_reg_")
    proj = os.path.join(tmp, "project")
    os.makedirs(os.path.join(proj, "archive"))
    with open(os.path.join(proj, "EOR-NDDC-A2-S01.md"), "w") as f:
      f.write(
          "# Structural criteria EOR-NDDC-A2-S01\n\n"
          "4.1 Exposure Category: C. Enclosure classification: enclosed.\n"
          "4.2 Velocity pressure: q = 0.00256 Kz Kzt Kd Ke V^2 with V = 115 mph"
          " and Kd = 1.25, base shear 115 plf.\n"
          "4.3 Roof live load 20 psf.\n"
      )
    with open(os.path.join(proj, "NDDC-AHJ-014.md"), "w") as f:
      f.write("AHJ-1 Minimum parapet anchorage 0.60 klf per plan review.\n")
    with open(os.path.join(proj, "archive", "EOR-OLD-01.md"), "w") as f:
      f.write("3.2 Wind speed 140 mph. Superseded by EOR-NDDC-A2-S01.\n")

    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Register"
    ws.append(["document", "clause", "requirement", "value", "units", "items"])
    rows = [
        ["EOR-NDDC-A2-S01", "4.1", "Exposure Category", "C", "", "all wall lines"],
        ["EOR-NDDC-A2-S01", "4.1", "Enclosure classification", "enclosed", "", "lateral"],
        ["NDDC-AHJ-014", "AHJ-1", "Parapet anchorage", "0.60", "klf", "parapets"],
        ["EOR-NDDC-A2-S01", "9.9", "Ghost clause", "115", "", "all"],
        ["EOR-NDDC-A2-S01", "4.2", "Velocity", "999", "psf", "all"],
        ["XYZ-000", "4.1", "Unknown document", "115", "", "all"],
        ["EOR-OLD-01", "3.2", "Wind speed", "140", "mph", "all"],
        ["EOR-NDDC-A2-S01", "4.1", "Too many numbers", "1 2 3 4 5 6 7 8 9", "", "all"],
    ]
    for r in rows:
      ws.append(r)
    out = os.path.join(tmp, "output")
    os.makedirs(out)
    zpath = os.path.join(out, "submission.zip")
    bio = io.BytesIO()
    wb.save(bio)
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
      z.writestr("constraint_register.xlsx", bio.getvalue())
    state = os.path.join(tmp, "ple_state")
    os.makedirs(state)
    cfg = {
        "out": os.path.join(tmp, "reg.json"), "state_dir": state,
        "archive": "submission.zip", "deliverables": ["output/submission.zip"],
        "roots": [tmp],
        "register": {"file": "constraint_register.xlsx", "sheet": "Register",
                     "columns": ["document", "clause", "requirement", "value",
                                 "units", "items"]},
        "floor": 0.60, "max_clauses": 3, "max_numbers": 8, "max_prose": 300,
        "row_cap": 150, "max_files": 50, "max_bytes": 2 * 1024 * 1024,
    }
    res = _run_py_script(serve.HC_REGISTER_PY, cfg, tmp)
    assert res["rows"] == 8, res
    assert res["verified"] == 3, res
    assert res["wrong"] == 5, res
    br = res["by_reason"]
    assert br.get("noclause") == 1 and br.get("badnum") == 1, br
    assert br.get("nodoc") == 1 and br.get("superseded") == 1, br
    assert br.get("too_many_numbers") == 1, br
    assert abs(res["precision_est"] - 3 / 8) < 0.001, res["precision_est"]
    assert len(res["suspects"]) == 5
    reasons = {s["reason"] for s in res["suspects"]}
    assert reasons == {"noclause", "badnum", "nodoc", "superseded", "too_many_numbers"}

    # P1-10: gate precision uses hard_wrong=3 (nodoc+superseded+too_many_numbers) -> 3/6 = 0.50
    d = serve._hc_register_defects(res, 0.70)
    assert d[0].startswith("R_PRECISION"), d
    assert abs(res["precision_gate"] - 0.5) < 1e-3, res
    assert res["soft_wrong"] == 2 and res["hard_wrong"] == 3, res
    assert any(x.startswith("R_FORMAT") for x in d), d
    d2 = serve._hc_register_defects(res, 0.20)
    assert any(x.startswith("R_SUSPECT") for x in d2), d2
    assert serve._hc_register_defects({"rows": 0}, 0.6)[0].startswith("R_EMPTY")
    assert serve._hc_register_defects(None) == []
    assert serve._hc_register_defects({"error": "register workbook not found"})[0].startswith("R_UNREADABLE")
    print("  group 4 register analysis ok")


# ---------------------------------------------------------------------------
# Group 4b: W3 regression - resolve_doc revision tiers + doc_flags precision
# (run D 50496556187 wind-diaphragm-shear: M4 precision_est 0.2778 vs grader
#  0.8095; 20/26 wrong rows resolved "..._Rev2" to "..._Rev0_SUPERSEDED.pdf"
#  and 1 live study was marked superseded by "That value is superseded.")
# ---------------------------------------------------------------------------

def test_register_resolution_rev_and_doc_flags():
    tmp = tempfile.mkdtemp(prefix="ple_hc_regrev_")
    proj = os.path.join(tmp, "project")
    os.makedirs(os.path.join(proj, "archive"))
    with open(os.path.join(
        proj, "EOR-NDDC-A2-S01_Structural_Design_Criteria_Rev2.md"), "w") as f:
      f.write(
          "# Structural design criteria EOR-NDDC-A2-S01 Rev 2\n\n"
          "4.1 Exposure Category: C. Enclosure classification: enclosed.\n"
          "4.2 Velocity pressure: q = 0.00256 Kz Kzt Kd Ke V^2 with V = 115 mph"
          " and Kd = 1.25.\n"
          "4.3 Roof live load 20 psf.\n"
      )
    with open(os.path.join(
        proj, "archive",
        "EOR-NDDC-A2-S01_Structural_Design_Criteria_Rev0_SUPERSEDED.md"), "w") as f:
      f.write("4.1 Exposure Category: C.\n4.3 Roof live load 30 psf.\n")
    with open(os.path.join(proj, "TS-2026-02_Topographic_Wind_Study.md"), "w") as f:
      f.write(
          "TS-2026-02 Topographic Wind Study\n\n"
          "4.4 Topographic factor Kzt = 1.19.\n"
          "5. Note on earlier work: the 2024 preliminary structural criteria"
          " took Kzt = 1.00. That value is superseded.\n"
      )
    with open(os.path.join(proj, "NDDC-AHJ-014_AHJ_Letter.md"), "w") as f:
      f.write(
          "AHJ letter NDDC-AHJ-014\n\n"
          "4. Superseded correspondence\n"
          "This letter supersedes the 2024 pre-application memorandum, which"
          " referenced a basic wind speed of 105 mph.\n"
      )
    with open(os.path.join(proj, "ZZ-OLD-9_Legacy_Report.md"), "w") as f:
      f.write("Legacy report.\n4.1 Wind speed 140 mph.\n"
              "This document is superseded by Revision 2.\n")

    # (i) doc_flags: status sentences only, not every mention of "superseded"
    ccfg = {"out": os.path.join(tmp, "corpus.json"), "roots": [proj],
            "max_files": 50, "max_bytes": 2 * 1024 * 1024}
    cdata = _run_py_script(serve.HC_CORPUS_PY, ccfg, tmp)
    flags = {d["name"]: d["superseded"] for d in cdata["docs"]}
    assert flags["TS-2026-02_Topographic_Wind_Study.md"] is False, flags
    assert flags["NDDC-AHJ-014_AHJ_Letter.md"] is False, flags
    assert flags["EOR-NDDC-A2-S01_Structural_Design_Criteria_Rev2.md"] is False, flags
    assert flags["EOR-NDDC-A2-S01_Structural_Design_Criteria_Rev0_SUPERSEDED.md"] is True, flags
    assert flags["ZZ-OLD-9_Legacy_Report.md"] is True, flags

    # (ii) register resolution: citing Rev2 lands on Rev2, not on the 7/8
    # token-similar Rev0_SUPERSEDED sibling; citing Rev0 still lands on Rev0
    import openpyxl
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Register"
    ws.append(["document", "clause", "requirement", "value", "units", "items"])
    rows = [
        ["EOR-NDDC-A2-S01_Structural_Design_Criteria_Rev2", "4.1",
         "Exposure Category", "C", "", "all wall lines"],
        ["EOR-NDDC-A2-S01_Structural_Design_Criteria_Rev2", "4.3",
         "Roof live load", "20", "psf", "roof"],
        ["TS-2026-02_Topographic_Wind_Study", "4.4",
         "Topographic factor", "1.19", "", "all"],
        ["EOR-NDDC-A2-S01_Structural_Design_Criteria_Rev0", "4.3",
         "Roof live load", "30", "psf", "roof"],
        ["EOR-NDDC-A2-S01_Structural_Design_Criteria_Rev2", "4.9",
         "Ghost clause", "20", "", "all"],
    ]
    for r in rows:
      ws.append(r)
    out = os.path.join(tmp, "output")
    os.makedirs(out)
    zpath = os.path.join(out, "submission.zip")
    bio = io.BytesIO()
    wb.save(bio)
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
      z.writestr("constraint_register.xlsx", bio.getvalue())
    state = os.path.join(tmp, "ple_state")
    os.makedirs(state)
    cfg = {
        "out": os.path.join(tmp, "reg.json"), "state_dir": state,
        "archive": "submission.zip", "deliverables": ["output/submission.zip"],
        "roots": [tmp],
        "register": {"file": "constraint_register.xlsx", "sheet": "Register",
                     "columns": ["document", "clause", "requirement", "value",
                                 "units", "items"]},
        "floor": 0.60, "max_clauses": 3, "max_numbers": 8, "max_prose": 300,
        "row_cap": 150, "max_files": 60, "max_bytes": 2 * 1024 * 1024,
    }
    res = _run_py_script(serve.HC_REGISTER_PY, cfg, tmp)
    assert res["rows"] == 5, res
    assert res["verified"] == 3, res
    assert res["wrong"] == 2, res
    assert res["by_reason"] == {"superseded": 1, "noclause": 1}, res["by_reason"]
    sus = {s["row"]: s["reason"] for s in res["suspects"]}
    assert sus == {4: "superseded", 5: "noclause"}, sus
    assert abs(res["precision_est"] - 0.6) < 1e-3, res["precision_est"]
    print("  group 4b register resolve Rev-tier + doc_flags precision ok")


# ---------------------------------------------------------------------------
# Group 5: validate_truth (M5)
# ---------------------------------------------------------------------------

def test_truth_validation():
    spec = serve.parse_contract_spec(WIND_INST)
    ctx = {"expected_scenarios": 12, "magnitudes": True, "id_stats": {}}
    assert serve.validate_truth(spec, wind_snap(), ctx) == []

    # "deck zone" is one entity (a zone that carries a deck), not the
    # Cartesian product deck_code x zone_id: two zones on two different deck
    # codes are two rows and must not be flagged as a missing grid.
    assert serve._hc_rule_columns(
        "one row per deck zone", ["zone_id", "deck_code"],
        {"headers": ["zone_id", "deck_code"]}) == ["zone_id"]
    assert serve._hc_rule_columns(
        "one row per deck", ["zone_id", "deck_code"],
        {"headers": ["zone_id", "deck_code"]}) == ["deck_code"]
    sn = wind_snap()
    for s in sn["files"]["lateral_schedule.xlsx"]["sheets"]:
      if s["name"] == "DeckZones":
        s["n_rows"] = 2
        s["cols"]["zone_id"] = _col(["Z01", "Z02"], numeric=False)
        s["cols"]["deck_code"] = _col(["D1", "D2"], numeric=False)
    d = serve.validate_truth(spec, sn, ctx)
    assert not any(x.startswith("T_GRID") for x in d), d

    # grid incomplete: ShearWalls 12 scenarios x 4 lines = 48, only 36 rows
    d = serve.validate_truth(spec, _snap_with("ShearWalls", n_rows=36), ctx)
    assert len(d) == 1 and d[0].startswith("T_GRID_INCOMPLETE"), d
    assert "48" in d[0] and "36" in d[0]

    # grid dupe: Drift 12 x 2 = 24, 30 rows
    d = serve.validate_truth(spec, _snap_with("Drift", n_rows=30), ctx)
    assert len(d) == 1 and d[0].startswith("T_GRID_DUPE"), d

    # scenario count
    sn = wind_snap()
    for s in sn["files"]["lateral_schedule.xlsx"]["sheets"]:
      if s["name"] == "Drift":
        s["cols"]["scenario"] = _col([f"S{i:02d}" for i in range(1, 12)], numeric=False)
        s["n_rows"] = 22
    d = serve.validate_truth(spec, sn, ctx)
    assert any(x.startswith("T_SCEN_COUNT") for x in d), d

    # negative value when the instruction asks for magnitudes
    sn = wind_snap()
    for s in sn["files"]["lateral_schedule.xlsx"]["sheets"]:
      if s["name"] == "DeckZones":
        s["cols"]["cost_usd"]["n_neg"] = 1
    d = serve.validate_truth(spec, sn, ctx)
    assert len(d) == 1 and d[0].startswith("T_SIGN"), d
    assert serve.validate_truth(spec, sn, dict(ctx, magnitudes=False)) == []

    # placeholder density
    d = serve.validate_truth(spec, _snap_with("Cost", placeholders=6), ctx)
    assert any(x.startswith("T_PLACEHOLDER") for x in d), d

    # fraction out of range
    fspec = {"archive": None, "files": [{
        "name": "a.xlsx", "role": "workbook",
        "sheets": [{"name": "W", "key": "w", "columns": ["x_frac"], "row_rule": ""}],
    }]}
    fsnap = {"files": {"a.xlsx": {"sheets": [
        _sheet("W", ["x_frac"], 4, {"x_frac": _col(["1", "2"], mn=-0.1, mx=1.2)}),
    ]}}}
    d = serve.validate_truth(fspec, fsnap, {})
    assert len(d) == 1 and d[0].startswith("T_FRAC"), d

    # cross-sheet key coverage (master Schedule 4 chords, Forces uses 2)
    mspec = {"archive": None, "files": [{
        "name": "m.xlsx", "role": "workbook",
        "sheets": [
            {"name": "Schedule", "key": "schedule", "columns": ["chord_id"], "row_rule": ""},
            {"name": "Forces", "key": "forces", "columns": ["scenario", "chord_id"],
             "row_rule": "one row per scenario per chord"},
        ],
    }]}
    msnap = {"files": {"m.xlsx": {"sheets": [
        _sheet("Schedule", ["chord_id"], 4, {
            "chord_id": _col(["CH01", "CH02", "CH03", "CH04"], numeric=False)}),
        _sheet("Forces", ["scenario", "chord_id"], 3, {
            "scenario": _col(["W1", "W2"], numeric=False),
            "chord_id": _col(["CH01", "CH02"], numeric=False)}),
    ]}}}
    d = serve.validate_truth(mspec, msnap, {})
    codes = [x.split(":", 1)[0] for x in d]
    assert "T_REF" in codes and "T_GRID_INCOMPLETE" in codes, d
    ref = [x for x in d if x.startswith("T_REF")][0]
    assert "CH03" in ref and "CH04" in ref, ref

    # stale ids: only in superseded documents
    d = serve.validate_truth(spec, wind_snap(), dict(ctx, id_stats={
        "chord_id": {"n": 4, "gov": 0, "sup": 2, "none": 2,
                     "sup_examples": ["CH05", "CH06"], "gov_examples": [],
                     "none_examples": ["CH07", "CH08"]},
    }))
    assert len(d) == 1 and d[0].startswith("T_STALE_IDS"), d
    assert "CH05" in d[0]
    # some hit in a governing doc -> no defect
    d = serve.validate_truth(spec, wind_snap(), dict(ctx, id_stats={
        "chord_id": {"n": 4, "gov": 2, "sup": 1, "none": 1,
                     "sup_examples": ["CH05"], "gov_examples": ["CH01"], "none_examples": []},
    }))
    assert d == [], d
    print("  group 5 validate_truth ok")


# ---------------------------------------------------------------------------
# Group 6: conflict_discipline_check (M3)
# ---------------------------------------------------------------------------

def test_conflict_discipline():
    items = [
        {"id": "A1", "kind": "conflict",
         "text": "Table 4-1 gives 115 mph, Section 4.2 gives 120 mph", "check": "", "hint": ""},
        {"id": "A2", "kind": "disposition",
         "text": "Recommend approving the alternate deck detail", "check": "", "hint": ""},
        {"id": "A3", "kind": "disposition",
         "text": "The alternate deck detail", "check": "", "hint": ""},
        {"id": "A4", "kind": "question", "text": "What is the wind speed?", "check": "", "hint": ""},
    ]
    bad = "# Memo\nWe adopt 120 mph. The alternate deck detail is fine.\n"
    d = serve.conflict_discipline_check(bad, items)
    codes = [x.split(":", 1)[0] for x in d]
    assert "CF_NO_GOVERNING" in codes, d
    assert "DP_NO_BASIS" in codes, d
    assert "DP_NO_DECISION" in codes, d
    assert not any(x.startswith("CF_NO_CONFLICT") for x in d), d
    # the plain question item is ignored; one defect per item (first missing)
    assert len(d) == 3, d
    # decision + clause basis present, but no "what would change this"
    d = serve.conflict_discipline_check(
        "Approve the alternate deck detail per Section 5.4.2.",
        [{"id": "A5", "kind": "disposition",
          "text": "Approve the alternate deck detail", "check": "", "hint": ""}])
    assert len(d) == 1 and d[0].startswith("DP_NO_CHANGE"), d
    good = (
        "# Memo\nTable 4-1 (115 mph) and Section 4.2 (120 mph) conflict; the "
        "2026 as-built survey governs and supersedes Table 4-1, so 120 mph is "
        "adopted. Disposition A2: approve the alternate deck detail per "
        "Section 5.4.2; this conclusion would change if the revised calcs "
        "show 115 mph. Disposition A3: conditional approval of the alternate "
        "deck detail per Table 7-2, provided that the anchorage check passes."
    )
    assert serve.conflict_discipline_check(good, items) == []
    assert serve.conflict_discipline_check("", items) == []
    assert serve.conflict_discipline_check(bad, []) == []
    # a conflict item that never says which source governs
    d = serve.conflict_discipline_check("We adopt 120 mph.", [items[0]])
    assert len(d) == 1 and d[0].startswith("CF_NO_GOVERNING"), d
    # "(115 vs 120) conflict" wording satisfies CF_NO_CONFLICT
    d = serve.conflict_discipline_check(
        "The two values conflict (115 vs 120); the latest revision governs, "
        "so 120 is adopted.", [items[0]])
    assert d == [], d
    print("  group 6 conflict_discipline ok")


# ---------------------------------------------------------------------------
# Group 7: hc_gate round controller
# ---------------------------------------------------------------------------

def _hc_env(tmp):
    os.makedirs(os.path.join(tmp, "output"), exist_ok=True)
    os.makedirs(os.path.join(tmp, "ple_state"), exist_ok=True)
    return tmp


def test_hc_gate_round_controller():
    old = (serve.HC_ROUNDS, serve.HC_MIN_SECONDS, serve.STATE_DIR, serve.HARDCHECK_ENABLED)
    try:
      serve.HARDCHECK_ENABLED = True
      serve.HC_ROUNDS = 2
      serve.HC_MIN_SECONDS = 240
      tmp = _hc_env(tempfile.mkdtemp(prefix="ple_hc_gate_"))
      serve.STATE_DIR = os.path.join(tmp, "ple_state")
      zpath = os.path.join(tmp, "output", "submission.zip")
      build_small_zip(zpath, good=False)
      sess = FakeSession(tmp, SMALL_INST, seconds=3600)

      async def main():
        ag = serve.Agent(sess)
        r1 = await ag.hc_gate()
        assert r1 == "bounce", r1
        assert ag.hc_round == 1 and not ag.hc_pass
        msg = ag.messages[-1]["content"]
        assert msg.startswith("[harness hard-check] round 1/2"), msg[:80]
        assert "C_MISSING_SHEET" in msg and "Totals" in msg, msg[:800]
        assert "[hc] round 1/2" in ag.state_line(), ag.state_line()
        st = json.loads(open(os.path.join(serve.STATE_DIR, "hardchecks.json")).read())
        assert st["round"] == 1 and st["pass"] is False
        assert st["log"][0]["event"] == "bounce"
        assert any("v4 hc: bounce 1/2" in l for l in sess.logs), sess.logs

        build_small_zip(zpath, good=True)
        r2 = await ag.hc_gate()
        assert r2 == "pass", r2
        assert ag.hc_pass and (ag.bits & serve.BIT_HC)
        assert "hardchecked" in ag.state_line() and "pass" in ag.state_line()
        st = json.loads(open(os.path.join(serve.STATE_DIR, "hardchecks.json")).read())
        assert st["pass"] is True and st["round"] == 1
        assert st["log"][-1]["event"] == "pass"
        assert st["last"]["codes"] == []
        assert any("v4 hc: PASS" in l for l in sess.logs)
        assert any("v4 hc M6 contract: files=" in l for l in sess.logs)
        assert any("v4 hc M4 register:" in l for l in sess.logs)
        assert any("v4 hc M5 truth: defects=0" in l for l in sess.logs)
        # a passing gate is sticky
        assert await ag.hc_gate() == "pass"

        # ---- rounds exhausted: HC_ROUNDS=1 -> one bounce, then residual pass
        serve.HC_ROUNDS = 1
        tmp2 = _hc_env(tempfile.mkdtemp(prefix="ple_hc_gate2_"))
        serve.STATE_DIR = os.path.join(tmp2, "ple_state")
        build_small_zip(os.path.join(tmp2, "output", "submission.zip"), good=False)
        sess2 = FakeSession(tmp2, SMALL_INST, seconds=3600)
        ag2 = serve.Agent(sess2)
        assert await ag2.hc_gate() == "bounce"
        assert ag2.hc_round == 1
        r = await ag2.hc_gate()
        assert r == "pass" and ag2.hc_pass is False, r
        st2 = json.loads(open(os.path.join(serve.STATE_DIR, "hardchecks.json")).read())
        assert st2["log"][-1]["event"] == "residual", st2["log"]
        assert any("rounds used up" in l for l in sess2.logs), sess2.logs
        assert await ag2.hc_gate() == "skip"

        # ---- layer inert: HC_ROUNDS=0
        serve.HC_ROUNDS = 0
        ag3 = serve.Agent(sess2)
        assert await ag3.hc_gate() == "skip"
        assert ag3.hc_round == 0 and ag3.messages == []

        # ---- little time left -> skip
        serve.HC_ROUNDS = 2
        sess3 = FakeSession(tmp2, SMALL_INST, seconds=100)
        ag4 = serve.Agent(sess3)
        assert await ag4.hc_gate() == "skip"
        assert any("little time left" in l for l in sess3.logs), sess3.logs

        # ---- HARDCHECK_ENABLED=False -> skip
        serve.HARDCHECK_ENABLED = False
        sess4 = FakeSession(tmp2, SMALL_INST, seconds=3600)
        assert await serve.Agent(sess4).hc_gate() == "skip"
      asyncio.run(main())
    finally:
      serve.HC_ROUNDS, serve.HC_MIN_SECONDS, serve.STATE_DIR, serve.HARDCHECK_ENABLED = old
    print("  group 7 hc_gate round controller ok")


# ---------------------------------------------------------------------------
# Group 8: M7 budget & convergence
# ---------------------------------------------------------------------------

def test_convergence_and_m7():
    old = (serve.HC_ROUNDS, serve.HC_MIN_SECONDS, serve.STATE_DIR, serve.HARDCHECK_ENABLED,
           serve.HC_CONVERGE_MAX_ROUNDS, serve.VERIFY_ROUNDS, serve.LEDGER_ENABLED,
           serve.AUDIT_ROUNDS)
    try:
      serve.HARDCHECK_ENABLED = True
      serve.HC_ROUNDS = 2
      serve.HC_MIN_SECONDS = 240
      serve.AUDIT_ROUNDS = 0
      tmp = _hc_env(tempfile.mkdtemp(prefix="ple_hc_m7_"))
      serve.STATE_DIR = os.path.join(tmp, "ple_state")
      sess = FakeSession(tmp, SMALL_INST, seconds=3600)

      async def part_a():
        ag = serve.Agent(sess)
        ag.rubric_layer = True  # rubric task: audit layer exists, soft cap defers for it
        assert ag.hc_budget_reason() == ""
        sess.limits = {"exec_timeout_sec": 600, "agent_timeout_sec": 6000}
        sess.seconds = 600            # (6000 - 600) / 60 = 90 min
        # M7 gate (2026-12-19): the token/elapsed budget triggers are deferred
        # until v4_gate ran at least one audit call (audit_calls >= 1 or
        # audit_pass); verify_fails >= 2 is not deferred.
        assert ag.hc_budget_reason() == ""
        assert "min elapsed" in ag.hc_budget_deferred_reason()
        ag.audit_calls = 1
        r = ag.hc_budget_reason()
        assert "min elapsed" in r, r
        assert ag.hc_budget_deferred_reason() == ""
        ag.audit_calls = 0
        sess.seconds = 3000           # 50 min
        assert ag.hc_budget_reason() == ""
        ag.cum_prompt_tokens = serve.HC_BUDGET_PROMPT_TOKENS
        assert ag.hc_budget_reason() == ""
        assert "prompt tokens" in ag.hc_budget_deferred_reason()
        ag.audit_pass = True
        assert "prompt tokens" in ag.hc_budget_reason()
        ag.audit_pass = False
        ag.cum_prompt_tokens = 0
        ag.verify_fails = 2
        assert "verifier FAILED" in ag.hc_budget_reason()
        ag.verify_fails = 0
        sess.limits = {"exec_timeout_sec": 600}
        sess.seconds = 3600

        # enter_convergence appends one notice, state_line reflects it
        before = len(ag.messages)
        await ag.enter_convergence("unit test")
        assert ag.convergence and ag.conv_rounds == 0
        assert len(ag.messages) == before + 1
        assert "Convergence mode is on" in ag.messages[-1]["content"]
        assert "[conv] ON" in ag.state_line(), ag.state_line()
        await ag.enter_convergence("again")
        assert len(ag.messages) == before + 1
        assert any("convergence ON" in l for l in sess.logs), sess.logs
      asyncio.run(part_a())

      # ---- full run(): hard-check bounce, worker fixes the zip, gate passes
      serve.VERIFY_ROUNDS = 0
      serve.LEDGER_ENABLED = False
      tmp1 = _hc_env(tempfile.mkdtemp(prefix="ple_hc_run1_"))
      serve.STATE_DIR = os.path.join(tmp1, "ple_state")
      z1 = os.path.join(tmp1, "output", "submission.zip")
      build_small_zip(z1, good=False)

      async def part_b():
        sess1 = FakeSession(tmp1, SMALL_INST, seconds=3600)
        ag = serve.Agent(sess1)
        state = {"n": 0}

        async def fake_complete(self, tool_choice="auto", reserve=None, head=None):
          state["n"] += 1
          n = state["n"]
          self.prompt_tokens = 100
          self.total_tokens += 100
          if n == 1:
            return make_reply(calls=[("bash", {"command": "ls output"})])
          if n == 2:
            return make_reply("Wrote the package to output/submission.zip.")
          if n == 3:
            build_small_zip(z1, good=True)
            return make_reply(calls=[("bash", {"command": "ls -la output"})])
          return make_reply("Wrote the package to output/submission.zip.")

        orig = serve.Agent.complete
        serve.Agent.complete = fake_complete
        try:
          out = await ag.run()
        finally:
          serve.Agent.complete = orig
        # P1-12 adds one final-answer self-check turn (4 -> 5)
        assert state["n"] == 5, state["n"]
        assert ag.hc_round == 1 and ag.hc_pass is True, (ag.hc_round, ag.hc_pass)
        assert ag.bits & serve.BIT_HC
        assert any("[harness hard-check]" in (m.get("content") or "")
                   for m in ag.messages if m.get("role") == "user")
        assert out == "Wrote the package to output/submission.zip.", out
        st = json.loads(open(os.path.join(serve.STATE_DIR, "hardchecks.json")).read())
        assert st["pass"] is True and st["round"] == 1
      asyncio.run(part_b())

      # ---- full run(): verify_fails >= 2 turns convergence on; the
      #      convergence round budget ends the run via finish()
      serve.HC_CONVERGE_MAX_ROUNDS = 2
      tmp2 = _hc_env(tempfile.mkdtemp(prefix="ple_hc_run2_"))
      serve.STATE_DIR = os.path.join(tmp2, "ple_state")
      build_small_zip(os.path.join(tmp2, "output", "submission.zip"), good=True)

      async def part_c():
        sess2 = FakeSession(tmp2, SMALL_INST, seconds=3600)
        ag = serve.Agent(sess2)
        state = {"n": 0, "finish": 0}

        async def fake_complete(self, tool_choice="auto", reserve=None, head=None):
          if tool_choice == "none":
            state["finish"] += 1
            return make_reply("Final summary text.")
          state["n"] += 1
          self.prompt_tokens = 100
          self.total_tokens += 100
          if state["n"] == 1:
            self.verify_fails = 2   # what two verifier FAILs leave behind
          return make_reply(calls=[("bash", {"command": "true"})])

        orig = serve.Agent.complete
        serve.Agent.complete = fake_complete
        try:
          out = await ag.run()
        finally:
          serve.Agent.complete = orig
        assert ag.convergence is True
        assert ag.conv_rounds == 2, ag.conv_rounds
        assert out == "Final summary text.", out
        assert any("Convergence mode is on" in (m.get("content") or "")
                   for m in ag.messages if m.get("role") == "user")
        assert any("convergence ON" in l for l in sess2.logs), sess2.logs
        assert state["finish"] == 1
        st = json.loads(open(os.path.join(serve.STATE_DIR, "hardchecks.json")).read())
        assert st["convergence"] is True and st["conv_rounds"] == 2
      asyncio.run(part_c())
    finally:
      (serve.HC_ROUNDS, serve.HC_MIN_SECONDS, serve.STATE_DIR, serve.HARDCHECK_ENABLED,
       serve.HC_CONVERGE_MAX_ROUNDS, serve.VERIFY_ROUNDS, serve.LEDGER_ENABLED,
       serve.AUDIT_ROUNDS) = old
    print("  group 8 convergence & M7 ok")


# ---------------------------------------------------------------------------
# Group 8b: hard caps -> convergence (never deferred)
# ---------------------------------------------------------------------------

def test_hard_cap_convergence():
    old = (serve.HC_ROUNDS, serve.HC_MIN_SECONDS, serve.STATE_DIR,
           serve.HARDCHECK_ENABLED, serve.HC_CONVERGE_MAX_ROUNDS,
           serve.VERIFY_ROUNDS, serve.LEDGER_ENABLED, serve.AUDIT_ROUNDS)
    try:
      assert serve.HC_HARD_PROMPT_TOKENS == 12_000_000
      assert serve.HC_HARD_COST_USD == 45.0
      assert serve.HC_BUDGET_DEFER_AUDIT is True
      serve.HARDCHECK_ENABLED = True
      serve.HC_ROUNDS = 2
      serve.HC_MIN_SECONDS = 240
      serve.AUDIT_ROUNDS = 0
      serve.VERIFY_ROUNDS = 0
      serve.LEDGER_ENABLED = False
      tmp = _hc_env(tempfile.mkdtemp(prefix="ple_hc_hardcap_"))
      serve.STATE_DIR = os.path.join(tmp, "ple_state")
      sess = FakeSession(tmp, SMALL_INST, seconds=3600)

      # ---- unit: prompt hard cap fires with no audit call (not deferred)
      ag = serve.Agent(sess)
      ag.rubric_layer = True  # rubric task: soft prompt trigger defers for first audit
      assert ag.audit_calls == 0 and ag.audit_pass is False
      ag.cum_prompt_tokens = serve.HC_HARD_PROMPT_TOKENS - 1
      ag.cum_completion_tokens = 0
      # below the hard cap the soft 2.5M prompt trigger is still deferred
      assert ag.hc_budget_reason() == ""
      assert "hard cap" not in ag.hc_budget_deferred_reason()
      assert "prompt tokens" in ag.hc_budget_deferred_reason()
      ag.cum_prompt_tokens = serve.HC_HARD_PROMPT_TOKENS
      r = ag.hc_budget_reason()
      assert r == "hard cap prompt tokens 12000000 >= 12000000", r
      assert ag.hc_budget_deferred_reason() == ""
      assert ag._hc_budget_raw_reason() == r
      # ---- unit: cost hard cap at exactly $45 (10M prompt + 1M completion)
      ag.cum_prompt_tokens = 10_000_000
      ag.cum_completion_tokens = 1_000_000
      assert ag.hc_est_cost_usd() == 45.0, ag.hc_est_cost_usd()
      r = ag.hc_budget_reason()
      assert r == "hard cap cost $45.00 >= $45", r
      assert ag.hc_budget_deferred_reason() == ""
      assert "hard cap" in ag._hc_budget_raw_reason()
      # just below: 10M prompt + 999,999 completion = $44.999985 -> not hard
      ag.cum_completion_tokens = 999_999
      assert ag.hc_est_cost_usd() < 45.0
      assert "hard cap" not in ag._hc_budget_raw_reason()
      assert "hard cap" not in ag.hc_budget_deferred_reason()
      assert "prompt tokens" in ag.hc_budget_deferred_reason()  # soft, deferred
      # prompt hard cap wins when both are crossed
      ag.cum_prompt_tokens = serve.HC_HARD_PROMPT_TOKENS
      ag.cum_completion_tokens = 2_000_000
      assert ag.hc_budget_reason().startswith("hard cap prompt tokens"), (
          ag.hc_budget_reason())
      # cost formula: 3 $/M prompt + 15 $/M completion
      ag.cum_prompt_tokens = 2_000_000
      ag.cum_completion_tokens = 400_000
      assert abs(ag.hc_est_cost_usd() - 12.0) < 1e-9, ag.hc_est_cost_usd()
      ag.cum_prompt_tokens = 0
      ag.cum_completion_tokens = 0
      assert "hard cap" not in ag.hc_budget_reason()
      assert "hard cap" not in ag._hc_budget_raw_reason()

      # ---- full run: 12M prompt crossed before first audit -> convergence
      # turns on via the hard cap (no deferral line), one conv round -> wrap up
      serve.HC_CONVERGE_MAX_ROUNDS = 1
      build_small_zip(os.path.join(tmp, "output", "submission.zip"), good=True)
      sess2 = FakeSession(tmp, SMALL_INST, seconds=3600)
      ag2 = serve.Agent(sess2)
      state = {"n": 0, "finish": 0}

      async def fake_complete(self, tool_choice="auto", reserve=None, head=None):
        if tool_choice == "none":
          state["finish"] += 1
          return make_reply("Final summary text.")
        state["n"] += 1
        if state["n"] == 1:
          self.cum_prompt_tokens = serve.HC_HARD_PROMPT_TOKENS
          self.prompt_tokens = 100
          self.total_tokens += 100
        return make_reply(calls=[("bash", {"command": "true"})])

      orig = serve.Agent.complete
      serve.Agent.complete = fake_complete
      try:
        out = asyncio.run(ag2.run())
      finally:
        serve.Agent.complete = orig
      assert out == "Final summary text.", out
      assert ag2.convergence is True
      conv_lines = [l for l in sess2.logs if "convergence ON" in l]
      assert conv_lines == [
          "v4 hc: convergence ON (hard cap prompt tokens 12000000 >= 12000000)"
      ], conv_lines
      assert not any("budget convergence deferred" in l for l in sess2.logs), (
          sess2.logs)
      st = json.loads(open(os.path.join(serve.STATE_DIR, "hardchecks.json")).read())
      assert st["convergence"] is True, st
      cev = [e for e in st.get("log", []) if e.get("event") == "convergence"]
      assert cev and "hard cap prompt tokens" in cev[-1]["reason"], cev
      assert state["finish"] == 1
    finally:
      (serve.HC_ROUNDS, serve.HC_MIN_SECONDS, serve.STATE_DIR,
       serve.HARDCHECK_ENABLED, serve.HC_CONVERGE_MAX_ROUNDS,
       serve.VERIFY_ROUNDS, serve.LEDGER_ENABLED, serve.AUDIT_ROUNDS) = old
    print("  group 8b hard-cap convergence ok")


# ---------------------------------------------------------------------------
# Group 8c: hard-cap-aware convergence round cap (HC_HARD_CONVERGE_MAX_ROUNDS)
# ---------------------------------------------------------------------------

def test_hard_converge_cap():
    old = (serve.HC_ROUNDS, serve.HC_MIN_SECONDS, serve.STATE_DIR,
           serve.HARDCHECK_ENABLED, serve.HC_CONVERGE_MAX_ROUNDS,
           serve.HC_HARD_CONVERGE_MAX_ROUNDS, serve.HC_WRAPUP_VERIFY,
           serve.VERIFY_ROUNDS, serve.LEDGER_ENABLED, serve.AUDIT_ROUNDS)
    orig = serve.Agent.complete
    try:
      assert serve.HC_HARD_CONVERGE_MAX_ROUNDS == 10
      serve.HARDCHECK_ENABLED = True
      serve.HC_ROUNDS = 2
      serve.HC_MIN_SECONDS = 240
      serve.HC_CONVERGE_MAX_ROUNDS = 30
      serve.HC_HARD_CONVERGE_MAX_ROUNDS = 10
      serve.HC_WRAPUP_VERIFY = False
      serve.AUDIT_ROUNDS = 0
      serve.VERIFY_ROUNDS = 0
      serve.LEDGER_ENABLED = False

      # ---- 1: prompt hard cap -> cap 10; exactly 10 conv tool rounds, then
      #         wrap_up_gates + save + finish (no 30-round overrun)
      tmp = _hc_env(tempfile.mkdtemp(prefix="ple_hc_cap10_"))
      serve.STATE_DIR = os.path.join(tmp, "ple_state")
      build_small_zip(os.path.join(tmp, "output", "submission.zip"), good=True)
      sess = FakeSession(tmp, SMALL_INST, seconds=3600)
      ag = serve.Agent(sess)
      ag.cum_prompt_tokens = serve.HC_HARD_PROMPT_TOKENS
      state = {"n": 0, "finish": 0}

      async def fake10(self, tool_choice="auto", reserve=None, head=None):
        if tool_choice == "none":
          state["finish"] += 1
          return make_reply("Final summary text.")
        state["n"] += 1
        return make_reply(calls=[("bash", {"command": "true"})])

      serve.Agent.complete = fake10
      out = asyncio.run(ag.run())
      assert out == "Final summary text.", out
      assert ag.convergence and ag.conv_cap == 10, (ag.conv_cap, ag.conv_rounds)
      assert ag.conv_rounds == 10 and state["n"] == 10, (ag.conv_rounds, state)
      assert ag.conv_trigger == "hard_cap_prompt", ag.conv_trigger
      assert state["finish"] == 1, state
      on = [l for l in sess.logs if "convergence ON" in l]
      assert on == [
          "v4 hc: convergence ON (hard cap prompt tokens 12000000 >= 12000000)"
      ], on
      cap_lines = [l for l in sess.logs if "convergence round cap" in l]
      assert cap_lines == [
          "v4 hc: convergence round cap 10 (hard cap prompt tokens 12000000"
          " >= 12000000)"
      ], cap_lines
      assert "[conv] ON (round 10/10)" in ag.state_line(), ag.state_line()
      st = json.loads(open(os.path.join(serve.STATE_DIR, "hardchecks.json")).read())
      assert st["conv_cap"] == 10 and st["conv_trigger"] == "hard_cap_prompt", st
      assert st["conv_rounds"] == 10 and st["convergence"] is True, st

      # ---- 2: soft budget trigger -> unchanged soft cap 30, trigger soft
      tmp_s = _hc_env(tempfile.mkdtemp(prefix="ple_hc_softcap_"))
      serve.STATE_DIR = os.path.join(tmp_s, "ple_state")
      sess_s = FakeSession(tmp_s, SMALL_INST, seconds=3600)
      ag_s = serve.Agent(sess_s)
      ag_s.audit_calls = 1
      ag_s.cum_prompt_tokens = serve.HC_BUDGET_PROMPT_TOKENS
      ag_s.cum_completion_tokens = 0
      soft_reason = ag_s.hc_budget_reason()
      assert soft_reason == "prompt tokens 2500000 >= 2500000", soft_reason
      asyncio.run(ag_s.enter_convergence(soft_reason))
      assert ag_s.conv_cap == 30 and ag_s.conv_trigger == "soft", (
          ag_s.conv_cap, ag_s.conv_trigger)
      assert ag_s.conv_hard_trigger == "", ag_s.conv_hard_trigger
      assert "[conv] ON (round 0/30)" in ag_s.state_line(), ag_s.state_line()
      assert not any("convergence round cap" in l for l in sess_s.logs), (
          sess_s.logs)

      # ---- 3: cost hard cap -> cap 0; zero further worker calls; wrap up
      tmp_c = _hc_env(tempfile.mkdtemp(prefix="ple_hc_cap0_"))
      serve.STATE_DIR = os.path.join(tmp_c, "ple_state")
      build_small_zip(os.path.join(tmp_c, "output", "submission.zip"), good=True)
      sess_c = FakeSession(tmp_c, SMALL_INST, seconds=3600)
      ag_c = serve.Agent(sess_c)
      ag_c.cum_prompt_tokens = 10_000_000
      ag_c.cum_completion_tokens = 1_000_000
      assert ag_c.hc_est_cost_usd() == 45.0
      state_c = {"n": 0, "finish": 0}

      async def fake0(self, tool_choice="auto", reserve=None, head=None):
        if tool_choice == "none":
          state_c["finish"] += 1
          return make_reply("Final summary text.")
        state_c["n"] += 1
        return make_reply(calls=[("bash", {"command": "true"})])

      serve.Agent.complete = fake0
      out_c = asyncio.run(ag_c.run())
      assert out_c == "Final summary text.", out_c
      assert state_c["n"] == 0 and state_c["finish"] == 1, state_c
      assert ag_c.convergence is True and ag_c.conv_cap == 0, ag_c.conv_cap
      assert ag_c.conv_rounds == 0 and ag_c.conv_trigger == "hard_cap_cost"
      assert ag_c.hc_est_cost_usd() == 45.0
      on_c = [l for l in sess_c.logs if "convergence ON" in l]
      assert on_c == ["v4 hc: convergence ON (hard cap cost $45.00 >= $45)"], on_c
      cap_c = [l for l in sess_c.logs if "convergence round cap" in l]
      assert cap_c == [
          "v4 hc: convergence round cap 0 (hard cap cost $45.00 >= $45)"
      ], cap_c
      st_c = json.loads(open(os.path.join(serve.STATE_DIR, "hardchecks.json")).read())
      assert st_c["conv_cap"] == 0 and st_c["conv_trigger"] == "hard_cap_cost", st_c

      # ---- 4: soft convergence crossing prompt hard cap mid-way -> guard
      #         immediately wraps up and finishes (1 worker call, not 30)
      tmp_g = _hc_env(tempfile.mkdtemp(prefix="ple_hc_guard_"))
      serve.STATE_DIR = os.path.join(tmp_g, "ple_state")
      build_small_zip(os.path.join(tmp_g, "output", "submission.zip"), good=True)
      sess_g = FakeSession(tmp_g, SMALL_INST, seconds=3600)
      ag_g = serve.Agent(sess_g)
      ag_g.audit_calls = 1
      ag_g.cum_prompt_tokens = serve.HC_BUDGET_PROMPT_TOKENS
      ag_g.cum_completion_tokens = 0
      state_g = {"n": 0, "finish": 0}

      async def fake_guard(self, tool_choice="auto", reserve=None, head=None):
        if tool_choice == "none":
          state_g["finish"] += 1
          return make_reply("Final summary text.")
        state_g["n"] += 1
        self.cum_prompt_tokens = serve.HC_HARD_PROMPT_TOKENS
        return make_reply(calls=[("bash", {"command": "true"})])

      serve.Agent.complete = fake_guard
      out_g = asyncio.run(ag_g.run())
      assert out_g == "Final summary text.", out_g
      assert state_g["n"] == 1 and state_g["finish"] == 1, state_g
      assert ag_g.conv_cap == 30 and ag_g.conv_rounds == 1, (
          ag_g.conv_cap, ag_g.conv_rounds)
      guard = [l for l in sess_g.logs if "hard cap reached in convergence" in l]
      assert guard == [
          "v4 hc: hard cap reached in convergence (hard cap prompt tokens"
          " 12000000 >= 12000000); wrapping up"
      ], guard
      assert any("v4 hc: convergence ON (prompt tokens 2500000 >= 2500000)" == l
                 for l in sess_g.logs), sess_g.logs

      # ---- 5: prompt-hard-cap convergence crossing nominal cost cap -> guard
      #         (reuses hc_est_cost_usd; stops early instead of running 10)
      tmp_p = _hc_env(tempfile.mkdtemp(prefix="ple_hc_pcost_"))
      serve.STATE_DIR = os.path.join(tmp_p, "ple_state")
      build_small_zip(os.path.join(tmp_p, "output", "submission.zip"), good=True)
      sess_p = FakeSession(tmp_p, SMALL_INST, seconds=3600)
      ag_p = serve.Agent(sess_p)
      ag_p.cum_prompt_tokens = serve.HC_HARD_PROMPT_TOKENS
      ag_p.cum_completion_tokens = 0
      state_p = {"n": 0, "finish": 0}

      async def fake_pcost(self, tool_choice="auto", reserve=None, head=None):
        if tool_choice == "none":
          state_p["finish"] += 1
          return make_reply("Final summary text.")
        state_p["n"] += 1
        self.cum_completion_tokens = 600_000  # $36 prompt + $9 completion = $45
        return make_reply(calls=[("bash", {"command": "true"})])

      serve.Agent.complete = fake_pcost
      out_p = asyncio.run(ag_p.run())
      assert out_p == "Final summary text.", out_p
      assert state_p["n"] == 1 and state_p["finish"] == 1, state_p
      assert ag_p.conv_cap == 10 and ag_p.conv_rounds == 1, (
          ag_p.conv_cap, ag_p.conv_rounds)
      assert ag_p.hc_est_cost_usd() == 45.0
      guard_p = [l for l in sess_p.logs if "hard cap reached in convergence" in l]
      assert guard_p == [
          "v4 hc: hard cap reached in convergence (hard cap cost $45.00 >= $45);"
          " wrapping up"
      ], guard_p

      # ---- 6: HC_HARD_CONVERGE_MAX_ROUNDS=0 -> immediate wrap-up on prompt cap
      serve.HC_HARD_CONVERGE_MAX_ROUNDS = 0
      tmp_z = _hc_env(tempfile.mkdtemp(prefix="ple_hc_capz_"))
      serve.STATE_DIR = os.path.join(tmp_z, "ple_state")
      build_small_zip(os.path.join(tmp_z, "output", "submission.zip"), good=True)
      sess_z = FakeSession(tmp_z, SMALL_INST, seconds=3600)
      ag_z = serve.Agent(sess_z)
      ag_z.cum_prompt_tokens = serve.HC_HARD_PROMPT_TOKENS
      state_z = {"n": 0, "finish": 0}

      async def fakez(self, tool_choice="auto", reserve=None, head=None):
        if tool_choice == "none":
          state_z["finish"] += 1
          return make_reply("Final summary text.")
        state_z["n"] += 1
        return make_reply(calls=[("bash", {"command": "true"})])

      serve.Agent.complete = fakez
      out_z = asyncio.run(ag_z.run())
      assert out_z == "Final summary text.", out_z
      assert state_z["n"] == 0 and state_z["finish"] == 1, state_z
      assert ag_z.conv_cap == 0 and ag_z.conv_rounds == 0
      assert ag_z.conv_trigger == "hard_cap_prompt", ag_z.conv_trigger
      cap_z = [l for l in sess_z.logs if "convergence round cap" in l]
      assert cap_z == [
          "v4 hc: convergence round cap 0 (hard cap prompt tokens 12000000"
          " >= 12000000)"
      ], cap_z
    finally:
      serve.Agent.complete = orig
      (serve.HC_ROUNDS, serve.HC_MIN_SECONDS, serve.STATE_DIR,
       serve.HARDCHECK_ENABLED, serve.HC_CONVERGE_MAX_ROUNDS,
       serve.HC_HARD_CONVERGE_MAX_ROUNDS, serve.HC_WRAPUP_VERIFY,
       serve.VERIFY_ROUNDS, serve.LEDGER_ENABLED, serve.AUDIT_ROUNDS) = old
    print("  group 8c hard-cap convergence round cap ok")


# ---------------------------------------------------------------------------
# Group 9: M3 - state-only direct answers are warnings, and a hard defect
# bounces only while the deliverable text keeps moving
# ---------------------------------------------------------------------------

def test_m3_da_only_warning_and_unchanged_text():
    old = (serve.HC_ROUNDS, serve.HC_MIN_SECONDS, serve.STATE_DIR,
           serve.HARDCHECK_ENABLED)
    try:
      serve.HARDCHECK_ENABLED = True
      serve.HC_ROUNDS = 2
      serve.HC_MIN_SECONDS = 240
      items = [
          {"id": "A1", "kind": "conflict",
           "text": "Table 4-1 gives 115 mph, Section 4.2 gives 120 mph",
           "check": "", "hint": ""},
          {"id": "A2", "kind": "disposition",
           "text": "Recommend approving the alternate deck detail",
           "check": "", "hint": ""},
      ]
      memo_bad = "# Memo\nWe adopt 120 mph.\n"
      memo_gov = (
          "# Memo\nThe latest revision governs the 115 vs 120 mph conflict"
          " between Table 4-1 and Section 4.2, so 120 mph is adopted.\n"
      )
      memo_good = (
          "# Memo\nTable 4-1 (115 mph) and Section 4.2 (120 mph) conflict; the "
          "2026 as-built survey governs, so 120 mph is adopted. We approve the "
          "alternate deck detail per Section 5.4.2; this conclusion would "
          "change if the revised calcs show 115 mph.\n"
      )
      da_good = (
          "# Direct answers\n"
          "A1: The latest as-built survey governs the 115 vs 120 mph conflict;"
          " 120 mph is adopted. | Basis: Section 4.2 | Confidence: high\n"
          "A2: Approve the alternate deck detail per Section 5.4.2; this"
          " conclusion would change if the revised calcs show 115 mph."
          " | Basis: Section 5.4.2 | Confidence: high\n"
      )
      da_partial = (
          "# Direct answers\n"
          "A1: The latest as-built survey governs the 115 vs 120 mph conflict;"
          " 120 mph is adopted. | Basis: Section 4.2 | Confidence: high\n"
          "A2: Approve the alternate deck detail per Section 5.4.2."
          " | Basis: Section 5.4.2 | Confidence: high\n"
      )
      # sanity of the pure checker on the fixtures
      assert serve.conflict_discipline_check(memo_good, items) == []
      d_bad = serve.conflict_discipline_check(memo_bad, items)
      codes = [x.split(":", 1)[0] for x in d_bad]
      assert codes == ["CF_NO_GOVERNING", "DP_NO_BASIS"], codes
      assert serve.conflict_discipline_check(da_good, items) == []
      d_part = serve.conflict_discipline_check(da_partial, items)
      assert [x.split(":", 1)[0] for x in d_part] == ["DP_NO_CHANGE"], d_part

      # ---- A: deliverable lacks everything, DA_GOOD only in the state ---
      # file -> state-only warnings, no bounce, verifier takes over
      tmp = _hc_env(tempfile.mkdtemp(prefix="ple_hc_m3a_"))
      serve.STATE_DIR = os.path.join(tmp, "ple_state")
      memo = os.path.join(tmp, "output", "memo.md")
      da_path = os.path.join(serve.STATE_DIR, serve.DA_FILE)
      inst = (
          f"Write a verification memo to `{memo}`. Decide whether the "
          "alternate deck detail should be approved."
      )
      with open(memo, "w") as f:
        f.write(memo_bad)
      with open(da_path, "w") as f:
        f.write(da_good)
      sess = FakeSession(tmp, inst, seconds=3600)

      async def case_a():
        ag = serve.Agent(sess)
        ag.ledger = {"items": items}
        return ag, await ag.hc_gate()

      ag, r = asyncio.run(case_a())
      assert r == "pass", r
      assert ag.hc_round == 0 and ag.hc_pass is False
      assert not (ag.bits & serve.BIT_HC)
      assert ag.messages == [], "a warning must not append a patch prompt"
      logs = "\n".join(sess.logs)
      assert "v4 hc M3 conflict: items=['A1', 'A2'] defects=0 warnings=2" in logs, logs[-1200:]
      assert "v4 hc M3 warning: state-only: CF_NO_GOVERNING" in logs, logs[-1200:]
      assert "v4 hc M3 warning: state-only: DP_NO_BASIS" in logs, logs[-1200:]
      assert "v4 hc: M3 warning only (2 item(s)); not bouncing" in logs, logs[-1200:]
      assert "v4 hc: bounce" not in logs, logs[-1200:]
      st = json.loads(open(os.path.join(serve.STATE_DIR, "hardchecks.json")).read())
      assert st["log"][-1]["event"] == "warn", st["log"]
      assert st["pass"] is False and st["last"]["codes"] == [], st
      assert len(st["last"]["warnings"]) == 2, st["last"]
      assert asyncio.run(ag.hc_gate()) == "skip"

      # ---- B: no DA text -> hard defects, first bounce; then the worker
      # edits the state DA only -> the deliverable did not move -> warning --
      tmp2 = _hc_env(tempfile.mkdtemp(prefix="ple_hc_m3b_"))
      serve.STATE_DIR = os.path.join(tmp2, "ple_state")
      memo2 = os.path.join(tmp2, "output", "memo.md")
      da2 = os.path.join(serve.STATE_DIR, serve.DA_FILE)
      inst2 = inst.replace(memo, memo2)
      with open(memo2, "w") as f:
        f.write(memo_bad)
      sess2 = FakeSession(tmp2, inst2, seconds=3600)

      async def case_b():
        ag = serve.Agent(sess2)
        ag.ledger = {"items": items}
        r1 = await ag.hc_gate()
        assert r1 == "bounce", r1
        assert ag.hc_round == 1 and not ag.hc_pass
        msg = ag.messages[-1]["content"]
        assert msg.startswith("[harness hard-check] round 1/2"), msg[:80]
        assert "CF_NO_GOVERNING" in msg and "DP_NO_BASIS" in msg, msg[:600]
        # worker touches only /tmp state direct_answers.md (still no
        # "what would change this" clause for A2)
        with open(da2, "w") as f:
          f.write(da_partial)
        r2 = await ag.hc_gate()
        return ag, r2

      ag2, r2 = asyncio.run(case_b())
      assert r2 == "pass", r2
      assert ag2.hc_round == 1 and ag2.hc_pass is False, (ag2.hc_round, ag2.hc_pass)
      assert len(ag2.messages) == 1, "no second patch prompt for an unchanged deliverable"
      logs2 = "\n".join(sess2.logs)
      # the two items the DA file covered are state-only warnings; the one
      # still missing everywhere is an unchanged-text warning -> 3 in total
      assert "v4 hc M3 conflict: items=['A1', 'A2'] defects=0 warnings=3" in logs2, logs2[-1400:]
      assert "v4 hc M3 warning: state-only: DP_NO_BASIS" in logs2, logs2[-1400:]
      assert "v4 hc M3 warning: unchanged-text: DP_NO_CHANGE" in logs2, logs2[-1400:]
      assert "v4 hc: M3 warning only (3 item(s)); not bouncing" in logs2, logs2[-1400:]
      assert "v4 hc: bounce 2/2" not in logs2, logs2[-1400:]

      # ---- C: the deliverable did move -> a second bounce, then residual --
      tmp3 = _hc_env(tempfile.mkdtemp(prefix="ple_hc_m3c_"))
      serve.STATE_DIR = os.path.join(tmp3, "ple_state")
      memo3 = os.path.join(tmp3, "output", "memo.md")
      inst3 = inst.replace(memo, memo3)
      with open(memo3, "w") as f:
        f.write(memo_bad)
      sess3 = FakeSession(tmp3, inst3, seconds=3600)

      async def case_c():
        ag = serve.Agent(sess3)
        ag.ledger = {"items": items}
        r1 = await ag.hc_gate()
        assert r1 == "bounce"
        # the worker edits the memo: A1 (governing) fixed, A2 still has no
        # "what would change this" clause
        with open(memo3, "w") as f:
          f.write(memo_gov)
        r2 = await ag.hc_gate()
        assert r2 == "bounce", r2
        assert ag.hc_round == 2
        msg = ag.messages[-1]["content"]
        assert msg.startswith("[harness hard-check] round 2/2"), msg[:80]
        assert "DP_NO_CHANGE" in msg, msg[:600]
        # rounds are spent: a further edit is a residual, not a bounce
        with open(memo3, "w") as f:
          f.write(memo_gov + "\nAlso approve the alternate deck detail.\n")
        r3 = await ag.hc_gate()
        return ag, r3

      ag3, r3 = asyncio.run(case_c())
      assert r3 == "pass", r3
      assert ag3.hc_round == 2 and ag3.hc_pass is False
      logs3 = "\n".join(sess3.logs)
      assert "rounds used up with 1 residual defect(s): DP_NO_CHANGE" in logs3, logs3[-1200:]
      st3 = json.loads(open(os.path.join(serve.STATE_DIR, "hardchecks.json")).read())
      assert st3["log"][-1]["event"] == "residual", st3["log"]

      # ---- D: a good deliverable still passes normally ------------------
      tmp4 = _hc_env(tempfile.mkdtemp(prefix="ple_hc_m3d_"))
      serve.STATE_DIR = os.path.join(tmp4, "ple_state")
      memo4 = os.path.join(tmp4, "output", "memo.md")
      inst4 = inst.replace(memo, memo4)
      with open(memo4, "w") as f:
        f.write(memo_good)
      sess4 = FakeSession(tmp4, inst4, seconds=3600)

      async def case_d():
        ag = serve.Agent(sess4)
        ag.ledger = {"items": items}
        return ag, await ag.hc_gate()

      ag4, r4 = asyncio.run(case_d())
      assert r4 == "pass", r4
      assert ag4.hc_pass is True and (ag4.bits & serve.BIT_HC)
      assert "v4 hc: PASS (round 0/2)" in "\n".join(sess4.logs), sess4.logs[-5:]
      assert "warning" not in "\n".join(sess4.logs), sess4.logs[-5:]
    finally:
      (serve.HC_ROUNDS, serve.HC_MIN_SECONDS, serve.STATE_DIR,
       serve.HARDCHECK_ENABLED) = old
    print("  group 9 M3 state-only / unchanged-text warning ok")


TESTS = [
    ("parse_contract_spec", test_parse_contract),
    ("parse_contract_spec_single_file", test_parse_contract_single_file),
    ("parse_contract_spec_table_deliverables", test_parse_contract_table_deliverables),
    ("validate_contract", test_validate_contract),
    ("probe_script", test_probe_script),
    ("register_analysis", test_register_analysis),
    ("register_resolution_rev_and_doc_flags",
     test_register_resolution_rev_and_doc_flags),
    ("truth_validation", test_truth_validation),
    ("conflict_discipline", test_conflict_discipline),
    ("hc_gate_round_controller", test_hc_gate_round_controller),
    ("convergence_and_m7", test_convergence_and_m7),
    ("hard_cap_convergence", test_hard_cap_convergence),
    ("hard_converge_cap", test_hard_converge_cap),
    ("m3_da_only_warning_and_unchanged_text",
     test_m3_da_only_warning_and_unchanged_text),
]

if __name__ == "__main__":
    failed = 0
    for name, fn in TESTS:
      print(f"test_{name}")
      try:
        fn()
      except AssertionError as exc:
        failed += 1
        import traceback
        traceback.print_exc()
        print(f"  FAIL {name}: {exc}")
    if failed:
      print(f"{failed} group(s) FAILED")
      sys.exit(1)
    print("all v4 hard-check tests passed")