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
        self.fail_logs = False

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
        if self.fail_logs:
            raise OSError("injected log failure")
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
        assert man["export_ok"] is True
        assert man["missing"] == [] and man["errors"] == []
        assert man["files_found"] == 4
        for name, rec in man["files"].items():
            data = sess.files[os.path.join(wd, ".ple_state", name)]
            assert rec["size"] == len(data)
            assert rec["sha256"] == hashlib.sha256(data).hexdigest()
            assert rec["path"].endswith(os.path.join(".ple_state", name))
            assert rec["trial"]
            assert rec["source_log"].endswith("lex-ple-harness.txt")
            assert rec["chunks"] == 1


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


def test_state_mirror_manifest_partial_gate():
    with tempfile.TemporaryDirectory() as wd:
        sess = FakeSession(wd)
        agent = _agent(sess)
        with mock.patch.object(serve, "CFEC_STATE_ARTIFACTS_ENABLED", True):
            asyncio.run(agent.write_state("cfec_metrics.json", "{}"))
        man_path = os.path.join(wd, ".ple_state", serve.CFEC_STATE_MANIFEST_FILE)
        man = json.loads(sess.files[man_path])
        missing = [n for n in serve.CFEC_STATE_MIRROR_FILES
                   if n != "cfec_metrics.json"]
        assert man["export_ok"] is False
        assert man["missing"] == missing
        assert man["errors"] == []


def test_state_mirror_off_by_default():
    with tempfile.TemporaryDirectory() as wd:
        sess = FakeSession(wd)
        agent = _agent(sess)
        with mock.patch.object(serve, "CFEC_STATE_ARTIFACTS_ENABLED", False):
            asyncio.run(agent.write_state("cfec_revalidation.json", "{}"))
        assert not any("/.ple_state/" in p for p in sess.files)
        assert not any("CFEC_STATE" in x for x in sess.logs)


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


def test_log_channel_failure_is_recorded_but_mirror_survives():
    with tempfile.TemporaryDirectory() as wd:
        sess = FakeSession(wd)
        sess.fail_logs = True
        agent = _agent(sess)
        with mock.patch.object(serve, "CFEC_STATE_ARTIFACTS_ENABLED", True):
            asyncio.run(agent.write_state("cfec_metrics.json", "{}"))
        assert os.path.join(wd, ".ple_state", "cfec_metrics.json") in sess.files
        errs = getattr(agent, "cfec_state_mirror_errors", [])
        assert any("log cfec_metrics.json" in e for e in errs)


if __name__ == "__main__":
    test_state_mirror_writes_four_files_and_manifest()
    test_state_mirror_off_by_default()
    test_state_mirror_failure_is_recorded_not_raised()
    print("all c2 state tests passed")


def test_partial_root_failure_downgrades_all_manifests():
    with tempfile.TemporaryDirectory() as wd:
        sess = FakeSession("/app/files")
        agent = _agent(sess)
        agent.deliverables = ["/app/out1/", "/app/out2/"]
        bad = "/app/out2/.ple_state/cfec_metrics.json"
        sess.fail_paths.add(bad)
        with mock.patch.object(serve, "CFEC_STATE_ARTIFACTS_ENABLED", True):
            asyncio.run(agent.write_state("cfec_metrics.json", "{}"))
        for root in ("/app/out1", "/app/out2"):
            man_path = os.path.join(root, ".ple_state", serve.CFEC_STATE_MANIFEST_FILE)
            if man_path in sess.files:
                man = json.loads(sess.files[man_path])
                assert man["export_ok"] is False
                assert man["errors"]


def test_original_state_write_error_downgrades_manifest():
    with tempfile.TemporaryDirectory() as wd:
        sess = FakeSession(wd)
        bad = os.path.join(serve.STATE_DIR, "cfec_metrics.json")
        sess.fail_paths.add(bad)
        agent = _agent(sess)
        with mock.patch.object(serve, "CFEC_STATE_ARTIFACTS_ENABLED", True):
            asyncio.run(agent.write_state("cfec_metrics.json", "{}"))
        man_path = os.path.join(wd, ".ple_state", serve.CFEC_STATE_MANIFEST_FILE)
        man = json.loads(sess.files[man_path])
        assert man["export_ok"] is False
        assert any("cfec_metrics.json" in e for e in man["errors"])
