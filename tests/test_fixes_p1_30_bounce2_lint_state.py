"""P1-30: fatal bounce x2 + hash guard, STEP lint, state isolation, cap non-force.

(a) convergence fatal bounce max 2; second requires a changed deliverable
    snapshot; hard caps and low time never bounce.
(b) analyze_ifc catches duplicate entity ids, missing trailing semicolons and
    bare `#` references (C_IFC_BAD).
(c) per-run unguessable PLE state dir; non-force gate at convergence cap.
(d) ifc_run probe computes ifc_building_bodies (C_IFC_NO_BODY on script path).
"""
import asyncio
import json
import os
import subprocess
import sys
import tempfile
import types

os.environ.setdefault("MODEL_NAME", "deepseek-ai/DeepSeek-V3.2")
os.environ.setdefault("MODEL_BASE_URL", "https://example.invalid/v1")
os.environ.setdefault("MODEL_API_KEY", "dummy")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import serve  # noqa: E402
import test_fixes_p0_2_ifc_precheck as p02  # noqa: E402


def _agent(snapshot, left=600, conv_cap=3):
    a = serve.Agent.__new__(serve.Agent)
    a.convergence = True
    a.fatal_bounce_done = False
    a.fatal_bounce_count = 0
    a.fatal_bounce_digest = ""
    a.hc_round = serve.HC_ROUNDS
    a.hc_last_round = None
    a.hc_pass = False
    a.hc_log = []
    a.hc_snapshot = snapshot
    a.hc_contract = {}
    a.messages = []
    a.bits = 0
    a.conv_rounds = conv_cap
    a.conv_cap = conv_cap
    a.conv_hard_trigger = ""
    logs = []

    async def log(msg):
        logs.append(msg)

    async def save():
        pass

    a.session = types.SimpleNamespace(time_left=lambda: left, log=log)
    a.save_hc_state = save
    a.state_line = lambda: "[state]"

    async def contract():
        a.hc_snapshot = snapshot
        return ["C_SOLUTION_CRASH: `solution.py` rc=1"], {"files": [], "codes": ["C_SOLUTION_CRASH"]}

    async def register(_spec):
        return [], {"rows": 1, "verified": 1, "wrong": 0, "precision_est": 1.0}

    async def conflict():
        return [], {"items": [], "warnings": []}

    a.hc_contract_check = contract
    a.hc_register_check = register
    a.hc_conflict_check = conflict
    a.logs = logs
    return a


def _snap(sha):
    return {"files": {"model.ifc": {"sha256": sha, "size": 12}}}


def test_bounce_twice_with_changed_snapshot():
    snap = _snap("a" * 64)
    a = _agent(snap)
    assert asyncio.run(a.hc_gate()) == "bounce", a.logs
    assert a.fatal_bounce_count == 1 and a.fatal_bounce_done is True
    assert any("convergence fatal bounce (once)" in s for s in a.logs), a.logs
    n = len(a.messages)
    # same bytes -> second fatal defect is log-only, not a bounce
    assert asyncio.run(a.hc_gate()) == "pass", a.logs
    assert a.fatal_bounce_count == 1 and len(a.messages) == n
    assert any("unchanged" in s for s in a.logs), a.logs
    # changed deliverable -> second (final) bounce allowed
    snap["files"]["model.ifc"]["sha256"] = "b" * 64
    assert asyncio.run(a.hc_gate()) == "bounce", a.logs
    assert a.fatal_bounce_count == 2 and len(a.messages) == n + 1
    assert any("convergence fatal bounce (2/2)" in s for s in a.logs), a.logs
    # third attempt never bounces
    snap["files"]["model.ifc"]["sha256"] = "c" * 64
    assert asyncio.run(a.hc_gate()) == "pass", a.logs
    assert a.fatal_bounce_count == 2 and len(a.messages) == n + 1


