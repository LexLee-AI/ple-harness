"""P1-59: enforce zip directory layout explicitly required by the deliverable contract."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import serve  # noqa: E402


def test_parse_contract_spec_records_archive_subdir():
    inst = (
        "## What to deliver\n\n"
        "`output/submission.zip` containing:\n\n"
        "1. `specs/`: one `.docx` per Division 26 section this task order delivers.\n"
        "2. `design_basis.xlsx`: the electrical design basis workbook.\n"
    )
    sp = serve.parse_contract_spec(inst)
    assert sp["archive"] == "submission.zip", sp
    assert sp["dirs"] == ["specs/"], sp


def test_validate_contract_flags_docx_in_zip_root_when_specs_dir_required():
    spec = {"archive": "submission.zip", "dirs": ["specs/"], "files": []}
    snap = {"files": {"submission.zip": {
        "size": 1234, "zip_ok": True,
        "members": ["26 05 73.docx", "26 20 00.docx", "design_basis.xlsx"],
    }}}
    defects = serve.validate_contract(spec, snap)
    assert any(d.startswith("C_WRONG_PATH:") and "specs/" in d for d in defects), defects


def test_validate_contract_accepts_specs_dir_layout():
    spec = {"archive": "submission.zip", "dirs": ["specs/"], "files": []}
    snap = {"files": {"submission.zip": {
        "size": 1234, "zip_ok": True,
        "members": ["specs/26 05 73.docx", "specs/26 20 00.docx", "design_basis.xlsx"],
    }}}
    defects = serve.validate_contract(spec, snap)
    assert not any(d.startswith("C_WRONG_PATH:") for d in defects), defects


if __name__ == "__main__":
    test_parse_contract_spec_records_archive_subdir()
    test_validate_contract_flags_docx_in_zip_root_when_specs_dir_required()
    test_validate_contract_accepts_specs_dir_layout()
    print("P1-59 archive dir contract tests OK")