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
        assert row["expected_codes"] and row["expected_code"] == row["expected_codes"][0]
        assert isinstance(row["failed_obligations"], list)
        assert isinstance(row["failed_obligations_all"], list)
        assert isinstance(row["contract_errors"], list)
        assert row["obligation_binding"] in ("declared", "contract_error", "none")
        assert isinstance(row["temp_dir_manifest"], list)
        assert all({"path", "sha256", "size"} <= set(m) for m in row["temp_dir_manifest"])


def test_ledger_detection_threshold_and_codes():
    led = _ledger()
    assert led["matched"] >= 27
    assert led["pass"] is True
    assert led["baseline_ok_all"] is True
    assert led["c2_ledger_errors"] == []
    assert led["pass_conditions"] == {
        "matched_ge_27": True, "baseline_ok_all": True,
        "no_c2_ledger_error": True, "total_30": True,
        "code_commit_present": True}
    assert len(led["temp_dir_manifest_sha256"]) == 64
    by_id = {r["defect_id"]: r for r in led["rows"]}
    wind02 = by_id["WIND-02"]["actual_defects"]
    assert any("CFEC_ARCHIVE_ROOT_MISMATCH" in d and "CFEC_ARCHIVE_EXTRA_MEMBER" in d
               for d in wind02), wind02
    assert any("CFEC_TOO_SMALL" in d for d in by_id["MEP-03"]["actual_defects"])
    assert any("E_IFC_UNIT" in d for d in by_id["MEP-10"]["actual_defects"])
    for did in ("WIND-04", "WIND-05", "WIND-06", "WIND-10"):
        row = by_id[did]
        assert row["matched_obligation_id"] == "base:contract"
        assert row["obligation_binding"] == "declared"
        assert row["failed_obligations"]
        assert row["contract_errors"]


def test_canonical_hash_stable_for_rebuilt_xlsx_and_docx():
    with tempfile.TemporaryDirectory() as wd:
        p1 = os.path.join(wd, "a.xlsx")
        p2 = os.path.join(wd, "b.xlsx")
        c2led._c2_wind_workbook(p1)
        import time
        time.sleep(1.1)
        c2led._c2_wind_workbook(p2)
        assert c2led._c2_canonical_bytes(p1)[0] == c2led._c2_canonical_bytes(p2)[0]
        d1 = os.path.join(wd, "a.docx")
        d2 = os.path.join(wd, "b.docx")
        import cfec
        open(d1, "wb").write(cfec._minimal_docx_bytes("T", ["S"]))
        time.sleep(1.1)
        open(d2, "wb").write(cfec._minimal_docx_bytes("T", ["S"]))
        assert c2led._c2_canonical_bytes(d1)[0] == c2led._c2_canonical_bytes(d2)[0]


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


def test_pass_requires_baseline_and_no_ledger_error(monkeypatch):
    monkeypatch.setattr(c2led, "_c2_baseline", lambda task, wd: None)
    monkeypatch.setattr(c2led, "_c2_mutate", lambda task, did, wd: None)
    monkeypatch.setattr(c2led, "_c2_check", lambda task, wd: (
        ["C2_LEDGER_ERROR: injected"], []))
    led = c2led.run_ledger("fixture")
    assert led["total"] == 30
    assert led["baseline_ok_all"] is False
    assert led["c2_ledger_errors"] and len(led["c2_ledger_errors"]) == 30
    assert led["pass"] is False
    monkeypatch.setattr(c2led, "_c2_check", lambda task, wd: ([], []))
    led2 = c2led.run_ledger("fixture")
    # no defects => every probe unmatched, still below 27
    assert led2["matched"] == 0 and led2["pass"] is False


def test_main_returns_nonzero_when_not_pass(monkeypatch, tmp_path):
    monkeypatch.setattr(c2led, "run_ledger", lambda commit: {
        "schema_version": "c2-defect-ledger/1", "total": 30,
        "matched": 0, "pass": False, "rows": []})
    out = tmp_path / "ledger.json"
    assert c2led.main(["--out", str(out), "--code-commit", "fixture"]) == 1
    assert out.exists() and not (tmp_path / "ledger.json.tmp").exists()


def test_main_requires_code_commit(tmp_path):
    out = tmp_path / "ledger.json"
    assert c2led.main(["--out", str(out)]) == 2
    assert not out.exists()


def test_exact_code_matching_rejects_similar_longer_code():
    assert c2led._c2_matched("CFEC_TOO_SMALL", ["CFEC_TOO_SMALL_EXTRA: x"]) is False
    assert c2led._c2_matched("CFEC_TOO_SMALL", ["CFEC_TOO_SMALL: x"]) is True
    assert c2led._c2_matched("CFEC_MISSING_FILE", ["C_MISSING_FILE: x"]) is True


def test_frozen_v3_spec_identity_matches_rows():
    path = "/home/user/Doubao/chats/38461066147510018/P2_30_INJECTED_DEFECTS_v3_FINAL.md"
    if not os.path.exists(path):
        pytest.skip("frozen v3 document not mounted")
    proof = c2led.verify_frozen_spec(path)
    assert proof["ok"] is True
    assert proof["id_count"] == 30
    led = _ledger()
    assert led["frozen_defect_spec"]["sha256"] == proof["sha256"]
    assert sorted(r["defect_id"] for r in led["rows"]) == proof["ids"]
    assert led["fixture_root_sha256"] == led["temp_dir_manifest_sha256"]