def test_bounce_guards():
    # hard prompt cap active -> no bounce
    a = _agent(_snap("d" * 64))
    a.cum_prompt_tokens = 12_000_000
    a.cum_completion_tokens = 0
    a.conv_hard_trigger = "prompt"
    assert asyncio.run(a.hc_gate()) == "pass", a.logs
    assert a.fatal_bounce_count == 0 and not a.messages
    assert any("hard cap" in s for s in a.logs), a.logs
    # low time -> no bounce
    b = _agent(_snap("e" * 64), left=serve.FATAL_BOUNCE_MIN_SECONDS - 1)
    assert asyncio.run(b.hc_gate()) in ("pass", "skip")
    assert b.fatal_bounce_count == 0 and not b.messages
    # force=True logs only and consumes no bounce
    c = _agent(_snap("f" * 64))
    assert asyncio.run(c.hc_gate(force=True)) == "pass"
    assert c.fatal_bounce_count == 0 and not c.messages
    assert serve.HC_FATAL_BOUNCE_MAX == 2


def test_cap_non_force_bounce():
    snap = _snap("1" * 64)
    a = _agent(snap, conv_cap=3)
    assert asyncio.run(a.hc_conv_cap_check()) is True
    assert a.fatal_bounce_count == 1 and len(a.messages) == 1
    snap["files"]["model.ifc"]["sha256"] = "2" * 64
    assert asyncio.run(a.hc_conv_cap_check()) is True
    assert a.fatal_bounce_count == 2 and len(a.messages) == 2
    assert asyncio.run(a.hc_conv_cap_check()) is False
    assert len(a.messages) == 2
    # cost-cap convergence (cap 0) never bounces
    b = _agent(_snap("3" * 64), conv_cap=0)
    assert asyncio.run(b.hc_conv_cap_check()) is False and not b.messages
    # When no fatal bounce is left (count == max), wrap_up_gates must still
    # run the log-only force gate instead of silently skipping it (QA R168).
    c = _agent(_snap("4" * 64), conv_cap=3)
    c.verify_rounds = 0
    c.verify_fails = 0
    c.rubric_layer = False
    c.deliverables = []
    c.fatal_bounce_count = serve.HC_FATAL_BOUNCE_MAX
    c.hc_pass = False
    r = asyncio.run(c.wrap_up_gates(allow_fatal_bounce=True))
    assert r is False, c.logs
    assert any(s.startswith("v4 hc: convergence mode - ") for s in c.logs), c.logs
    # Low time: non-force gate is not used; force gate logs (if time allows).
    d = _agent(_snap("5" * 64), conv_cap=3, left=serve.FATAL_BOUNCE_MIN_SECONDS - 1)
    d.verify_rounds = 0
    d.verify_fails = 0
    d.rubric_layer = False
    d.deliverables = []
    d.hc_pass = False
    r = asyncio.run(d.wrap_up_gates(allow_fatal_bounce=True))
    assert r is False and not d.messages, d.logs
    src = open(os.path.join(ROOT, "serve.py")).read()
    seg = src[src.index("if self.conv_rounds >= self.conv_cap:"):]
    assert "await self.wrap_up_gates(allow_fatal_bounce=True)" in seg[:200]
    assert seg.index("wrap_up_gates(allow_fatal_bounce=True)") < seg.index("self.finish")


def test_step_lint():
    good = p02.serve_analyze(p02.GOOD_IFC)
    assert good["ifc_dup_entity_id_n"] == 0, good
    assert not good["ifc_missing_semicolon_line"], good
    assert not good["ifc_bare_hash_line"], good
    spec = {"archive": None, "files": [{"name": "model.ifc", "ext": ".ifc", "role": "ifc"}]}
    assert serve.validate_contract(spec, {"files": {"model.ifc": good}}) == []

    # duplicate #11 entity id
    dup = p02.GOOD_IFC.replace(
        "#11=IFCSHAPEREPRESENTATION(#7,'Body','BoundingBox',(#9));",
        "#11=IFCSHAPEREPRESENTATION(#7,'Body','BoundingBox',(#9));\n"
        "#11=IFCSHAPEREPRESENTATION(#7,'Body','BoundingBox',(#9));")
    rec = p02.serve_analyze(dup)
    assert rec["ifc_dup_entity_id_n"] == 1 and rec["ifc_dup_entity_ids"] == [11], rec
    d = serve.validate_contract(spec, {"files": {"model.ifc": rec}})
    assert any(x.startswith("C_IFC_BAD:") and "重复实体号 #11" in x for x in d), d

    # missing trailing semicolon
    miss = p02.GOOD_IFC.replace(
        "#5=IFCBUILDING('0000000000000000000003',$,'hall1',$,$,#14,#10,$,$);",
        "#5=IFCBUILDING('0000000000000000000003',$,'hall1',$,$,$,#10,$,$)")
    rec = p02.serve_analyze(miss)
    assert rec["ifc_missing_semicolon_line"] > 0, rec
    d = serve.validate_contract(spec, {"files": {"model.ifc": rec}})
    assert any(x.startswith("C_IFC_BAD:") and "缺结尾 `;`" in x for x in d), d

    # bare `#` reference
    bare = p02.GOOD_IFC.replace("(#9));", "(#));")
    rec = p02.serve_analyze(bare)
    assert rec["ifc_bare_hash_line"] > 0, rec
    d = serve.validate_contract(spec, {"files": {"model.ifc": rec}})
    assert any(x.startswith("C_IFC_BAD:") and "裸 `#`" in x for x in d), d


