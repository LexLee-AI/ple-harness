"""C2 B2-1: CFEC state JSONs are mirrored into the deliverable tree (OFF default)."""
import asyncio
import hashlib
import json
import os
import sys
import tempfile
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import serve  # noqa: E402


class FakeSession:
    def __init__(self, workdir):
        self.workdir = workdir
        self.files = {}
        self.logs = []
        self.fail_paths = set()

    async def write_file(self, path, data):
        if path in self.fail_paths:
            raise OSError("injected write failure")
        if isinstance(data, str):
            data = data.encode("utf-8")
        self.files[path] = bytes(data)

    async def read_file(self, path):
        if path not in self.files:
            raise FileNotFoundError(path)
        return self.files[path]

    async def log(self, msg):
        self.logs.append(str(msg))


def _agent(session):
    agent = object.__new__(serve.Agent)
    agent.session = session
    return agent


def test_state_mirror_writes_four_files_and_manifest():
    with tempfile.TemporaryDirectory() as wd:
        sess = FakeSession(wd)
        agent = _agent(sess)
        with mock.patch.object(serve, "CFEC_STATE_ARTIFACTS_ENABLED", True):
            for name in serve.CFEC_STATE_MIRROR_FILES:
                payload = json.dumps({"name": name, "n": 1}, ensure_ascii=False)
                asyncio.run(agent.write_state(name, payload))
                rel = os.path.join(wd, ".ple_state", name)
                assert sess.files[rel] == payload.encode("utf-8")
            # a non-CFEC state file stays out of the mirror
            asyncio.run(agent.write_state("ledger.json", "{}"))
            assert not os.path.exists(os.path.join(wd, ".ple_state", "ledger.json"))
        man_path = os.path.join(wd, ".ple_state", serve.CFEC_STATE_MANIFEST_FILE)
        man = json.loads(sess.files[man_path])
        assert man["schema_version"] == "cfec-state-manifest/1"
        assert set(man["files"]) == set(serve.CFEC_STATE_MIRROR_FILES)
        for name, rec in man["files"].items():
            data = sess.files[os.path.join(wd, ".ple_state", name)]
            assert rec["size"] == len(data)
            assert rec["sha256"] == hashlib.sha256(data).hexdigest()
            assert rec["path"].endswith(os.path.join(".ple_state", name))


def test_state_mirror_uses_directory_deliverables():
    with tempfile.TemporaryDirectory() as wd:
        sess = FakeSession("/app/files")
        agent = _agent(sess)
        agent.deliverables = ["/app/output/", "/tmp/task/output/solution.py"]
        with mock.patch.object(serve, "CFEC_STATE_ARTIFACTS_ENABLED", True):
            asyncio.run(agent.write_state("cfec_metrics.json", "{}"))
        assert "/app/output/.ple_state/cfec_metrics.json" in sess.files
        # a file deliverable cannot carry a sidecar and is not used as a root
        assert not any(p.startswith("/tmp/task/output/.ple_state") for p in sess.files)
        roots = agent._cfec_mirror_roots()
        assert roots == ["/app/output/"]


def test_state_mirror_off_by_default():
    with tempfile.TemporaryDirectory() as wd:
        sess = FakeSession(wd)
        agent = _agent(sess)
        with mock.patch.object(serve, "CFEC_STATE_ARTIFACTS_ENABLED", False):
            asyncio.run(agent.write_state("cfec_revalidation.json", "{}"))
        assert not os.path.exists(os.path.join(wd, ".ple_state"))


def test_state_mirror_failure_is_recorded_not_raised():
    with tempfile.TemporaryDirectory() as wd:
        sess = FakeSession(wd)
        bad = os.path.join(wd, ".ple_state", "cfec_metrics.json")
        sess.fail_paths.add(bad)
        agent = _agent(sess)
        with mock.patch.object(serve, "CFEC_STATE_ARTIFACTS_ENABLED", True):
            asyncio.run(agent.write_state("cfec_metrics.json", "{}"))
        errs = getattr(agent, "cfec_state_mirror_errors", [])
        assert errs and "cfec_metrics.json" in errs[0]
        assert any("cfec state mirror" in x for x in sess.logs)


def test_ledger_mirrors_when_c2_enabled_even_state_off():
    with tempfile.TemporaryDirectory() as wd:
        sess = FakeSession(wd)
        agent = _agent(sess)
        ledger = {"schema_version": "c2-defect-ledger/1", "total": 1,
                  "matched": 1, "pass": True, "rows": []}
        with mock.patch.object(serve, "CFEC_STATE_ARTIFACTS_ENABLED", False), \
             mock.patch.object(serve, "C2_DEFECT_LEDGER_ENABLED", True), \
             mock.patch.object(serve, "c2_run_defect_ledger", lambda *_args: ledger):
            got = asyncio.run(serve.write_c2_defect_ledger(agent))
        assert got is ledger
        path = os.path.join(wd, ".ple_state", serve.C2_DEFECT_LEDGER_FILE)
        assert json.loads(sess.files[path]) == ledger


if __name__ == "__main__":
    test_state_mirror_writes_four_files_and_manifest()
    test_state_mirror_off_by_default()
    test_state_mirror_failure_is_recorded_not_raised()
    test_ledger_mirrors_when_c2_enabled_even_state_off()
    print("all c2 state tests passed")
