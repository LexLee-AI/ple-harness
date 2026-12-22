"""P0-1 tests: M6 contract parsing coverage (numbered prose scripts,
'zip containing ...' sentences, fenced sheet column blocks, sheet-name lists)."""
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import serve  # noqa: E402


def test_prose_script_without_backticks():
    inst = (
        "Expected output\n\n"
        "One self-contained Python script at output/solution.py that builds the "
        "model with ifcopenshell and writes one IFC4 file to sys.argv[1] "
        "(default output/model.ifc). The script must run headless in 300 s, "
        "deterministically, with no network. Use ifcopenshell==0.8.4.\n"
    )
    sp = serve.parse_contract_spec(inst)
    assert sp["archive"] is None
    assert [f["name"] for f in sp["files"]] == ["solution.py"], sp
    f = sp["files"][0]
    assert f["role"] == "script"
    assert f["runtime_sec"] == 300
    assert f["argv_output"] is True
    assert f["default_output"] == "model.ifc"
    assert "ifcopenshell==0.8.4" in f["deps"]


def test_zip_containing_sentence_fallback():
    inst = (
        "## What to deliver\n\n"
        "A study package for all seven circuits.\n\n"
        "## Deliverable format\n\n"
        "Write `output/submission.zip` containing `conveyance_study.xlsx` and "
        "the report at the zip root. Use the sheet names of the template.\n"
    )
    sp = serve.parse_contract_spec(inst)
    assert sp["archive"] == "submission.zip", sp
    assert [(f["name"], f["role"]) for f in sp["files"]] == [("conveyance_study.xlsx", "workbook")], sp["files"]


def test_fenced_sheet_columns():
    inst = (
        "## Deliverables\n\n"
        "### 3. `calc_book.xlsx`\n"
        "A workbook with exactly these three sheets.\n\n"
        "Sheet `front_sheet`:\n\n```\nparameter, value, unit, source_document, clause\n```\n\n"
        "one row per parameter.\n\n"
        "Sheet `duct_assignment`:\n\n```\ncircuit, set, duct\n```\n\n"
        "one row per parallel set.\n\n"
        "Sheet `cost_ledger`:\n\n```\nline, quantity, unit, material_usd, labor_usd, amount_usd\n```\n\n"
        "your ledger.\n"
    )
    sp = serve.parse_contract_spec(inst)
    f = [x for x in sp["files"] if x["name"] == "calc_book.xlsx"][0]
    sh = {s["name"]: s["columns"] for s in f["sheets"]}
    assert sh["front_sheet"] == ["parameter", "value", "unit", "source_document", "clause"]
    assert sh["duct_assignment"] == ["circuit", "set", "duct"]
    assert len(sh["cost_ledger"]) == 6


def test_sheet_name_list_only():
    inst = (
        "## Deliverables\n\n"
        "Write these five files, then zip them to `output/submission.zip`:\n\n"
        "| `seismic_calculations.xlsx` | the calculation package |\n"
        "| `constraint_register.xlsx` | the requirements you applied |\n"
        "| `design_basis.md` | the design basis |\n\n"
        "### `seismic_calculations.xlsx`\n\n"
        "Sheets `WEIGHTS`, `BASE_SHEAR`, `DIAPHRAGM_FORCES`, `WALL_FORCES`, "
        "`PARAPET_ANCHORAGE`, `CHORD_FORCES`, covering the effective seismic weight.\n"
    )
    sp = serve.parse_contract_spec(inst)
    f = [x for x in sp["files"] if x["name"] == "seismic_calculations.xlsx"][0]
    assert f["role"] == "workbook"
    names = [s["name"] for s in f["sheets"]]
    assert names == ["WEIGHTS", "BASE_SHEAR", "DIAPHRAGM_FORCES", "WALL_FORCES",
                     "PARAPET_ANCHORAGE", "CHORD_FORCES"], names
    assert all(s["columns"] == [] for s in f["sheets"])
    snap = {"files": {
        "submission.zip": {"size": 4000, "zip_ok": True},
        "seismic_calculations.xlsx": {"size": 5000, "sheets": [
            {"name": "WEIGHTS", "key": "weights", "headers": ["a", "b"], "n_rows": 3},
            {"name": "BASE_SHEAR", "key": "base_shear", "headers": ["a", "b"], "n_rows": 3},
        ]},
    }}
    d = serve.validate_contract({"archive": "submission.zip", "files": [f]}, snap)
    assert any("C_MISSING_SHEET" in x and "DIAPHRAGM_FORCES" in x for x in d), d


def test_synthetic_patterns_against_real_instructions_when_available():
    """Optional replay against the 15 checks dev instructions in sweep logs."""
    roots = glob.glob("/tmp/p01_instr/*.txt")
    if not roots:
        return
    expect = {
        "data-hall-mep-routing-offset": ("solution.py", "script"),
        "data-hall-mep-routing": ("solution.py", "script"),
        "data-center-site-model": ("model.ifc", "ifc"),
        "mv-conveyance-study": ("conveyance_study.xlsx", "workbook"),
        "lv-cable-sizing": ("calc_book.xlsx", "workbook"),
        "seismic-diaphragm-shear": ("seismic_calculations.xlsx", "workbook"),
        "wind-diaphragm-shear": ("lateral_schedule.xlsx", "workbook"),
        "roof-deck-design": ("deck_design.xlsx", "workbook"),
        "heat-rejection-life-cycle-cost": ("CT_CALC_P.xlsx", "workbook"),
    }
    for p in roots:
        t = os.path.basename(p)[:-4]
        if t not in expect:
            continue
        sp = serve.parse_contract_spec(open(p).read())
        names = [(f["name"], f["role"]) for f in sp["files"]]
        assert expect[t] in names, (t, names)
        if t == "wind-diaphragm-shear":
            wb = [f for f in sp["files"] if f["name"] == "lateral_schedule.xlsx"][0]
            assert len(wb["sheets"]) == 9, [s["name"] for s in wb["sheets"]]
        if t == "roof-deck-design":
            wb = [f for f in sp["files"] if f["name"] == "deck_design.xlsx"][0]
            assert len(wb["sheets"]) == 6
        if t == "heat-rejection-life-cycle-cost":
            reg = [f for f in sp["files"] if f["name"] == "constraint_register.csv"][0]
            assert reg["role"] == "register" and reg.get("sheets")
        if t == "lv-cable-sizing":
            cb = [f for f in sp["files"] if f["name"] == "calc_book.xlsx"][0]
            assert len(cb["sheets"]) == 3 and all(s["columns"] for s in cb["sheets"])
        if t == "seismic-diaphragm-shear":
            wb = [f for f in sp["files"] if f["name"] == "seismic_calculations.xlsx"][0]
            assert len(wb["sheets"]) == 6
        if t == "mv-conveyance-study":
            assert sp["archive"] == "submission.zip" and sp["files"]
        if t in ("data-hall-mep-routing-offset", "data-hall-mep-routing"):
            f = [x for x in sp["files"] if x["name"] == "solution.py"][0]
            assert f["runtime_sec"] == 300 and f["argv_output"] is True


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    for fn in fns:
        fn()
        print("PASS", fn.__name__)
    print("%d passed" % len(fns))
