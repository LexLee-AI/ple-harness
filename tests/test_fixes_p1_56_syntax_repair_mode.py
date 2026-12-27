"""P1-56: syntax repair mode, syntax bounce budget, helper dedup/dedup reads.

Locks in lead's P0-1 / P0-2 / P1-1 contract:
  - a compile() failure immediately enters syntax_repair_mode;
  - metadata/helper writes and hc helper reruns are blocked two-line;
  - direct edit/write of the failing script, py_compile, bounded reads allowed;
  - 3 unchanged-digest rounds -> syntax_forced_repair, then 3 more -> reject;
  - independent syntax bounce budget (max 2) under hard cap, not consuming
    fatal_bounce_count;
  - helper scripts prewritten/announced and identical rewrites short-circuited
    with helper_rewrite_count/helper_write_bytes;
  - unchanged full-file rereads return digest/unchanged notice;
  - wrap-up logs explicit acceptance_blocked=syntax_final_rejected + compile.
"""
import asyncio
import json
import os
import pathlib
import sys
import types

os.environ.setdefault("MODEL_NAME", "deepseek-ai/DeepSeek-V3.2")
os.environ.setdefault("MODEL_BASE_URL", "https://example.invalid/v1")
os.environ.setdefault("MODEL_API_KEY", "dummy")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import serve  # noqa: E402

CANARY_606 = (
    "def build():\n"
    "    chw_axis_c = m.create_entity('IfcAxis2Placement3D',\n"
    "                  Location=mcart(m, side_d_x, side_b_y, 3.0),\n"
    "                  mcdir(m, (0.0, 0.0, 1.0)),\n"
    "                  mcdir(m, (-1.0, 0.0, 0.0)))  # -X direction\n"
)
GOOD = "print('clean')\n"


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


def _agent(files=None, *, ifc=True, conv_cap=10):
    a = serve.Agent.__new__(serve.Agent)
    a.session = _FakeSession(files or {"/app/output/solution.py": CANARY_606})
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
    a.conv_cap = conv_cap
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
    a.finish_margin = 60
    a.deliverables = (["submission/model.ifc", "output/solution.py"]
                      if ifc else ["script.py"])
    a.path = (lambda p: p if p.startswith("/") else "/app/" + p)
    a.state = {}
    logs = a.session.logs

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


def test_syntax_repair_mode_blocks_metadata_helper_and_hc_rerun():
    a = _agent()
    blocks = [
        ("write_file", {"path": "/tmp/ple-x/hardchecks.json", "content": "{}"}),
        ("write_file", {"path": "/tmp/ple-x/contract.json", "content": "{}"}),
        ("write_file", {"path": "/tmp/ple-x/truth_check.json", "content": "{}"}),
        ("write_file", {"path": "/tmp/ple-x/hc_probe.py", "content": "x"}),
        ("bash", {"command": "python3 /tmp/ple-x/hc_ifc_run.py"}),
        ("read_file", {"path": "/app/output/other.txt"}),
    ]
    for name, args in blocks:
        out = asyncio.run(a._syntax_pre_tool_gate(name, args))
        assert out and "syntax_repair_mode active" in out, (name, out)
        assert "line 5" in out, out
    for name, args in [
        ("write_file", {"path": "/app/output/solution.py", "content": GOOD}),
        ("bash", {"command": "cd /app && python3 -m py_compile output/solution.py"}),
        ("read_file", {"path": "/app/output/solution.py"}),
    ]:
        assert asyncio.run(a._syntax_pre_tool_gate(name, args)) is None, (name, args)
    # Exact-path binding: wrong cwd or another directory's solution.py is
    # rejected even though the basename matches the failing deliverable.
    for name, args in [
        ("write_file", {"path": "solution.py", "content": GOOD}),
        ("write_file", {"path": "/tmp/evil/solution.py", "content": GOOD}),
        ("read_file", {"path": "/tmp/evil/solution.py"}),
        ("bash", {"command": "python3 -m py_compile solution.py"}),
        ("bash", {"command": "cd /tmp && python3 -m py_compile solution.py"}),
        ("bash", {"command": "python3 -m py_compile /tmp/evil/solution.py"}),
    ]:
        out = asyncio.run(a._syntax_pre_tool_gate(name, args))
        assert out and "syntax_repair_mode active" in out, (name, args, out)


