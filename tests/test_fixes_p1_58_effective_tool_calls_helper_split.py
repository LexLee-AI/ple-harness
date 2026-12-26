"""P1-58: dual-track tool-call metrics + helper model/internal split.

Contract locked by lead:
  - total_steps stays the platform trajectory count (canary 51942247255: 536);
  - effective_model_tool_calls counts only model-issued tool calls (canary: 46);
  - helper rewrites split into model-side vs harness-internal hc_run_script;
  - history replay fixture: model helper 0 / internal 3 / 315220B;
  - identical repeated hc_run_script helper body writes 0 bytes and is skipped;
  - a real Agent.run() model helper rewrite counts only model side, never internal.
"""
import asyncio
import json
import os
import pathlib
import shlex
import sys

os.environ.setdefault("MODEL_NAME", "deepseek-ai/DeepSeek-V3.2")
os.environ.setdefault("MODEL_BASE_URL", "https://example.invalid/v1")
os.environ.setdefault("MODEL_API_KEY", "dummy")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import serve  # noqa: E402

FIXTURE = os.path.join(os.path.dirname(__file__), "fixtures",
                       "canary_51942247255_replay")


def test_canary_51942247255_replay_dual_track_and_helper_split():
    with open(os.path.join(FIXTURE, "trajectory_min.json"), encoding="utf-8") as fh:
        trajectory = json.load(fh)
    with open(os.path.join(FIXTURE, "session_replay.log"), encoding="utf-8") as fh:
        session_log = fh.read()
    m = serve.analyze_canary_replay(trajectory, session_log)
    assert m["total_steps"] == 536, m
    assert m["effective_model_tool_calls"] == 46, m
    assert m["effective_model_tool_calls_by_tool"] == {
        "bash": 43, "read_file": 2, "write_file": 1, "edit_file": 0,
    }, m
    assert m["helper_model_rewrite_count"] == 0, m
    assert m["helper_model_write_bytes"] == 0, m
    assert m["helper_internal_write_count"] == 3, m
    assert m["helper_internal_write_bytes"] == 315220, m
    assert m["helper_internal_write_skipped_count"] == 0, m
    assert m["helper_total_write_count"] == 3, m
    assert m["helper_total_write_bytes"] == 315220, m


class _SmallSession:
    def __init__(self, workdir="/app"):
        self.workdir = workdir
        self.files = {}
        self.logs = []

    async def log(self, msg):
        self.logs.append(msg)

    async def read_file(self, path):
        if path not in self.files:
            raise FileNotFoundError(path)
        data = self.files[path]
        return data if isinstance(data, bytes) else str(data).encode()

    async def write_file(self, path, content, append=False):
        data = content.encode() if isinstance(content, str) else content
        if append and path in self.files:
            prev = self.files[path]
            prev = prev if isinstance(prev, bytes) else str(prev).encode()
            data = prev + data
        self.files[path] = data
        return len(data)

    async def exec(self, command, timeout_sec=120):
        # hc_run_script builds: PLE_HC_IN=<shlex-quoted JSON> python3 script
        tok = shlex.split(command)[0]
        assert tok.startswith("PLE_HC_IN="), command[:200]
        cfg = json.loads(tok.split("=", 1)[1])
        self.files[cfg["out"]] = json.dumps({"ok": True}).encode()
        return {"exit_code": 0, "output": ""}


def test_hc_run_script_second_identical_body_skips_internal_write():
    old_state = serve.STATE_DIR
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        serve.STATE_DIR = os.path.join(td, "state")
        os.makedirs(serve.STATE_DIR, exist_ok=True)
        try:
            a = serve.Agent.__new__(serve.Agent)
            a.session = _SmallSession(td)
            a._helper_internal_write_count = 0
            a._helper_internal_write_bytes = 0
            a._helper_internal_write_skipped_count = 0
            body = "print('helper body')\n"
            first = asyncio.run(a.hc_run_script(
                serve.HC_PROBE_SCRIPT, body, {}, 10))
            assert first == {"ok": True}, first
            assert a._helper_internal_write_count == 1
            assert a._helper_internal_write_bytes == len(body.encode())
            assert a._helper_internal_write_skipped_count == 0
            second = asyncio.run(a.hc_run_script(
                serve.HC_PROBE_SCRIPT, body, {}, 10))
            assert second == {"ok": True}, second
            assert a._helper_internal_write_count == 1
            assert a._helper_internal_write_bytes == len(body.encode())
            assert a._helper_internal_write_skipped_count == 1
            logs = "\n".join(a.session.logs)
            assert "helper_internal_write_written" in logs
            assert "helper_internal_write_skipped" in logs
        finally:
            serve.STATE_DIR = old_state


