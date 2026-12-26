"""P1-57: read_file line windows + syntax-repair source context.

Locks in the P1-57 contract after canary 51942247255:
  - TOOLS read_file advertises optional 1-based offset and line limit;
  - read_file(path, offset=810, limit=20) returns a numbered 810-829 window
    (not the whole file) and does not hit whole-file unchanged dedup;
  - numeric string offset/limit from the model are accepted;
  - syntax_repair_mode allows paged read_file only on the failing script;
  - the syntax nudge/gate includes the failing line +/-8 numbered lines;
  - deterministic replay: paged read -> direct edit -> compile clean.
"""
import asyncio
import json
import os
import sys

os.environ.setdefault("MODEL_NAME", "deepseek-ai/DeepSeek-V3.2")
os.environ.setdefault("MODEL_BASE_URL", "https://example.invalid/v1")
os.environ.setdefault("MODEL_API_KEY", "dummy")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import serve  # noqa: E402

GOOD = "print('clean')\n"


def _large_bad(total=900, bad_line=819):
    lines = [f"v{i} = {i}" for i in range(1, bad_line)]
    lines.append("ok_819 = True ✗")
    lines.extend(f"v{i} = {i}" for i in range(bad_line + 1, total + 1))
    return "\n".join(lines) + "\n"


LARGE_BAD = _large_bad()


class _FakeSession:
    def __init__(self, files=None, left=600):
        self.files = dict(files or {})
        self.workdir = "/app"
        self.final_message = ""
        self.instruction = "IFC task with solution.py and sys.argv[1]"
        self.logs = []
        self._left = left
        self.limits = {"exec_timeout_sec": 600}

    def time_left(self):
        return self._left

    async def log(self, msg):
        self.logs.append(msg)

    async def read_file(self, path):
        if path not in self.files:
            raise FileNotFoundError(path)
        v = self.files[path]
        return v.encode() if isinstance(v, str) else v

    async def write_file(self, path, content, append=False):
        data = content.encode() if isinstance(content, str) else content
        if append and path in self.files:
            prev = self.files[path]
            prev = prev.encode() if isinstance(prev, str) else prev
            data = prev + data
        self.files[path] = data
        return len(data)

    async def exec(self, cmd, timeout_sec=120):
        return {"exit_code": 0, "output": ""}


def _agent(files=None):
    a = serve.Agent.__new__(serve.Agent)
    a.session = _FakeSession(
        files if files is not None else {"/app/output/solution.py": LARGE_BAD}
    )
    a.messages = []
    a.finish_margin = 60
    a.hc_snapshot = None
    a.hc_probe = None
    a.hc_last = None
    a.hc_round = 1
    a.hc_pass = False
    a.hc_log = []
    a.hc_last_round = None
    a.hc_defer_repair = False
    a.hc_defer_waiting_model = False
    a.hc_defer_digest = ""
    a.conv_cap = 10
    a.conv_rounds = 2
    a.conv_trigger = "prompt"
    a.conv_hard_trigger = ""
    a.convergence = True
    a.verify_fails = 0
    a.verify_rounds = 0
    a.cum_prompt_tokens = 0
    a.cum_completion_tokens = 0
    a.total_tokens = 0
    a.bits = 0
    a.mcp = {}
    a.ledger = None
    a._da_cache = {"cc_rows": 0}
    a.gate_attempts = 0
    a.compactions = 0
    a.hc_corpus = {}
    a.hc_corpus_done = True
    a._ifc_selfstop_nudges = 0
    a._ifc_selfstop_digest = ""
    a._ifc_selfstop_digest_prev = ""
    a._ifc_selfstop_digest_now = ""
    a._ifc_selfstop_digest_changed = None
    a._ifc_selfstop_outcome = ""
    a._ifc_selfstop_issues = []
    a._ifc_selfstop_probe = {}
    a._incomplete_final_nudges = 0
    a._cap_finish_nudges = 0
    a._plan_only_final_accepted = False
    a._plan_only_final_accepted_probe = {}
    a._syntax_final_rejected = False
    a._syntax_final_rejected_probe = {}
    a._syntax_final_nudges = 0
    a._hc_syntax_error = None
    a._syntax_repair_mode = False
    a._syntax_repair_rounds = 0
    a._syntax_repair_stall_rounds = 0
    a._syntax_forced_repair = False
    a._syntax_forced_rounds = 0
    a._syntax_repair_digest = ""
    a._syntax_repair_error_sig = ""
    a._syntax_bounces = 0
    a._helper_rewrite_count = 0
    a._helper_write_bytes = 0
    a._helper_rewrite_blocked_count = 0
    a._read_digest_cache = {}
    a._read_unchanged_hits = 0
    a.deliverables = ["submission/model.ifc", "output/solution.py"]
    a.path = lambda p: p if p.startswith("/") else "/app/" + p
    a.state = {}

    async def write_state(name, text):
        a.session.files[a.state_path(name)] = (
            text.encode() if isinstance(text, str) else text)
        try:
            a.state[name] = json.loads(text)
        except Exception:
            a.state[name] = text

    async def read_state(name):
        raw = a.session.files.get(a.state_path(name))
        if raw is not None:
            return (raw.decode() if isinstance(raw, (bytes, bytearray))
                    else str(raw))
        if name in a.state:
            obj = a.state[name]
            return obj if isinstance(obj, str) else json.dumps(obj)
        return None

    a.write_state = write_state
    a.read_state = read_state
    a.hc_candidate_roots = lambda: ["/app"]
    return a