def test_canary_606_replay_edit_within_4_rounds_no_metadata_write():
    """Deterministic replay of canary 51928463902 line 606: after detection,
    three helper/metadata attempts are blocked (0 writes); on the 4th tool
    round a direct edit of solution.py is allowed and resolves the mode."""
    bad = CANARY_606
    a = _agent({"/app/output/solution.py": bad})
    # tool round at which py_compile output is observed
    assert asyncio.run(a.syntax_repair_after_tool_round()) == "nudge"
    assert a._syntax_repair_mode is True
    # rounds 1-3: model tries helper/materialize instead of editing; blocked
    for i in range(1, 4):
        g = asyncio.run(a._syntax_pre_tool_gate(
            "write_file", {"path": "/tmp/ple-x/hc_probe.py", "content": "x"}))
        assert g and "syntax_repair_mode active" in g, (i, g)
        assert not a.session.files.get("/tmp/ple-x/hc_probe.py")
        assert asyncio.run(a.syntax_repair_after_tool_round()) in ("nudge", "reject")
    assert a._syntax_forced_repair is True
    # forced phase allows only direct edit/write of the failing script
    g_read = asyncio.run(a._syntax_pre_tool_gate(
        "read_file", {"path": "/app/output/solution.py"}))
    assert g_read and "syntax_repair_mode active" in g_read, g_read
    # round 4: direct edit fixes the line; gate allows and compile clears mode
    out = asyncio.run(a.write_file("output/solution.py", GOOD))
    assert "now holds" in out, out
    assert asyncio.run(a.syntax_repair_after_tool_round()) == "ok"
    assert a._syntax_repair_mode is False
    assert a._helper_rewrite_count == 0
    assert a._syntax_final_rejected is False


def test_syntax_forced_repair_exhaustion_rejects_early():
    a = _agent()
    statuses = [asyncio.run(a.syntax_repair_after_tool_round())]
    for _ in range(6):
        statuses.append(asyncio.run(a.syntax_repair_after_tool_round()))
    assert statuses[:4] == ["nudge", "nudge", "nudge", "nudge"], statuses
    assert statuses[-1] == "reject", statuses
    assert a._syntax_forced_repair is True
    assert any("SYNTAX FORCED REPAIR" in m["content"] for m in a.messages)


def test_syntax_rewrite_phase_grants_one_bounded_retry_when_time_remains():
    """P1-61: with ample time left, exhaustion opens a 3-round rewrite phase
    before the terminal reject, and only rejects if that also makes no progress."""
    a = _agent()
    a.session._left = 3600
    statuses = [asyncio.run(a.syntax_repair_after_tool_round())]
    # 3 stall rounds -> forced repair; 3 forced rounds -> rewrite phase (nudge)
    for _ in range(6):
        statuses.append(asyncio.run(a.syntax_repair_after_tool_round()))
    assert statuses[-1] == "nudge", statuses
    assert a._syntax_rewrite_granted is True
    assert any("SYNTAX REWRITE PHASE" in m["content"] for m in a.messages)
    # 3 more unchanged rewrite rounds -> terminal reject
    for _ in range(3):
        statuses.append(asyncio.run(a.syntax_repair_after_tool_round()))
    assert statuses[-1] == "reject", statuses


def test_syntax_rewrite_phase_not_given_when_time_short():
    a = _agent()
    a.session._left = 600
    statuses = [asyncio.run(a.syntax_repair_after_tool_round())]
    for _ in range(6):
        statuses.append(asyncio.run(a.syntax_repair_after_tool_round()))
    assert statuses[-1] == "reject", statuses
    assert getattr(a, "_syntax_rewrite_granted", False) is False


