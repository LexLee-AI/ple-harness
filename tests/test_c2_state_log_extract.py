"""C2 B2-1: chunked log markers restore the four CFEC state JSONs."""
import asyncio
import base64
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
        assert man["export_ok"] is True
        assert man["missing"] == [] and man["errors"] == []
        assert man["trials"]["trialA"]["export_ok"] is True
        assert man["trials"]["trialA"]["missing"] == []
        assert man["trials"]["trialA"]["errors"] == []
        for name, data in payloads.items():
            path = os.path.join(out, "trialA", name)
            assert open(path, "rb").read() == data
            rec = man["trials"]["trialA"]["files"][name]
            assert rec["sha256"] == hashlib.sha256(data).hexdigest()
            assert rec["size"] == len(data)
            assert rec["trial"] == "trialA"
            assert rec["source_log"] == os.path.join(run, "lex-ple-harness.txt")


def _write_markers(run_dir, payloads):
    os.makedirs(run_dir, exist_ok=True)
    lines = ["CFEC_STATE_ARTIFACTS=on"]
    for name, data in payloads.items():
        sha = hashlib.sha256(data).hexdigest()
        b64 = base64.b64encode(data).decode("ascii")
        lines.append("CFEC_STATE_JSON_BEGIN name=%s sha256=%s size=%d "
                     "chunks=1 seq=0/1 b64=%s CFEC_STATE_JSON_END" % (
                         name, sha, len(data), b64))
    with open(os.path.join(run_dir, "lex-ple-harness.txt"), "w",
              encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def test_missing_state_file_fails_export_gate():
    with tempfile.TemporaryDirectory() as wd:
        run = os.path.join(wd, "runs", "trialD", "agent")
        expected = list(c2x.EXPECTED_STATE_FILES)
        _write_markers(run, {n: b'{"ok": true}' for n in expected[:3]})
        out = os.path.join(wd, "out")
        man = c2x.extract(os.path.join(wd, "runs"), out)
        assert man["export_ok"] is False
        assert man["missing"] == [expected[3]]
        assert man["errors"] == []
        trial = man["trials"]["trialD"]
        assert trial["export_ok"] is False
        assert trial["missing"] == [expected[3]]
        assert trial["errors"] == []
        with open(os.path.join(out, "cfec_state_manifest.json"),
                  encoding="utf-8") as f:
            assert json.load(f)["export_ok"] is False
        rc = c2x.main(["--runs-dir", os.path.join(wd, "runs"),
                       "--out", os.path.join(wd, "out2")])
        assert rc == 3


def test_off_without_markers_exports_ok():
    with tempfile.TemporaryDirectory() as wd:
        run = os.path.join(wd, "runs", "trialOff", "agent")
        os.makedirs(run)
        with open(os.path.join(run, "lex-ple-harness.txt"), "w",
                  encoding="utf-8") as f:
            f.write("agent started\n")
        out = os.path.join(wd, "out")
        man = c2x.extract(os.path.join(wd, "runs"), out)
        assert man["export_ok"] is True
        assert man["missing"] == [] and man["errors"] == []
        assert man["status"] == "off_no_marker"
        trial = man["trials"]["trialOff"]
        assert trial["export_ok"] is True
        assert trial["missing"] == [] and trial["errors"] == []
        assert c2x.main(["--runs-dir", os.path.join(wd, "runs"),
                         "--out", os.path.join(wd, "out2")]) == 0
        # no logs at all is also a valid OFF run, not a missing-file failure
        empty = os.path.join(wd, "empty")
        man2 = c2x.extract(empty, os.path.join(wd, "out3"))
        assert man2["export_ok"] is True and man2["missing"] == []
        assert man2["errors"] == [] and man2["status"] == "off_no_marker"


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
        with open(os.path.join(wd, "out", "cfec_state_manifest.json"),
                  encoding="utf-8") as f:
            man = json.load(f)
        assert man["export_ok"] is False
        assert man["errors"]
        assert man["missing"] == list(c2x.EXPECTED_STATE_FILES)
        assert man["trials"]["trialB"]["export_ok"] is False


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
        with open(os.path.join(wd, "out", "cfec_state_manifest.json"),
                  encoding="utf-8") as f:
            man = json.load(f)
        assert man["export_ok"] is False
        assert man["missing"] == list(c2x.EXPECTED_STATE_FILES)
        assert man["errors"] == []
        assert man["status"] == "enabled_no_state"


if __name__ == "__main__":
    test_single_file_task_emits_and_restores_four_states()
    test_incomplete_marker_fails_nonzero()
    test_enabled_without_state_fails_nonzero()
    print("all c2 state log tests passed")