def test_tools_schema_exposes_optional_read_window():
    read_tool = next(t for t in serve.TOOLS
                     if t["function"]["name"] == "read_file")
    fn = read_tool["function"]
    assert fn["parameters"]["required"] == ["path"]
    props = fn["parameters"]["properties"]
    assert props["offset"]["type"] == "integer"
    assert props["limit"]["type"] == "integer"
    assert "1-based" in props["offset"]["description"]


def test_read_file_line_window_and_total_lines():
    a = _agent()
    out = asyncio.run(a.read_file("output/solution.py", offset=810, limit=20))
    assert out.startswith("[lines 810-829 of 900]\n"), out[:160]
    assert "\n819: ok_819 = True ✗" in out
    assert "810: v810 = 810" in out
    assert "829: v829 = 829" in out
    assert "800: v800 = 800" not in out
    assert "830: v830 = 830" not in out
    assert "call read_file(path='output/solution.py', offset=830, limit=20)" in out
    assert len(out) < 1500, len(out)
    # Numeric strings from the model are accepted too.
    out2 = asyncio.run(a.read_file("output/solution.py", offset="810", limit="20"))
    assert out2 == out
    # Default window size when only offset is given is 200 lines.
    out3 = asyncio.run(a.read_file("output/solution.py", offset=800))
    assert out3.startswith("[lines 800-900 of 900]") or out3.startswith(
        "[lines 800-900 of 900")  # 101 available lines
    assert "limited" not in out3
    # Limit cap is explicit.
    out4 = asyncio.run(a.read_file("output/solution.py", offset=1, limit=5000))
    assert "limit capped at 1000" in out4
    assert "lines 1-900 of 900" in out4
    # Out-of-range offset is a clean empty window notice.
    out5 = asyncio.run(a.read_file("output/solution.py", offset=5000, limit=10))
    assert "beyond EOF" in out5 and "total_lines=900" in out5
    # Invalid values produce a clear ValueError, not TypeError from kwargs.
    for kwargs in ({"offset": 0}, {"limit": -1}, {"limit": "abc"},
                   {"offset": True}):
        try:
            asyncio.run(a.read_file("output/solution.py", **kwargs))
        except ValueError as exc:
            assert "positive" in str(exc) or ">= 1" in str(exc)
        else:
            raise AssertionError(kwargs)


def test_windows_do_not_hit_whole_file_unchanged_dedup():
    a = _agent()
    w1 = asyncio.run(a.read_file("output/solution.py", offset=810, limit=20))
    w2 = asyncio.run(a.read_file("output/solution.py", offset=810, limit=20))
    assert w1 == w2 and w1.startswith("[lines 810-829 of 900]")
    assert a._read_unchanged_hits == 0
    full1 = asyncio.run(a.read_file("output/solution.py"))
    assert len(full1) > 5000 and "ok_819 = True ✗" in full1
    full2 = asyncio.run(a.read_file("output/solution.py"))
    assert "unchanged since last read" in full2
    assert a._read_unchanged_hits == 1
    # A window after the whole-file cache still returns the requested window.
    w3 = asyncio.run(a.read_file("output/solution.py", offset=818, limit=4))
    assert w3.startswith("[lines 818-821 of 900]")
    assert "819: ok_819 = True ✗" in w3


def test_syntax_repair_mode_allows_only_failing_script_window():
    a = _agent()
    allowed = asyncio.run(a._syntax_pre_tool_gate(
        "read_file", {"path": "output/solution.py", "offset": "810",
                      "limit": "20"}))
    assert allowed is None, allowed
    blocked = asyncio.run(a._syntax_pre_tool_gate(
        "read_file", {"path": "/tmp/evil/solution.py", "offset": 1,
                      "limit": 20}))
    assert blocked and "syntax_repair_mode active" in blocked, blocked


def test_syntax_nudge_includes_numbered_window_around_line_819():
    a = _agent()
    assert asyncio.run(a.syntax_repair_after_tool_round()) == "nudge"
    content = a.messages[-1]["content"]
    assert "[failing source window" in content, content
    assert ">819: ok_819 = True ✗" in content, content
    assert "811: v811 = 811" in content and "827: v827 = 827" in content
    assert "810: v810 = 810" not in content
    assert "read_file(path=`output/solution.py`, offset=" in content
    syn = a._hc_syntax_error or {}
    assert "ok_819 = True ✗" in str(syn.get("context") or "")
    assert syn.get("line") == "819"


def test_replay_paged_read_then_edit_resolves_mode():
    a = _agent()
    assert asyncio.run(a.syntax_repair_after_tool_round()) == "nudge"
    assert a._syntax_repair_mode is True
    out = asyncio.run(a.run_tool(
        "read_file", {"path": "output/solution.py", "offset": "810",
                      "limit": "20"}))
    assert out.startswith("[lines 810-829 of 900]"), out[:120]
    assert "819: ok_819 = True ✗" in out
    assert any(
        "read_file {\"path\": \"output/solution.py\", \"offset\": \"810\""
        in log for log in a.session.logs
    ), a.session.logs[-5:]
    w = asyncio.run(a.run_tool(
        "write_file", {"path": "output/solution.py", "content": GOOD}))
    assert "now holds" in w, w
    assert asyncio.run(a.syntax_repair_after_tool_round()) == "ok"
    assert a._syntax_repair_mode is False
    assert a._syntax_final_rejected is False