def _reply(text="", calls=None):
    r = serve.Reply()
    r.text = text
    r.finish = "tool_calls" if calls else "stop"
    for i, (name, args) in enumerate(calls or []):
        r.calls[i] = {"id": "c%d" % i, "name": name,
                      "arguments": json.dumps(args),
                      "extra": {}, "function_extra": {}}
    return r


class _RunSession(_SmallSession):
    def __init__(self, workdir):
        super().__init__(workdir)
        self.instruction = (
            "Write deliverables to `output/solution.py`. Keep it factual.")
        self.mcp_servers = []
        self.task = None
        self.final_message = ""

    def time_left(self):
        return 3600

    async def usage(self, *args):
        pass


def test_real_agent_run_model_helper_write_counts_model_not_internal():
    import tempfile
    old_state, old_enabled, old_rounds = (
        serve.STATE_DIR, serve.HARDCHECK_ENABLED, serve.HC_ROUNDS)
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "output"))
        with open(os.path.join(td, "output", "solution.py"), "w") as fh:
            fh.write("print('clean')\n")
        serve.STATE_DIR = os.path.join(td, "state")
        os.makedirs(serve.STATE_DIR, exist_ok=True)
        serve.HARDCHECK_ENABLED = False
        serve.HC_ROUNDS = 0
        try:
            sess = _RunSession(td)
            ag = serve.Agent(sess)
            ag.rubric_layer = False
            ag.grading_kind = "checks"
            ag.final_selfcheck_done = True

            async def ok_deliv(*_a, **_k):
                return True, ""
            ag.check_deliverables = ok_deliv
            helper = os.path.join(serve.STATE_DIR, serve.HC_PROBE_SCRIPT)
            calls = {"auto": 0, "none": 0}

            async def complete(tool_choice=None, reserve=0, head=""):
                if tool_choice == "none":
                    calls["none"] += 1
                    return _reply("Delivered output/solution.py; verified.")
                calls["auto"] += 1
                if calls["auto"] == 1:
                    return _reply("", [("write_file", {
                        "path": helper,
                        "content": "# model edited helper\n"})])
                return _reply("Delivered output/solution.py; verified.")

            ag.complete = complete
            result = asyncio.run(ag.run())
            assert "Delivered output/solution.py" in result, result
            assert ag._effective_model_tool_calls == 1, ag._effective_model_tool_calls
            assert ag._helper_model_rewrite_count == 1
            assert ag._helper_model_write_bytes == len("# model edited helper\n")
            assert ag._helper_internal_write_count == 0
            assert ag._helper_internal_write_bytes == 0
            assert ag._helper_rewrite_count == 1  # deprecated model-side alias
            assert any("P1_58_METRICS" in x for x in sess.logs), sess.logs[-6:]

            asyncio.run(ag.save_hc_state())
            hard = json.loads(sess.files[os.path.join(
                serve.STATE_DIR, serve.HC_STATE_FILE)].decode())
            assert hard["effective_model_tool_calls"] == 1, hard
            assert hard["helper_model_rewrite_count"] == 1, hard
            assert hard["helper_model_write_bytes"] == len(
                "# model edited helper\n")
            assert hard["helper_internal_write_count"] == 0, hard
            assert hard["helper_internal_write_bytes"] == 0, hard
            assert hard["helper_total_write_count"] == 1, hard
            assert hard["helper_total_write_bytes"] == len(
                "# model edited helper\n")
        finally:
            (serve.STATE_DIR, serve.HARDCHECK_ENABLED,
             serve.HC_ROUNDS) = old_state, old_enabled, old_rounds


if __name__ == "__main__":
    for _n, _f in sorted(list(globals().items())):
        if _n.startswith("test_") and callable(_f):
            _f()
    print("P1-58 effective tool calls / helper split tests OK")
