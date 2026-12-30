"""C2 PATH: IFC final and P2-07 final hash read only from the container."""
import asyncio
import hashlib
import json
import os
import sys
import tempfile
import types

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import cfec_evidence  # noqa: E402
import cfec  # noqa: E402
import serve  # noqa: E402


class FakeSession:
    def __init__(self, workdir):
        self.workdir = workdir
        self.files = {}
        self.fail = {}
        self.logs = []

    async def read_file(self, path):
        if path in self.fail:
            raise self.fail[path]
        if path not in self.files:
            raise FileNotFoundError(path)
        return self.files[path]

    async def write_file(self, path, data):
        if isinstance(data, str):
            data = data.encode("utf-8")
        self.files[path] = bytes(data)

    async def log(self, text):
        self.logs.append(str(text))


@pytest.fixture(autouse=True)
def _evidence_on(monkeypatch):
    monkeypatch.setattr(serve, "CFEC_EVIDENCE_ENABLED", True)
    monkeypatch.setattr(serve, "CFEC_IFC_FINAL_ENABLED", True)


def _agent(sess):
    agent = object.__new__(serve.Agent)
    agent.session = sess
    agent.deliverables = []
    agent.cfec_spec = {
        "status": "compiled",
        "deliverables": [{"id": "d1", "name": "output/solution.py",
                          "ext": ".py"}],
    }
    agent.hc_snapshot = None
    return agent


def _ifc_bytes():
    return cfec_evidence.build_minimal_ifc(
        elements=[{"name": "Fixture", "width_m": 1.0, "height_m": 1.0,
                   "depth_m": 0.2, "qty_name": "Q"}]).encode("utf-8")


def test_container_only_ifc_present_and_hashed():
    with tempfile.TemporaryDirectory() as local:
        wd = "/app/files/task"
        sess = FakeSession(wd)
        data = _ifc_bytes()
        sess.files[os.path.join(wd, "output", "model.ifc")] = data
        # local filesystem deliberately has no output/model.ifc
        assert not os.path.exists(os.path.join(local, "output", "model.ifc"))
        res = asyncio.run(_agent(sess).cfec_ifc_final_check(
            {"ok": True, "defects": []}, wd))
        info = res["ifc_final"]
        assert info["present"] is True and info["validated"] is True
        assert info["candidate"] == "output/model.ifc"
        assert info["artifact_sha256"] == hashlib.sha256(data).hexdigest()
        assert info["size"] == len(data)
        assert info["ok"] is True
        assert res["ok"] is True


def test_local_only_ifc_is_not_read():
    with tempfile.TemporaryDirectory() as local:
        os.makedirs(os.path.join(local, "output"))
        with open(os.path.join(local, "output", "model.ifc"), "wb") as f:
            f.write(_ifc_bytes())
        sess = FakeSession(local)
        agent = _agent(sess)
        agent.deliverables = ["output/model.ifc"]
        res = asyncio.run(agent.cfec_ifc_final_check(
            {"ok": True, "defects": []}, local))
        info = res["ifc_final"]
        assert info["present"] is False
        assert info["status"] == "missing_expected_product"
        assert info["artifact_sha256"] == ""
        assert res["ok"] is False  # expected IFC missing => fail-closed
        assert "CFEC_IFC_FINAL_MISSING" in info["codes"]
        # it did write the explicit state, but never the local file's hash
        st = sess.files.get(os.path.join(serve.STATE_DIR,
                                         serve.CFEC_IFC_FINAL_FILE))
        assert st and b"missing_expected_product" in st


def test_container_read_error_fails_closed():
    with tempfile.TemporaryDirectory() as local:
        wd = "/app/files/task"
        sess = FakeSession(wd)
        path = os.path.join(wd, "output", "model.ifc")
        sess.fail[path] = PermissionError("permission denied")
        res = asyncio.run(_agent(sess).cfec_ifc_final_check(
            {"ok": True, "defects": []}, wd))
        info = res["ifc_final"]
        assert info["present"] is True
        assert info["validated"] is False and info["status"] == "read_error"
        assert info["artifact_sha256"] == ""
        assert info["final_output_error"]
        assert any("CFEC_IFC_REVALIDATION_ERROR" in d
                   for d in info["defects"])
        assert res["ok"] is False


