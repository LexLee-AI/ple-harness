"""P1-64: helper source reads return a short invocation stub, not 90 KB source."""
import asyncio
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import serve  # noqa: E402


class _FakeSession:
    def __init__(self, files):
        self.files = files
        self.reads = []

    async def read_file(self, path):
        self.reads.append(path)
        return self.files.get(path, "print('real user file')\n").encode()


def _agent():
    a = serve.Agent.__new__(serve.Agent)
    a.session = _FakeSession({})
    a.path = lambda p: p if p.startswith("/") else "/app/" + p
    a.state_path = lambda name: serve.STATE_DIR + "/" + name
    a._read_digest_cache = {}
    return a


def test_helper_source_read_is_blocked_with_usage_stub():
    a = _agent()
    p = a.state_path(serve.HC_PROBE_SCRIPT)
    out = asyncio.run(a.read_file(p))
    assert out.startswith("[internal harness helper hc_probe.py:"), out[:120]
    assert "intentionally not shown" in out
    assert "PLE_HC_IN" in out
    assert a.session.reads == [], "must not even fetch the large helper body"


def test_helper_ifc_and_mep_sources_are_also_stubbed():
    a = _agent()
    for name in (serve.HC_IFC_RUN_SCRIPT, serve.HC_MEP_SCRIPT):
        out = asyncio.run(a.read_file(a.state_path(name)))
        assert out.startswith(f"[internal harness helper {name}:"), out[:120]
        assert "read_file only its JSON output" in out


def test_non_helper_file_with_similar_name_is_readable():
    a = _agent()
    out = asyncio.run(a.read_file("/app/work/hc_probe.py"))
    assert out == "print('real user file')\n"
    assert a.session.reads == ["/app/work/hc_probe.py"]


if __name__ == "__main__":
    test_helper_source_read_is_blocked_with_usage_stub()
    test_helper_ifc_and_mep_sources_are_also_stubbed()
    test_non_helper_file_with_similar_name_is_readable()
    print("P1-64 helper read guard tests OK")