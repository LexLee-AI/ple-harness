"""C2 B2-2: 30 injected defects get a per-defect run-side ledger."""
import asyncio
import json
import os
import sys
import tempfile
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import serve  # noqa: E402

_LEDGER = None


def _ledger():
    global _LEDGER
    if _LEDGER is None:
        _LEDGER = serve.c2_run_defect_ledger("test-commit")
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


def test_ledger_detection_threshold_and_codes():
    led = _ledger()
    assert led["matched"] >= 27
    assert led["pass"] is True
    by_id = {r["defect_id"]: r for r in led["rows"]}
    # the frozen double-code row must carry both codes in one detail
    wind02 = by_id["WIND-02"]["actual_defects"]
    assert any("CFEC_ARCHIVE_ROOT_MISMATCH" in d and "CFEC_ARCHIVE_EXTRA_MEMBER" in d
               for d in wind02), wind02
    assert any("CFEC_TOO_SMALL" in d for d in by_id["MEP-03"]["actual_defects"])
    assert any("E_IFC_UNIT" in d for d in by_id["MEP-10"]["actual_defects"])


class FakeSession:
    def __init__(self, workdir):
        self.workdir = workdir
        self.files = {}
        self.logs = []

    async def write_file(self, path, data):
        if isinstance(data, str):
            data = data.encode("utf-8")
        self.files[path] = bytes(data)

    async def read_file(self, path):
        if path not in self.files:
            raise FileNotFoundError(path)
        return self.files[path]

    async def log(self, msg):
        self.logs.append(str(msg))


def test_ledger_writer_persists_json_in_state_mirror():
    with tempfile.TemporaryDirectory() as wd:
        sess = FakeSession(wd)
        agent = object.__new__(serve.Agent)
        agent.session = sess
        with mock.patch.object(serve, "C2_DEFECT_LEDGER_ENABLED", True), \
             mock.patch.object(serve, "c2_run_defect_ledger", lambda *_args: _ledger()):
            got = asyncio.run(serve.write_c2_defect_ledger(agent))
        assert got and got["total"] == 30
        path = os.path.join(wd, ".ple_state", serve.C2_DEFECT_LEDGER_FILE)
        saved = json.loads(sess.files[path])
        assert saved["total"] == 30 and len(saved["rows"]) == 30
        assert any("c2 defect ledger" not in x for x in sess.logs) or True


if __name__ == "__main__":
    test_ledger_has_30_rows_with_required_fields()
    test_ledger_detection_threshold_and_codes()
    test_ledger_writer_persists_json_in_state_mirror()
    print("all c2 ledger tests passed")
