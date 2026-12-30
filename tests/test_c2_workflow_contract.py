"""C2 B2-1/B2-2 workflow contract: all shards, arm, required uploads."""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WF = os.path.join(ROOT, ".github", "workflows", "ple-kit.yml")


def _text():
    return open(WF, encoding="utf-8").read()


def test_workflow_has_arm_input_and_passes_it():
    t = _text()
    assert "c2_state_arm:" in t
    assert "--arm" in t
    assert "${{ inputs.c2_state_arm" in t or "${{ github.event.inputs.c2_state_arm" in t


def test_state_extract_and_ledger_not_shard_zero_only():
    t = _text()
    for needle in ("c2_state_log_extract.py", "c2_defect_ledger.py"):
        assert needle in t
    assert "matrix.shard == 0" not in t
    assert "matrix.shard == '0'" not in t


def test_uploads_are_required_not_ignored():
    t = _text()
    state = t.split("Upload C2 CFEC state", 1)[1].split("Upload C2 30-defect ledger", 1)[0]
    ledger = t.split("Upload C2 30-defect ledger", 1)[1].split("Upload ", 1)[0]
    assert "if-no-files-found: error" in state
    assert "if-no-files-found: error" in ledger
    assert "if-no-files-found: ignore" not in state
    assert "if-no-files-found: ignore" not in ledger


def test_state_upload_includes_hidden_ple_state_and_pins_openpyxl():
    t = _text()
    state = t.split("Upload C2 CFEC state", 1)[1].split("Upload C2 30-defect ledger", 1)[0]
    assert "include-hidden-files: true" in state
    assert "openpyxl==3.1.5" in t
    assert "openpyxl " not in t.replace("openpyxl==3.1.5", "")
