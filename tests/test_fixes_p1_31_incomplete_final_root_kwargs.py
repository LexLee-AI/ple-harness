"""P1-31 (batch U2 mep/offset): dangling 'Let me rewrite:' final + root kwargs.

U2 showed two failure modes after the convergence fatal bounces were spent:
(1) the worker's last no-tool-call reply was an unfinished action sentence
    ("Let me rewrite:") and serve accepted it as the final answer while
    solution.py still crashed;
(2) `ifcopenshell.api.root.create_entity(model, ifc_class=..., location=...)`
    raises TypeError (fixed signature: ifc_class/predefined_type/name), which
    the P1-28 API lint did not flag.
"""
import asyncio
import json
import os
import subprocess
import sys
import tempfile

os.environ.setdefault("MODEL_NAME", "deepseek-ai/DeepSeek-V3.2")
os.environ.setdefault("MODEL_BASE_URL", "https://example.invalid/v1")
os.environ.setdefault("MODEL_API_KEY", "dummy")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import serve  # noqa: E402


def _nudge_agent(left=600, margin=60):
    a = serve.Agent.__new__(serve.Agent)
    a.messages = []
    a.finish_margin = margin
    logs = []

    async def log(msg):
        logs.append(msg)

    async def save():
        pass

    import types
    a.session = types.SimpleNamespace(time_left=lambda: left, log=log)
    a.save_hc_state = save
    a.state_line = lambda: "[state] bits=deliverable"
    a.logs = logs
    return a


def test_incomplete_final_detection():
    mep = ("I see the issue - `ifcopenshell.api.root.create_entity` has a "
           "limited signature (only file, ifc_class, predefined_type, name). "
           "I need to use `model.create_entity` directly for most entities. "
           "Let me rewrite:")
    off = ("Now I understand the API. Let me rewrite the entire solution.py "
           "with correct ifcopenshell 0.8.5 API usage:")
    a = serve.Agent.__new__(serve.Agent)
    assert a.incomplete_final_candidate(mep), mep
    assert "Let me rewrite" in a.incomplete_final_candidate(mep)
    assert a.incomplete_final_candidate(off), off
    assert a.incomplete_final_candidate("好的，让我重写："), "zh cue"
    # Ordinary final summaries must not be nudged.
    assert a.incomplete_final_candidate(
        "Delivered solution.py and model.ifc; all checks passed.") == ""
    assert a.incomplete_final_candidate(
        "Deliverables:\n- output/solution.py\n- output/model.ifc") == ""
    assert a.incomplete_final_candidate(
        "Summary: fixed the placement and reran the probe; rc=0.") == ""
    assert a.incomplete_final_candidate("") == ""
    assert a.incomplete_final_candidate("Let me rewrite " + "x" * 2500) == ""
    # P1-32: period-terminated repair promises (batch V kit0 final line).
    vkit0 = ("Now I understand the issue. The `IfcObjectPlacement` must be "
             "created as `IfcLocalPlacement` first, then `RelativePlacement` "
             "is set separately. Let me fix this.")
    assert a.incomplete_final_candidate(vkit0), vkit0
    assert a.incomplete_final_candidate("I'll rewrite solution.py now."), "will rewrite"
    assert a.incomplete_final_candidate("我来修复这个问题。"), "zh fix"
    assert a.incomplete_final_candidate("Let me just fix this."), "just fix"
    # False positives must stay out.
    assert a.incomplete_final_candidate(
        "All checks passed. Let me know if you need anything else.") == ""
    assert a.incomplete_final_candidate(
        "You can let me know your preferred format.") == ""
    assert a.incomplete_final_candidate(
        "The verifier now sees rc=0; I will note this in the memo.") == ""