def test_syntax_bounce_budget_under_prompt_hard_cap():
    a = _agent()
    a.conv_hard_trigger = "prompt"
    a.hc_pass = False
    a.bits = 0
    a.conv_rounds = 10
    a.conv_cap = 10
    st1 = asyncio.run(a.gate_ifc_unresolved_final(
        "Now let me create the solution script.", 600))
    st2 = asyncio.run(a.gate_ifc_unresolved_final(
        "Now let me create the solution script.", 600))
    st3 = asyncio.run(a.gate_ifc_unresolved_final(
        "Now let me create the solution script.", 600))
    assert (st1, st2, st3) == ("nudge", "nudge", "stop"), (
        st1, st2, st3, a.session.logs)
    assert a._syntax_bounces == serve.SYNTAX_BOUNCE_MAX
    assert a.conv_rounds == a.conv_cap - 1, a.conv_rounds
    assert getattr(a, "fatal_bounce_count", 0) in (0, None)
    hc = a.state[serve.HC_STATE_FILE]
    assert hc["syntax_bounces"] == serve.SYNTAX_BOUNCE_MAX, hc
    assert hc["syntax_final_rejected"] is True, hc
    assert hc["plan_only_final_accepted"] is False, hc
    assert any("SYNTAX BOUNCE 1/2" in m["content"] for m in a.messages)
    assert any("SYNTAX BOUNCE 2/2" in m["content"] for m in a.messages)
    assert any("syntax_bounce #2/2" in x for x in a.session.logs)


def test_helper_scripts_prewritten_announced_and_rewrite_short_circuited():
    a = _agent()
    asyncio.run(a.ensure_hc_helpers())
    assert serve.HC_PROBE_SCRIPT in a.state
    assert serve.HC_IFC_RUN_SCRIPT in a.state
    assert serve.HC_MEP_SCRIPT in a.state
    line = a.state_line()
    assert "HELPERS READY" in line and "DO NOT rewrite" in line, line
    helper_path = a.state_path(serve.HC_PROBE_SCRIPT)
    assert helper_path in a.session.files
    out = asyncio.run(a.write_file(
        helper_path, serve.HC_PROBE_PY))
    assert "already exists with identical content" in out, out
    assert a._helper_rewrite_count == 0
    assert a._helper_write_bytes == 0
    assert a._helper_rewrite_blocked_count == 1


def test_unchanged_whole_file_read_returns_digest_notice():
    a = _agent()
    a.session.files["/app/output/large.txt"] = "A" * 2000
    first = asyncio.run(a.read_file("output/large.txt"))
    second = asyncio.run(a.read_file("output/large.txt"))
    assert len(first) == 2000
    assert "unchanged since last read" in second and "sha256=" in second, second
    assert a._read_unchanged_hits == 1


def test_wrap_up_logs_syntax_acceptance_blocked():
    a = _agent()
    a._hc_cap_gate_ran = True
    a.rubric_layer = False
    a.verify_rounds = 0
    a.verify_fails = 0
    a.session._left = 900

    async def hc_gate(force=False):
        return "pass"
    a.hc_gate = hc_gate
    asyncio.run(a.wrap_up_gates())
    logs = "\n".join(a.session.logs)
    assert "verifier: skipped (acceptance_blocked=syntax_final_rejected)" in logs, logs
    assert "deterministic compile" in logs and "solution.py:5" in logs, logs




def test_syntax_mode_bash_whitelist_blocks_bypass():
    a = _agent()
    allowed = [
        "python3 -m py_compile output/solution.py",
        "python3 -m py_compile /app/output/solution.py",
        "cd /app && python3 -m py_compile output/solution.py",
        "cd output && python3 -m py_compile solution.py",
        "cd /app/output && python3 -m py_compile solution.py",
    ]
    blocked = [
        "python3 -m py_compile solution.py",
        "python3 -m py_compile /tmp/evil/solution.py",
        "cd /tmp && python3 -m py_compile solution.py",
        "echo '{}' > hardchecks.json && python3 -m py_compile solution.py",
        "python3 -m py_compile solution.py; touch /tmp/x",
        "python3 -m py_compile solution.py && echo hi",
        "python3 -m py_compile solution.py | tee /tmp/x",
        "python3 -m py_compile solution.py > /tmp/x",
        "cd /app; python3 -m py_compile solution.py",
        "python3 -m py_compile solution.py\necho hi",
        "python3 -m py_compile other.py",
        "python3 -m py_compile ../solution.py",
        "python3 -c \"open('hardchecks.json','w').write('{}')\"",
        "sed -n '1,5p' output/solution.py",
        "python3 -m py_compile solution.py `echo x`",
        "cd /app && echo x > hardchecks.json && python3 -m py_compile solution.py",
    ]
    for cmd in allowed:
        assert asyncio.run(a._syntax_pre_tool_gate(
            "bash", {"command": cmd})) is None, cmd
    for cmd in blocked:
        out = asyncio.run(a._syntax_pre_tool_gate(
            "bash", {"command": cmd}))
        assert out and "syntax_repair_mode active" in out, (cmd, out)


