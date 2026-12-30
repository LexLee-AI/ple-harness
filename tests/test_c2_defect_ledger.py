"""C2 B2-2: the standalone 30-defect ledger helper (not serve.py)."""
import importlib.util
import json
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
_spec = importlib.util.spec_from_file_location(
    "c2_defect_ledger", os.path.join(ROOT, "tools", "c2_defect_ledger.py"))
c2led = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(c2led)

_LEDGER = None


def _ledger():
    global _LEDGER
    if _LEDGER is None:
        _LEDGER = c2led.run_ledger("test-commit")
    return _LEDGER


def test_ledger_has_30_rows_with_required_fields():
    led = _ledger()
    assert led["schema_version"] == "c2-defect-ledger/1"
    assert led["total"] == 30
    assert len(led["rows"]) == 30
    ids = [r["defect_id"] for r in led["rows"]]
    assert ids == ["SOL-%02d" % i for i in range(1, 11)] + \
                  ["MEP-%02d" % i for i in range(1, 11)] + \
                  ["WIND-%02d" % i for i in range(1, 11)]
    for row in led["rows"]:
        assert row["expected_code"]
        assert isinstance(row["actual_defects"], list)
        assert len(row["temp_dir_sha256"]) == 64
        assert row["baseline_ok"] is True, (row["defect_id"], row["actual_defects"])
        assert row["code_commit"] == "test-commit"
        assert row["task"] in ("solar-witness-test-package",
                               "data-hall-mep-routing-offset",
                               "wind-diaphragm-shear")
        assert row["category"]
        assert row["injected_field"]
        assert row["injected_value"]
        assert row["validator_stack"]
        assert row["matched_obligation_id"]
        assert row["detected"] == row["matched"]
        assert row["notes"]


def test_ledger_detection_threshold_and_codes():
    led = _ledger()
    assert led["matched"] >= 27
    assert led["pass"] is True
    by_id = {r["defect_id"]: r for r in led["rows"]}
    wind02 = by_id["WIND-02"]["actual_defects"]
    assert any("CFEC_ARCHIVE_ROOT_MISMATCH" in d and "CFEC_ARCHIVE_EXTRA_MEMBER" in d
               for d in wind02), wind02
    assert any("CFEC_TOO_SMALL" in d for d in by_id["MEP-03"]["actual_defects"])
    assert any("E_IFC_UNIT" in d for d in by_id["MEP-10"]["actual_defects"])


def test_write_ledger_atomic_and_readable():
    led = {"schema_version": "c2-defect-ledger/1", "total": 1,
           "matched": 1, "pass": True, "rows": [{"defect_id": "SOL-01"}]}
    with tempfile.TemporaryDirectory() as wd:
        path = c2led.write_ledger(os.path.join(wd, "sub", "ledger.json"), led)
        with open(path, encoding="utf-8") as f:
            assert json.load(f) == led
        assert not os.path.exists(path + ".tmp")


if __name__ == "__main__":
    test_ledger_has_30_rows_with_required_fields()
    test_ledger_detection_threshold_and_codes()
    test_write_ledger_atomic_and_readable()
    print("all c2 ledger tests passed")
