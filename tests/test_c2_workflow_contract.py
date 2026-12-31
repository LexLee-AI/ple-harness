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


def test_workflow_injects_c2_arm_cfec_env_explicitly():
    t = _text()
    for key in ("CFEC_ENABLED", "CFEC_EVIDENCE_ENABLED", "CFEC_BUDGET_ENABLED",
                "CFEC_STATE_ARTIFACTS_ENABLED", "CFEC_PROMPT_DIET_ENABLED",
                "CFEC_IFC_FINAL_ENABLED", "CFEC_SKELETON_ENABLED",
                "CFEC_FINAL_REVALIDATION"):
        assert key + "=1" in t and key + "=0" in t, key
    for kv in ("CFEC_BUDGET_COMPLETE_PROMPT=2000000", "CFEC_BUDGET_REPAIR_PROMPT=5000000",
               "CFEC_BUDGET_HARD_PROMPT=10000000", "CFEC_BUDGET_HARD_NOMINAL=30",
               "CFEC_BUDGET_PROMPT_USD_PER_MTOK=3",
               "CFEC_BUDGET_COMPLETION_USD_PER_MTOK=15"):
        assert kv in t, kv
    assert "CFEC_EVIDENCE_TRACE=advisory" in t
    assert "CFEC_IFC_EXPRESS=0" in t
    assert "INPUT_C2_STATE_ARM: ${{ inputs.c2_state_arm }}" in t
    assert "case \"${INPUT_C2_STATE_ARM:-off}\"" in t


def test_workflow_pins_prompt_diet_numeric_knobs():
    t = _text()
    for kv in ("CFEC_PROMPT_COMPACT_AT_TOKENS=45000",
               "CFEC_PROMPT_KEEP_RECENT=6",
               "CFEC_PROMPT_LARGE_OUTPUT_CHARS=4096",
               "CFEC_PROMPT_AUX_ROUND_CAP=8",
               "CFEC_PROMPT_REASONING_KEEP_TURNS=2"):
        assert kv in t, kv
    # numeric knobs belong to the ON arm block only (before OFF=0)
    assert t.index("CFEC_PROMPT_COMPACT_AT_TOKENS=45000") < t.index(
        "CFEC_PROMPT_DIET_ENABLED=0")