def _cache_agent(files, tool_content):
    a = _agent(files)
    a.prompt_tokens = 500
    a.context_window = 0
    a.finish_margin = 60
    a.compact_at = lambda: 100000
    a.estimate_prompt_tokens = lambda: 100
    msg = {"role": "tool", "tool_call_id": "c1", "content": tool_content}
    a.messages = [
        {"role": "system", "content": "sys"},
        {"role": "user", "content": "task"},
        msg,
    ]
    a.unread = lambda: []
    a.compactions = 0
    a.stream = None
    return a, msg


def test_read_cache_invalidated_after_compact():
    a, _msg = _cache_agent(
        {"/app/output/large.txt": "B" * 2000}, "X" * 2000)
    first = asyncio.run(a.read_file("output/large.txt"))
    assert len(first) == 2000
    ok = asyncio.run(a.compact(force=True))
    assert ok is True
    assert "removed to save context" in a.messages[2]["content"]
    second = asyncio.run(a.read_file("output/large.txt"))
    assert second == "B" * 2000, second[:80]
    assert "unchanged since last read" not in second


def test_read_cache_invalidated_after_cut_unread():
    a, msg = _cache_agent(
        {"/app/output/large.txt": "C" * 2000}, "Y" * 5000)
    a.unread = lambda: [msg]
    first = asyncio.run(a.read_file("output/large.txt"))
    assert len(first) == 2000
    changed = a.cut_unread()
    assert changed is True
    assert len(msg["content"]) < 5000
    second = asyncio.run(a.read_file("output/large.txt"))
    assert second == "C" * 2000, second[:80]
    assert "unchanged since last read" not in second


def test_bash_helper_rewrite_counted():
    a = _agent({"/app/output/solution.py": GOOD})
    asyncio.run(a.ensure_hc_helpers())
    hp = a.state_path(serve.HC_PROBE_SCRIPT)

    async def exec_write(cmd, timeout_sec=120):
        if "hc_probe.py" in cmd:
            a.session.files[hp] = b"# rewritten via bash\n"
        return {"exit_code": 0, "output": ""}

    a.session.exec = exec_write
    before = len(a.session.files[hp])
    out = asyncio.run(a.run_tool(
        "bash", {"command": f"echo '# rewritten via bash' > {hp}"}))
    assert "exit code 0" in out, out
    assert a._helper_rewrite_count == 1, a._helper_rewrite_count
    assert a._helper_write_bytes >= 1
    assert len(a.session.files[hp]) != before




def test_bash_helper_readonly_run_not_counted_as_rewrite():
    a = _agent({"/app/output/solution.py": GOOD})
    asyncio.run(a.ensure_hc_helpers())
    hp = a.state_path(serve.HC_PROBE_SCRIPT)

    async def exec_readonly(cmd, timeout_sec=120):
        return {"exit_code": 0, "output": "ok"}

    a.session.exec = exec_readonly
    out = asyncio.run(a.run_tool(
        "bash", {"command": f"python3 {hp} > /tmp/probe.out"}))
    assert "exit code 0" in out
    assert a._helper_rewrite_count == 0, a._helper_rewrite_count


def test_edit_file_helper_rewrite_counted():
    a = _agent({"/app/output/solution.py": GOOD})
    asyncio.run(a.ensure_hc_helpers())
    hp = a.state_path(serve.HC_PROBE_SCRIPT)
    assert "#!/usr/bin/env python3" in a.session.files[hp].decode()
    out = asyncio.run(a.edit_file(
        hp, "#!/usr/bin/env python3",
        "#!/usr/bin/env python3\n# edited", replace_all=False))
    assert "replaced 1 occurrence" in out, out
    assert a._helper_rewrite_count == 1, a._helper_rewrite_count
    assert a._helper_write_bytes > 0


def _run_reply(text="", calls=None):
    r = serve.Reply()
    r.text = text
    r.finish = "tool_calls" if calls else "stop"
    for i, (name, args) in enumerate(calls or []):
        r.calls[i] = {"id": "c%d" % i, "name": name,
                      "arguments": json.dumps(args),
                      "extra": {}, "function_extra": {}}
    return r