def test_nudge_incomplete_final():
    a = _nudge_agent()
    msg = "Now I understand the API. Let me rewrite the entire solution.py:"
    assert asyncio.run(a.nudge_incomplete_final(msg, 600)) is True
    assert len(a.messages) == 1
    c = a.messages[0]["content"]
    assert "[harness gate]" in c and "not a final answer" in c.lower(), c
    assert "call the needed tool" in c and "Let me rewrite" in c, c
    assert a.logs and "incomplete final answer nudge #1" in a.logs[0], a.logs
    for i in range(serve.INCOMPLETE_FINAL_NUDGES - 1):
        assert asyncio.run(a.nudge_incomplete_final(msg, 600)) is True
    assert len(a.messages) == serve.INCOMPLETE_FINAL_NUDGES
    assert asyncio.run(a.nudge_incomplete_final(msg, 600)) is False
    assert len(a.messages) == serve.INCOMPLETE_FINAL_NUDGES
    # Low time: no nudge (the finish path must run).
    b = _nudge_agent(left=30, margin=60)
    assert asyncio.run(b.nudge_incomplete_final(msg, 30)) is False
    assert not b.messages
    # Normal summary: no nudge.
    c = _nudge_agent()
    assert asyncio.run(c.nudge_incomplete_final(
        "Delivered output/solution.py; verifier rc=0.", 600)) is False
    assert not c.messages
    # The nudge must run before the final-answer return in run().
    src = open(os.path.join(ROOT, "serve.py")).read()
    seg = src[src.index("if await self.nudge_incomplete_final(text, left):"):]
    assert seg.index("nudge_incomplete_final") < seg.index("if visible(reply.text)")
    assert serve.INCOMPLETE_FINAL_NUDGES >= 1


def test_cap_fatal_repair():
    def _cap_agent(left=600, defects=None, trigger="", cap=30):
        a = _nudge_agent(left=left)
        a.convergence = True
        a.conv_hard_trigger = trigger
        a.conv_cap = cap
        a.conv_rounds = cap
        a.hc_round = serve.HC_ROUNDS
        a.hc_last_round = None
        a.hc_pass = False
        a.hc_log = []
        a.hc_last = {"round": a.hc_round, "defects": defects or [],
                     "codes": [d.split(":", 1)[0] for d in defects or []]}
        a.bits = 0
        a.deliverables = []
        return a

    a = _cap_agent(defects=["C_SOLUTION_CRASH: `solution.py` rc=1"])
    rounds = serve.CAP_FATAL_REPAIR_ROUNDS
    turns = serve.CAP_FATAL_REPAIR_TURNS
    closing = serve.CAP_FATAL_REPAIR_CLOSING_TURNS
    assert rounds >= 1 and turns >= 4 and closing >= 1, (rounds, turns, closing)
    for i in range(1, rounds + 1):
        assert asyncio.run(a.cap_fatal_repair()) is True, a.logs
        assert a.conv_rounds == 30 - turns - closing, a.conv_rounds
        assert len(a.messages) == i
        m = a.messages[-1]["content"]
        assert f"Repair cycle {i}/{rounds}" in m, m
        assert f"{turns} consecutive tool turns" in m, m
        assert "tool results returned to you between turns" in m, m
        assert f"{closing} closing turn" in m, m
        assert "standalone `python3 <<` API-probe" in m, m
        assert "do NOT rewrite the whole file from scratch" in m, m
        assert "If the deliverable file is missing (C_MISSING_FILE)" in m, m
        assert "C_SOLUTION_CRASH" in m and "targeted edit" in m, m
        assert any(f"convergence cap fatal repair cycle {i}/{rounds} ({turns} tool turns + {closing} closing)" in s
                   for s in a.logs), a.logs
        if i < rounds:
            assert a._cap_repair_done is False
        else:
            assert a._cap_repair_done is True
    # all bounded cycles spent -> finish path
    assert asyncio.run(a.cap_fatal_repair()) is False
    assert len(a.messages) == rounds
    assert len([x for x in a.hc_log if x.get("event") == "cap_repair"]) == rounds
    assert all(x.get("turns") == turns for x in a.hc_log
               if x.get("event") == "cap_repair")
    # non-fatal only -> no repair round
    b = _cap_agent(defects=["R_FORMAT: too many rows"])
    assert asyncio.run(b.cap_fatal_repair()) is False and not b.messages
    # hard token/cost convergence never enters this path
    c = _cap_agent(defects=["C_BAD_DXF: bad"], trigger="prompt")
    assert asyncio.run(c.cap_fatal_repair()) is False and not c.messages
    d = _cap_agent(defects=["C_BAD_DXF: bad"], trigger="cost", cap=0)
    assert asyncio.run(d.cap_fatal_repair()) is False and not d.messages
    # low time -> straight to finish
    e = _cap_agent(left=serve.FATAL_BOUNCE_MIN_SECONDS - 1,
                   defects=["C_BAD_DXF: bad"])
    assert asyncio.run(e.cap_fatal_repair()) is False and not e.messages
    # Called in the convergence-cap branch before finish().
    src = open(os.path.join(ROOT, "serve.py")).read()
    seg = src[src.index("if self.conv_rounds >= self.conv_cap:"):]
    assert "await self.cap_fatal_repair()" in seg[:600], seg[:600]
    assert seg.index("await self.cap_fatal_repair()") < seg.index("finish_cap_with_nudge(")


