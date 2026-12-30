"""C2 B2-1: chunked log markers restore the four CFEC state JSONs."""
import asyncio
import hashlib
import importlib.util
import json
import os
import sys
import tempfile
from unittest import mock

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import serve  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "c2_state_log_extract", os.path.join(ROOT, "tools", "c2_state_log_extract.py"))
c2x = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(c2x)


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


def _agent(sess, deliverables):
    agent = object.__new__(serve.Agent)
    agent.session = sess
    agent.deliverables = deliverables
    return agent


def test_single_file_task_emits_and_restores_four_states():
    with tempfile.TemporaryDirectory() as wd:
        sess = FakeSession("/app/files")
        agent = _agent(sess, ["/app/output/solution.py"])
        payloads = {}
        with mock.patch.object(serve, "CFEC_STATE_ARTIFACTS_ENABLED", True):
            for name in serve.CFEC_STATE_MIRROR_FILES:
                text = json.dumps({"file": name, "body": "x" * 30000})
                payloads[name] = text.encode("utf-8")
                asyncio.run(agent.write_state(name, text))
        assert any(x == "CFEC_STATE_ARTIFACTS=on" for x in sess.logs)
        marker_lines = [x for x in sess.logs if "CFEC_STATE_JSON_BEGIN" in x]
        assert len(marker_lines) > 4
        assert all(len(x) < 20000 for x in sess.logs)
        run = os.path.join(wd, "runs", "trialA", "agent")
        os.makedirs(run)
        with open(os.path.join(run, "lex-ple-harness.txt"), "w",
                  encoding="utf-8") as f:
            f.write("\n".join(sess.logs) + "\n")
        out = os.path.join(wd, "state")
        man = c2x.extract(os.path.join(wd, "runs"), out)
        assert man["status"] == "ok" and man["files_found"] == 4
        for name, data in payloads.items():
            path = os.path.join(out, "trialA", name)
            assert open(path, "rb").read() == data
            rec = man["trials"]["trialA"]["files"][name]
            assert rec["sha256"] == hashlib.sha256(data).hexdigest()
            assert rec["size"] == len(data)


def test_incomplete_marker_fails_nonzero():
    with tempfile.TemporaryDirectory() as wd:
        run = os.path.join(wd, "runs", "trialB", "agent")
        os.makedirs(run)
        line = ("CFEC_STATE_JSON_BEGIN name=cfec_metrics.json sha256=" +
                "a" * 64 + " size=3 chunks=2 seq=0/2 b64=e30= "
                "CFEC_STATE_JSON_END")
        with open(os.path.join(run, "lex-ple-harness.txt"), "w",
                  encoding="utf-8") as f:
            f.write(line + "\n")
        rc = c2x.main(["--runs-dir", os.path.join(wd, "runs"),
                       "--out", os.path.join(wd, "out")])
        assert rc != 0


def test_enabled_without_state_fails_nonzero():
    with tempfile.TemporaryDirectory() as wd:
        run = os.path.join(wd, "runs", "trialC", "agent")
        os.makedirs(run)
        with open(os.path.join(run, "lex-ple-harness.txt"), "w",
                  encoding="utf-8") as f:
            f.write("CFEC_STATE_ARTIFACTS=on\n")
        rc = c2x.main(["--runs-dir", os.path.join(wd, "runs"),
                       "--out", os.path.join(wd, "out")])
        assert rc == 3


if __name__ == "__main__":
    test_single_file_task_emits_and_restores_four_states()
    test_incomplete_marker_fails_nonzero()
    test_enabled_without_state_fails_nonzero()
    print("all c2 state log tests passed")
