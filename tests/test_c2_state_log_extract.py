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

import pytest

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
            f.write("\n".join("harness: " + x for x in sess.logs) + "\n")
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


def _write_markers(run_dir, payloads, prefix="harness: "):
    os.makedirs(run_dir, exist_ok=True)
    lines = [prefix + "CFEC_STATE_ARTIFACTS=on"]
    for name, data in payloads.items():
        sha = hashlib.sha256(data).hexdigest()
        b64 = base64.b64encode(data).decode("ascii")
        lines.append(prefix + "CFEC_STATE_JSON_BEGIN name=%s sha256=%s "
                     "size=%d chunks=1 seq=0/1 b64=%s CFEC_STATE_JSON_END" % (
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


def test_bare_marker_still_compatible():
    with tempfile.TemporaryDirectory() as wd:
        run = os.path.join(wd, "runs", "trialBare", "agent")
        _write_markers(run, {n: b'{"ok": 1}' for n in c2x.EXPECTED_STATE_FILES},
                       prefix="")
        man = c2x.extract(os.path.join(wd, "runs"), os.path.join(wd, "out"))
        assert man["export_ok"] is True and man["status"] == "ok"


def test_invalid_json_fails_closed():
    with tempfile.TemporaryDirectory() as wd:
        run = os.path.join(wd, "runs", "trialJson", "agent")
        _write_markers(run, {n: b"not-json" for n in c2x.EXPECTED_STATE_FILES})
        out = os.path.join(wd, "out")
        man = c2x.extract(os.path.join(wd, "runs"), out)
        assert man["export_ok"] is False and man["errors"]
        assert "invalid JSON" in man["errors"][0]
        assert c2x.main(["--runs-dir", os.path.join(wd, "runs"),
                         "--out", os.path.join(wd, "out2")]) == 2


def _marker_line(name, data, sha=None, seq=0, chunks=1, size=None):
    sha = sha or hashlib.sha256(data).hexdigest()
    b64 = base64.b64encode(data).decode("ascii")
    return ("harness: CFEC_STATE_JSON_BEGIN name=%s sha256=%s size=%d "
            "chunks=%d seq=%d/%d b64=%s CFEC_STATE_JSON_END" % (
                name, sha, size if size is not None else len(data),
                chunks, seq, chunks, b64))


def test_duplicate_chunk_fails_closed():
    with tempfile.TemporaryDirectory() as wd:
        path = os.path.join(wd, "log.txt")
        data = b'{"x": 1}'
        line = _marker_line("cfec_grader.json", data)
        with open(path, "w", encoding="utf-8") as f:
            f.write(line + "\n" + line + "\n")
        with pytest.raises(c2x.StateLogError, match="duplicate chunk"):
            c2x.parse_log(path)


def test_out_of_order_chunk_fails_closed():
    with tempfile.TemporaryDirectory() as wd:
        path = os.path.join(wd, "log.txt")
        data = b"abcdefghi"
        import base64 as _b64
        b64 = _b64.b64encode(data).decode("ascii")
        sha = hashlib.sha256(data).hexdigest()
        l0 = ("harness: CFEC_STATE_JSON_BEGIN name=cfec_grader.json "
              "sha256=%s size=9 chunks=3 seq=0/3 b64=%s "
              "CFEC_STATE_JSON_END" % (sha, b64[:4]))
        l2 = ("harness: CFEC_STATE_JSON_BEGIN name=cfec_grader.json "
              "sha256=%s size=9 chunks=3 seq=2/3 b64=%s "
              "CFEC_STATE_JSON_END" % (sha, b64[8:]))
        with open(path, "w", encoding="utf-8") as f:
            f.write(l0 + "\n" + l2 + "\n")
        with pytest.raises(c2x.StateLogError, match="out-of-order"):
            c2x.parse_log(path)


def test_newer_incomplete_group_does_not_fall_back():
    with tempfile.TemporaryDirectory() as wd:
        path = os.path.join(wd, "log.txt")
        old = b'{"old": 1}'
        new = b'{"new": 2}'
        old_line = _marker_line("cfec_grader.json", old)
        new0 = _marker_line("cfec_grader.json", new, seq=0, chunks=2)
        with open(path, "w", encoding="utf-8") as f:
            f.write(old_line + "\n" + new0 + "\n")
        with pytest.raises(c2x.StateLogError, match="incomplete latest"):
            c2x.parse_log(path)


def test_on_arm_without_announcement_fails_closed():
    with tempfile.TemporaryDirectory() as wd:
        run = os.path.join(wd, "runs", "trialOn", "agent")
        os.makedirs(run)
        with open(os.path.join(run, "lex-ple-harness.txt"), "w",
                  encoding="utf-8") as f:
            f.write("harness: agent started but crashed\n")
        out = os.path.join(wd, "out")
        man = c2x.extract(os.path.join(wd, "runs"), out, arm="on")
        assert man["export_ok"] is False
        assert man["status"] == "on_expected_missing"
        assert man["missing"] == list(c2x.EXPECTED_STATE_FILES)
        rc = c2x.main(["--runs-dir", os.path.join(wd, "runs"),
                       "--out", os.path.join(wd, "out2"), "--arm", "on"])
        assert rc == 3


def test_off_arm_no_marker_is_expected():
    with tempfile.TemporaryDirectory() as wd:
        run = os.path.join(wd, "runs", "trialOff2", "agent")
        os.makedirs(run)
        with open(os.path.join(run, "lex-ple-harness.txt"), "w",
                  encoding="utf-8") as f:
            f.write("harness: ordinary off run\n")
        man = c2x.extract(os.path.join(wd, "runs"), os.path.join(wd, "out"),
                          arm="off")
        assert man["export_ok"] is True and man["status"] == "off_no_marker"


def test_mixed_off_and_on_trials_do_not_mask_missing():
    with tempfile.TemporaryDirectory() as wd:
        off = os.path.join(wd, "runs", "trialOff3", "agent")
        os.makedirs(off)
        with open(os.path.join(off, "lex-ple-harness.txt"), "w",
                  encoding="utf-8") as f:
            f.write("harness: no markers\n")
        on = os.path.join(wd, "runs", "trialOn3", "agent")
        _write_markers(on, {n: b'{"ok": 1}'
                            for n in list(c2x.EXPECTED_STATE_FILES)[:3]})
        man = c2x.extract(os.path.join(wd, "runs"), os.path.join(wd, "out"),
                          arm="auto")
        assert man["export_ok"] is False
        assert man["missing"] == [c2x.EXPECTED_STATE_FILES[3]]
        assert man["trials"]["trialOff3"]["export_ok"] is True
        assert man["trials"]["trialOn3"]["export_ok"] is False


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


def test_unknown_state_name_and_truncated_marker_fail():
    with tempfile.TemporaryDirectory() as wd:
        run = os.path.join(wd, "runs", "trialX", "agent")
        os.makedirs(run)
        p = os.path.join(run, "lex-ple-harness.txt")
        with open(p, "w", encoding="utf-8") as f:
            f.write("harness: CFEC_STATE_ARTIFACTS=on\n")
            f.write("harness: CFEC_STATE_JSON_BEGIN name=not_allowed.json "
                    "sha256=%s size=2 chunks=1 seq=0/1 b64=e30= "
                    "CFEC_STATE_JSON_END\n" % ("0" * 64))
        man = c2x.extract(os.path.join(wd, "runs"), os.path.join(wd, "out"))
        assert man["export_ok"] is False and man["errors"]
        assert "unexpected state file name" in man["errors"][0]
    with tempfile.TemporaryDirectory() as wd:
        run = os.path.join(wd, "runs", "trialY", "agent")
        os.makedirs(run)
        with open(os.path.join(run, "lex-ple-harness.txt"), "w",
                  encoding="utf-8") as f:
            f.write("harness: CFEC_STATE_ARTIFACTS=on\n")
            f.write("harness: CFEC_STATE_JSON_BEGIN name=cfec_metrics.json "
                    "sha256=%s size=2 chunks=1 seq=0/1 b64=e30=\n"
                    % ("0" * 64))
        man = c2x.extract(os.path.join(wd, "runs"), os.path.join(wd, "out"))
        assert man["export_ok"] is False and man["errors"]
        assert "malformed marker" in man["errors"][0]


def test_multiple_complete_groups_recorded_not_silent():
    with tempfile.TemporaryDirectory() as wd:
        run = os.path.join(wd, "runs", "trialConflict", "agent")
        os.makedirs(run)
        lines = ["harness: CFEC_STATE_ARTIFACTS=on"]
        old = b'{"version": 1}'
        new = b'{"version": 2}'
        lines.append(_marker_line("cfec_metrics.json", old))
        lines.append(_marker_line("cfec_metrics.json", new))
        for name in c2x.EXPECTED_STATE_FILES:
            if name != "cfec_metrics.json":
                lines.append(_marker_line(name, b'{"ok": true}'))
        with open(os.path.join(run, "lex-ple-harness.txt"), "w",
                  encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        out = os.path.join(wd, "out")
        man = c2x.extract(os.path.join(wd, "runs"), out)
        assert man["export_ok"] is True
        assert man["conflicts"]
        assert "multiple complete marker groups" in man["conflicts"][0]
        trial = man["trials"]["trialConflict"]
        assert trial["conflicts"] and all(
            c in man["conflicts"][0] for c in trial["conflicts"])
        assert open(os.path.join(out, "trialConflict", "cfec_metrics.json"),
                    "rb").read() == new