def test_root_create_entity_kwargs_lint():
    d = serve._hc_ifc_run_defects({
        "script": "output/solution.py", "ok": False, "rc": 1, "sec": 0.4,
        "stderr_tail": "TypeError: create_entity() got an unexpected keyword argument 'location'",
        "bad_ifc_api": [[175, "root_create_entity_kwarg", "location", ""]],
    })
    assert len(d) == 1 and d[0].startswith("C_SOLUTION_CRASH:"), d
    assert "第 175 行 ifcopenshell.api.root.create_entity 不接受 `location`" in d[0], d[0]
    h = serve.HC_IFC_API_HINT
    assert "never pass `location`, `axis`, `ref_direction`" in h
    assert "root.create_entity(m, ifc_class='IfcAxis2Placement3D', location=...)" in h

    try:
        import ifcopenshell  # noqa: F401
        import ifcopenshell.api  # noqa: F401
    except Exception:  # pylint: disable=broad-except
        print("  (ifcopenshell absent; real probe skipped)")
        return

    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "output"))
        open(os.path.join(td, "output", "solution.py"), "w").write(
            "import sys\n"
            "import ifcopenshell\n"
            "import ifcopenshell.api.root\n"
            "m = ifcopenshell.file(schema='IFC4')\n"
            "ifcopenshell.api.root.create_entity(m, ifc_class='IfcAxis2Placement3D',\n"
            "                                    location=(150.0, 150.0, 1500.0),\n"
            "                                    axis=(0.0, 0.0, 1.0))\n"
            "m.write(sys.argv[1])\n")
        cfg = {"script": "output/solution.py", "timeout": 30,
               "expect_ifc": False, "out": os.path.join(td, "out.json")}
        env = dict(os.environ, PLE_HC_IN=json.dumps(cfg))
        r = subprocess.run([sys.executable, "-c", serve.HC_IFC_RUN_PY], cwd=td,
                           env=env, capture_output=True, text=True, timeout=120)
        assert r.returncode == 0, r.stderr[-500:]
        ir = json.load(open(cfg["out"]))["ifc_run"]
        assert ir["rc"] != 0, ir
        api = ir.get("bad_ifc_api") or []
        kinds = {(x[1], x[2]) for x in api}
        assert ("root_create_entity_kwarg", "location") in kinds, api
        assert ("root_create_entity_kwarg", "axis") in kinds, api

    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "output"))
        open(os.path.join(td, "output", "solution.py"), "w").write(
            "import sys\n"
            "import ifcopenshell\n"
            "import ifcopenshell.api.root\n"
            "m = ifcopenshell.file(schema='IFC4')\n"
            "if False:\n"
            "    ifcopenshell.api.root.create_entity(m, ifc_class='IfcProject', name='P')\n")
        cfg = {"script": "output/solution.py", "timeout": 30,
               "expect_ifc": False, "out": os.path.join(td, "out.json")}
        env = dict(os.environ, PLE_HC_IN=json.dumps(cfg))
        r = subprocess.run([sys.executable, "-c", serve.HC_IFC_RUN_PY], cwd=td,
                           env=env, capture_output=True, text=True, timeout=120)
        assert r.returncode == 0, r.stderr[-500:]
        ir = json.load(open(cfg["out"]))["ifc_run"]
        assert not ir.get("bad_ifc_api"), ir


def main():
    test_incomplete_final_detection()
    test_nudge_incomplete_final()
    test_cap_fatal_repair()
    test_root_create_entity_kwargs_lint()
    print("ok")


if __name__ == "__main__":
    main()