def test_state_dir_isolation():
    assert serve.STATE_DIR != "/tmp/ple"
    assert serve.STATE_DIR.startswith("/tmp/ple-"), serve.STATE_DIR
    env = dict(os.environ)
    env.pop("PLE_STATE_DIR", None)
    outs = []
    for _ in range(2):
        r = subprocess.run([sys.executable, "-c", "import serve; print(serve.STATE_DIR)"],
                           cwd=ROOT, env=env, capture_output=True, text=True, timeout=60)
        assert r.returncode == 0, r.stderr[-200:]
        outs.append(r.stdout.strip())
    assert outs[0] != outs[1] and outs[0].startswith("/tmp/ple-"), outs


def test_ifc_run_building_bodies():
    try:
        import ifcopenshell  # noqa: F401
    except Exception:
        print("  (ifcopenshell absent, skipped)")
        return
    import textwrap
    no_body = p02.GOOD_IFC.replace(
        "#5=IFCBUILDING('0000000000000000000003',$,'hall1',$,$,#14,#10,$,$);",
        "#5=IFCBUILDING('0000000000000000000003',$,'hall1',$,$,#14,$,$,$);").replace(
        "#6=IFCBUILDING('0000000000000000000004',$,'hall2',$,$,#14,#15,$,$);",
        "#6=IFCBUILDING('0000000000000000000004',$,'hall2',$,$,#14,$,$,$);").replace(
        "#10=IFCPRODUCTDEFINITIONSHAPE($,$,(#11));\n", "").replace(
        "#11=IFCSHAPEREPRESENTATION(#7,'Body','BoundingBox',(#9));\n", "").replace(
        "#15=IFCPRODUCTDEFINITIONSHAPE($,$,(#16));\n", "").replace(
        "#16=IFCSHAPEREPRESENTATION(#7,'Body','BoundingBox',(#9));\n", "")
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "output"))
        with open(os.path.join(td, "output", "solution.py"), "w") as f:
            f.write(textwrap.dedent("""
                import sys
                open(sys.argv[1], "w").write(%r)
            """ % no_body))
        ir = p02._run_ifc_probe(td, {"script": "output/solution.py", "timeout": 30})
        assert ir.get("ifc_building_bodies") == 0, ir
        dd = serve._hc_ifc_run_defects(ir)
        assert any(x.startswith("C_IFC_NO_BODY:") for x in dd), dd
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "output"))
        with open(os.path.join(td, "output", "solution.py"), "w") as f:
            f.write(textwrap.dedent("""
                import sys
                open(sys.argv[1], "w").write(%r)
            """ % p02.GOOD_IFC))
        ir = p02._run_ifc_probe(td, {"script": "output/solution.py", "timeout": 30})
        assert ir.get("ifc_building_bodies") == 2, ir
        assert serve._hc_ifc_run_defects(ir) == [], serve._hc_ifc_run_defects(ir)


def main():
    test_bounce_twice_with_changed_snapshot()
    test_bounce_guards()
    test_cap_non_force_bounce()
    test_step_lint()
    test_state_dir_isolation()
    test_ifc_run_building_bodies()
    print("ok")


if __name__ == "__main__":
    main()
