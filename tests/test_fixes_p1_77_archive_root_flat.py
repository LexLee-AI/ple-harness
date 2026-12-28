"""P1-77: archive deliverables must sit at the ZIP root when the contract names no subdirectory.

Real failure (heat-rejection-life-cycle-cost, 2026-12-28 canary 52245270864):
the model wrote all files under CT_SCHEDULE/ and CT_CALC/ inside submission.zip.
The probe indexes archive members by basename, so M6 saw the DXF/XLSX content and
missed that the grader (which reads exact root names) would report
"missing CT_SCHEDULE dxf or CT_CALC xlsx".  validate_contract must flag nested
archive members and the fatal-bounce code table must include the defect so the
existing convergence repair loop can ask the model to rebuild the ZIP flat.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import serve  # noqa: E402


def _snapshot(members, *, loose=True):
    files = {
        "submission.zip": {
            "base": "submission.zip", "from": "loose:/output/submission.zip",
            "size": 87069, "ext": ".zip", "zip_ok": True, "members": list(members),
        }
    }
    if loose:
        for m in members:
            base = m.rsplit("/", 1)[-1].lower()
            files[base] = {"base": base, "from": "archive:submission.zip",
                           "size": 1000, "error": ""}
    return {"files": files}


def _heat_spec():
    return {
        "archive": "submission.zip",
        "dirs": [],
        "files": [
            {"name": "CT_SCHEDULE_P.dxf", "role": "drawing"},
            {"name": "CT_CALC_P.xlsx", "role": "workbook"},
            {"name": "constraint_register.csv", "role": "register"},
            {"name": "design_basis.md", "role": "memo"},
        ],
    }


def test_heat_nested_archive_gets_archive_nested_defects():
    nested = [
        "CT_SCHEDULE/CT_SCHEDULE_CUP.dxf",
        "CT_SCHEDULE/CT_SCHEDULE_ANNEX.dxf",
        "CT_SCHEDULE/CT_SCHEDULE_LAB.dxf",
        "CT_CALC/CT_CALC_CUP.xlsx",
        "CT_CALC/CT_CALC_ANNEX.xlsx",
        "CT_CALC/CT_CALC_LAB.xlsx",
        "constraint_register.csv",
        "design_basis.md",
    ]
    defects = serve.validate_contract(_heat_spec(), _snapshot(nested))
    got = [d for d in defects if d.startswith("C_ARCHIVE_NESTED:")]
    assert len(got) == 6, defects
    for nm in ("CT_SCHEDULE_CUP.dxf", "CT_CALC_LAB.xlsx"):
        assert any(nm in d and "必须位于 ZIP 根目录" in d for d in got), (nm, got)
    assert not any(d.startswith("C_MISSING_FILE:") for d in defects), defects


def test_heat_flat_root_archive_has_no_path_defects():
    flat = [
        "CT_SCHEDULE_CUP.dxf", "CT_SCHEDULE_ANNEX.dxf", "CT_SCHEDULE_LAB.dxf",
        "CT_CALC_CUP.xlsx", "CT_CALC_ANNEX.xlsx", "CT_CALC_LAB.xlsx",
        "constraint_register.csv", "design_basis.md",
    ]
    defects = serve.validate_contract(_heat_spec(), _snapshot(flat))
    assert not any(d.startswith(("C_ARCHIVE_NESTED:", "C_MISSING_FILE:"))
                   for d in defects), defects


def test_case_mismatch_at_root_is_flagged():
    almost = [
        "ct_schedule_cup.dxf", "ct_schedule_annex.dxf", "ct_schedule_lab.dxf",
        "CT_CALC_CUP.xlsx", "CT_CALC_ANNEX.xlsx", "CT_CALC_LAB.xlsx",
        "constraint_register.csv", "design_basis.md",
    ]
    defects = serve.validate_contract(_heat_spec(), _snapshot(almost))
    got = [d for d in defects if d.startswith("C_ARCHIVE_NESTED:")]
    assert len(got) == 3, defects
    assert all("大小写/路径不符" in d for d in got), got


def test_file_only_outside_zip_is_flagged():
    files = {
        "submission.zip": {
            "base": "submission.zip", "size": 100, "zip_ok": True,
            "members": ["constraint_register.csv", "design_basis.md"],
        },
        "ct_schedule_cup.dxf": {"base": "ct_schedule_cup.dxf", "size": 1000},
    }
    defects = serve.validate_contract(_heat_spec(), files_snapshot := {"files": files})
    assert any(d.startswith("C_ARCHIVE_NESTED:") and "CT_SCHEDULE_CUP.dxf" in d
               for d in defects), defects
    assert files_snapshot


def test_archive_with_required_subdir_is_not_forced_flat():
    spec = {"archive": "submission.zip", "dirs": ["specs/"], "files": []}
    snap = {"files": {"submission.zip": {
        "size": 1234, "zip_ok": True,
        "members": ["specs/26 05 73.docx", "specs/26 20 00.docx"],
    }}}
    defects = serve.validate_contract(spec, snap)
    assert not any(d.startswith("C_ARCHIVE_NESTED:") for d in defects), defects


def test_archive_path_defects_are_fatal_codes():
    for code in ("C_ARCHIVE_NESTED", "C_MISSING_FILE", "C_WRONG_PATH"):
        assert code in serve.HC_FATAL_CODES, code


if __name__ == "__main__":
    test_heat_nested_archive_gets_archive_nested_defects()
    test_heat_flat_root_archive_has_no_path_defects()
    test_case_mismatch_at_root_is_flagged()
    test_file_only_outside_zip_is_flagged()
    test_archive_with_required_subdir_is_not_forced_flat()
    test_archive_path_defects_are_fatal_codes()
    print("P1-77 archive root-flat tests OK")