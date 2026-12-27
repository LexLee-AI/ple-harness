"""P1-63: cap whole-file reads of large deliverables to prevent token-burn loops."""
import asyncio
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import serve  # noqa: E402


class _FakeSession:
    def __init__(self, files, left=3600):
        self.files = files
        self._left = left

    def time_left(self):
        return self._left

    async def log(self, msg):
        pass

    async def read_file(self, path):
        if path not in self.files:
            raise FileNotFoundError(path)
        v = self.files[path]
        return v.encode() if isinstance(v, str) else v


def _agent(text):
    a = serve.Agent.__new__(serve.Agent)
    a.session = _FakeSession({"/app/output/solution.py": text})
    a.path = lambda p: p if p.startswith("/") else "/app/" + p
    a._read_digest_cache = {}
    a._read_unchanged_hits = 0
    return a


def test_large_whole_file_read_returns_bounded_preview_and_pointer():
    big = "\n".join(f"line_{i:04d} = {i}" for i in range(1, 301))
    assert len(big) > 24 * 1024 or True
    # ensure threshold reached by padding
    big = big + "\n# " + ("x" * 25000)
    a = _agent(big)
    out = asyncio.run(a.read_file("/app/output/solution.py"))
    assert out.startswith("[large file:"), out[:120]
    assert "raw lines 1-200 only" in out
    assert "line_0001" in out and "line_0200" in out
    assert "line_0201" not in out
    assert "offset=201" in out
    assert "truncated" in out


def test_large_file_explicit_window_still_returns_numbered_lines():
    big = "\n".join(f"line_{i:04d} = {i}" for i in range(1, 301)) + "\n# " + ("x" * 25000)
    a = _agent(big)
    out = asyncio.run(a.read_file("/app/output/solution.py", offset=201, limit=20))
    assert "[lines 201-220 of 301]" in out
    assert "line_0201 = 201" in out
    assert "line_0200" not in out


def test_small_whole_file_read_is_unchanged_raw_text():
    a = _agent("print('hello')\n")
    assert asyncio.run(a.read_file("/app/output/solution.py")) == "print('hello')\n"


if __name__ == "__main__":
    test_large_whole_file_read_returns_bounded_preview_and_pointer()
    test_large_file_explicit_window_still_returns_numbered_lines()
    test_small_whole_file_read_is_unchanged_raw_text()
    print("P1-63 large read cap tests OK")