def test_p2_07_final_hash_from_container():
    sess = FakeSession("/app/files/task")
    data = b"ISO-10303-21;\nEND-ISO-10303-21;\n"
    sess.files["/app/files/task/output/model.ifc"] = data
    ir = {}
    asyncio.run(_agent(sess)._bind_final_ifc_hash(ir))
    assert ir["final_output_path"] == "output/model.ifc"
    assert ir["final_output_sha256"] == hashlib.sha256(data).hexdigest()
    assert ir["final_output_size"] == len(data)
    assert "final_output_error" not in ir


def test_p2_07_missing_final_does_not_use_local_file():
    with tempfile.TemporaryDirectory() as local:
        os.makedirs(os.path.join(local, "output"))
        with open(os.path.join(local, "output", "model.ifc"), "wb") as f:
            f.write(b"OLD LOCAL FILE")
        sess = FakeSession(local)
        ir = {}
        asyncio.run(_agent(sess)._bind_final_ifc_hash(ir))
        assert ir["final_output_path"] == "output/model.ifc"
        assert ir["final_output_sha256"] == ""
        assert ir["final_output_error"]
        assert "final_output_size" not in ir
        prov = cfec.ifc_run_provenance(ir)
        assert prov["ok"] is False and prov["final_present"] is True
        assert "GRADER_MODEL_IFC_INVALID" in prov["failure_codes"]


def test_p2_07_container_read_error_fails_closed():
    sess = FakeSession("/app/files/task")
    path = "/app/files/task/output/model.ifc"
    sess.fail[path] = OSError("I/O timeout")
    ir = {}
    asyncio.run(_agent(sess)._bind_final_ifc_hash(ir))
    assert ir["final_output_path"] == "output/model.ifc"
    assert ir["final_output_sha256"] == "" and ir["final_output_error"]
    prov = cfec.ifc_run_provenance(ir)
    assert prov["ok"] is False and prov["final_present"] is True
    assert "GRADER_MODEL_IFC_INVALID" in prov["failure_codes"]


def test_missing_ifc_mirrors_state_even_without_output_dir(monkeypatch):
    monkeypatch.setattr(serve, "CFEC_STATE_ARTIFACTS_ENABLED", True)
    sess = FakeSession("/app/files/task")
    agent = _agent(sess)
    agent.deliverables = ["output/model.ifc"]
    res = asyncio.run(agent.cfec_ifc_final_check(
        {"ok": True, "defects": []}, "/app/files/task"))
    assert res["ifc_final"]["present"] is False
    state = "/app/files/task/.ple_state/cfec_ifc_final.json"
    assert state in sess.files
    info = __import__("json").loads(sess.files[state])
    assert info["present"] is False and info["validated"] is False
    assert info["status"] == "missing_expected_product"
    assert any("CFEC_STATE_JSON_BEGIN name=cfec_ifc_final.json" in x
               for x in sess.logs)


def test_ifc_final_off_returns_input_unchanged(monkeypatch):
    for flag in ("CFEC_EVIDENCE_ENABLED", "CFEC_IFC_FINAL_ENABLED",
                 "CFEC_STATE_ARTIFACTS_ENABLED"):
        monkeypatch.setattr(serve, flag, False)
    sess = FakeSession("/app/files/task")
    res = {"ok": True, "defects": []}
    out = asyncio.run(_agent(sess).cfec_ifc_final_check(res, "/app/files/task"))
    assert out is res and out == {"ok": True, "defects": []}
    assert not sess.files and not sess.logs


def test_ifc_final_read_error_fail_closed_and_state_written():
    sess = FakeSession("/app/files/task")
    path = "/app/files/task/output/model.ifc"
    sess.fail[path] = OSError("permission denied")
    res = asyncio.run(_agent(sess).cfec_ifc_final_check(
        {"ok": True, "defects": []}, "/app/files/task"))
    info = res["ifc_final"]
    assert info["present"] is True and info["validated"] is False
    assert info["ok"] is False
    assert "CFEC_IFC_REVALIDATION_ERROR" in info["codes"]
    states = [v for k, v in sess.files.items() if k.endswith("cfec_ifc_final.json")]
    assert states
    assert "CFEC_IFC_REVALIDATION_ERROR" in json.loads(states[0])["codes"]


def test_ifc_final_empty_bytes_fail_closed():
    sess = FakeSession("/app/files/task")
    sess.files["/app/files/task/output/model.ifc"] = b""
    res = asyncio.run(_agent(sess).cfec_ifc_final_check(
        {"ok": True, "defects": []}, "/app/files/task"))
    info = res["ifc_final"]
    assert info["present"] is True and info["validated"] is False
    assert info["ok"] is False and info["codes"]