class _RealSession(_FakeSession):
    def __init__(self, workdir):
        super().__init__({}, left=3600)
        self.workdir = workdir
        self.instruction = (
            "Write deliverables to `output/solution.py`. Keep it factual.")
        self.mcp_servers = []
        self.task = None

    async def usage(self, *args):
        pass

    async def exec(self, command, timeout_sec=120):
        import subprocess
        p = subprocess.run(["bash", "-c", command], cwd=self.workdir,
                           capture_output=True, text=True,
                           timeout=timeout_sec)
        return {"exit_code": p.returncode, "output": p.stdout + p.stderr,
                "truncated": False, "timed_out": False}

    async def read_file(self, path):
        p = pathlib.Path(path)
        return p.read_bytes()

    async def write_file(self, path, data, append=False):
        p = pathlib.Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        if isinstance(data, str):
            data = data.encode()
        with open(p, "ab" if append else "wb") as fh:
            fh.write(data)
        return p.stat().st_size


def test_real_agent_run_syntax_mode_main_loop_regression():
    """B2: real Agent.run() main-loop check (not a fake-Agent unit stub).

    Round 1: py_compile fails on launch line 606-shaped SyntaxError.
    Rounds 2-3: run_tool blocks hardchecks.json and helper writes (0 files).
    Round 4: direct write_file of solution.py fixes compile and clears mode.
    Round 5: final summary completes the loop.
    """
    import tempfile
    old = (serve.STATE_DIR, serve.HARDCHECK_ENABLED, serve.HC_ROUNDS)
    with tempfile.TemporaryDirectory() as td:
        outdir = os.path.join(td, "output")
        os.makedirs(outdir)
        sol = os.path.join(outdir, "solution.py")
        with open(sol, "w") as fh:
            fh.write("def f():\n    return mcdir(m, (-1.0, 0.0, 0.0)))\n")
        sess = _RealSession(td)
        serve.STATE_DIR = os.path.join(td, "state")
        os.makedirs(serve.STATE_DIR, exist_ok=True)
        serve.HARDCHECK_ENABLED = True
        serve.HC_ROUNDS = 1
        try:
            ag = serve.Agent(sess)
            ag.rubric_layer = False
            ag.grading_kind = "checks"
            ag.final_selfcheck_done = True

            async def ok_deliv(*_a, **_k):
                return True, ""
            ag.check_deliverables = ok_deliv
            calls = {"auto": 0, "none": 0}
            helper = os.path.join(serve.STATE_DIR, serve.HC_PROBE_SCRIPT)
            hard = os.path.join(serve.STATE_DIR, "hardchecks.json")

            async def complete(tool_choice=None, reserve=0, head=""):
                if tool_choice == "none":
                    calls["none"] += 1
                    return _run_reply("Delivered output/solution.py; verified.")
                calls["auto"] += 1
                n = calls["auto"]
                if n == 1:
                    return _run_reply("", [("bash", {
                        "command": "python3 -m py_compile output/solution.py"})])
                if n == 2:
                    return _run_reply("", [("write_file", {
                        "path": hard, "content": "{}"})])
                if n == 3:
                    return _run_reply("", [("write_file", {
                        "path": helper, "content": "hacked"})])
                if n == 4:
                    return _run_reply("", [("write_file", {
                        "path": "output/solution.py", "content": GOOD})])
                return _run_reply("Delivered output/solution.py; verified.")

            ag.complete = complete
            result = asyncio.run(ag.run())
            assert "Delivered output/solution.py" in result, result
            assert not os.path.exists(hard), "hardchecks.json must not be written"
            with open(helper) as fh:
                assert fh.read() == serve.HC_PROBE_PY
            with open(sol) as fh:
                assert fh.read() == GOOD
            assert ag._helper_rewrite_count == 0
            assert ag._syntax_repair_mode is False
            joined = "\n".join(m.get("content", "") for m in ag.messages
                                if isinstance(m.get("content"), str))
            assert "syntax_repair_mode active" in joined
            assert "blocked write_file" in joined
            assert any("syntax_repair_mode blocked tool=write_file" in x
                       for x in sess.logs), sess.logs[-10:]
            assert calls["auto"] <= 5, calls
        finally:
            (serve.STATE_DIR, serve.HARDCHECK_ENABLED,
             serve.HC_ROUNDS) = old


if __name__ == "__main__":
    for _n, _f in sorted(list(globals().items())):
        if _n.startswith("test_") and callable(_f):
            _f()
    print("P1-56 syntax repair mode tests OK")
