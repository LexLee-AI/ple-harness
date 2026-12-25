"""P1-34: closing repair turn + copyable IfcLocalPlacement/IfcExtrudedAreaSolid
templates + static PlacementRelTo lint (batch X mep/offset)."""
import asyncio
import json
import os
import subprocess
import sys
import tempfile
import types

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import serve  # noqa: E402


def test_templates_in_fix_prompt():
    p = serve.hc_fix_prompt(
        ["C_SOLUTION_CRASH: `solution.py` rc=1; TypeError PlacementRelTo"], 2, 2)
    for s in (
        "COPYABLE IFC4 templates",
        "m.create_entity('IfcLocalPlacement', PlacementRelTo=None",
        "PlacementRelTo=None (bare None, NO quotes)",
        "Never quote None",
        "PlacementRelTo=parent.ObjectPlacement",
        'PlacementRelTo="$"',
        "IfcLocalPlacement entity",
        "m.create_entity('IfcExtrudedAreaSolid', SweptArea=profile",
        "ExtrudedDirection=m.create_entity('IfcDirection'",
        "Depth=float(h)",
        "IfcRectangleProfileDef",
        "XDim=float(w), YDim=float(d)",
        "IfcProductDefinitionShape",
        "import ifcopenshell.guid` (or any `import ifcopenshell...`) inside a function",
        "UnboundLocalError",
    ):
        assert s in p, s
    assert 'PlacementRelTo="None"' not in p, "ambiguous quoted None example"
    q = serve.hc_fix_prompt(["C_BAD_DOCX: bad zip"], 1, 2)
    assert "COPYABLE IFC4 templates" not in q


def test_placement_relto_static_lint():
    src = (
        "import ifcopenshell\n"
        "import ifcopenshell.api.root\n"
        "def build(m):\n"
        "    project = ifcopenshell.api.root.create_entity(m, ifc_class='IfcProject', name='P')\n"
        "    proj = project\n"
        "    bad1 = m.create_entity('IfcLocalPlacement', RelativePlacement=ax, PlacementRelTo=proj)\n"
        "    bad2 = m.create_entity('IfcLocalPlacement', RelativePlacement=ax, PlacementRelTo='$')\n"
        "    ok1 = m.create_entity('IfcLocalPlacement', RelativePlacement=ax, PlacementRelTo=None)\n"
        "    ok2 = m.create_entity('IfcLocalPlacement', RelativePlacement=ax, PlacementRelTo=parent.ObjectPlacement)\n"
    )
    try:
        import ifcopenshell  # noqa: F401
        import ifcopenshell.api  # noqa: F401
    except Exception:  # pylint: disable=broad-except
        print("  (ifcopenshell absent; real probe skipped)")
        return
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "output"))
        open(os.path.join(td, "output", "solution.py"), "w").write(src)
        cfg = {"script": "output/solution.py", "timeout": 30,
               "expect_ifc": False, "out": os.path.join(td, "out.json")}
        env = dict(os.environ, PLE_HC_IN=json.dumps(cfg))
        r = subprocess.run([sys.executable, "-c", serve.HC_IFC_RUN_PY], cwd=td,
                           env=env, capture_output=True, text=True, timeout=120)
        assert r.returncode == 0, r.stderr[-500:]
        ir = json.load(open(cfg["out"]))["ifc_run"]
    api = ir.get("bad_ifc_api") or []
    kinds = {(x[0], x[1], x[2]) for x in api}
    assert (6, "placement_rel_to_not_placement", "IfcProject") in kinds, api
    assert (7, "placement_rel_to_literal", "$") in kinds, api
    assert not any(x[0] in (8, 9) for x in api), api
    sections = serve._hc_ifc_scan_sections({"bad_ifc_api": api})
    text = "\n".join("\n".join(bits) for _label, bits in sections)
    assert "PlacementRelTo" in text and "parent.ObjectPlacement" in text, text



def test_local_import_shadow_static_lint():
    src = (
        "import ifcopenshell\n"
        "def create_ifc_model():\n"
        "    model = ifcopenshell.file(schema='IFC4')\n"
        "    x = 1\n"
        "    import ifcopenshell.guid\n"
        "    g = ifcopenshell.guid.new()\n"
        "\n"
        "def ok_after():\n"
        "    import ifcopenshell.guid\n"
        "    return ifcopenshell.guid.new()\n"
        "\n"
        "def no_global_use():\n"
        "    import ifcopenshell.guid\n"
        "    return 1\n"
        "\n"
        "def nested_shadow():\n"
        "    def inner():\n"
        "        v = ifcopenshell.file()\n"
        "        import ifcopenshell.guid\n"
        "        return v\n"
        "    return inner\n"
    )
    try:
        import ifcopenshell  # noqa: F401
        import ifcopenshell.api  # noqa: F401
    except Exception:  # pylint: disable=broad-except
        print("  (ifcopenshell absent; real probe skipped)")
        return
    with tempfile.TemporaryDirectory() as td:
        os.makedirs(os.path.join(td, "output"))
        open(os.path.join(td, "output", "solution.py"), "w").write(src)
        cfg = {"script": "output/solution.py", "timeout": 30,
               "expect_ifc": False, "out": os.path.join(td, "out.json")}
        env = dict(os.environ, PLE_HC_IN=json.dumps(cfg))
        r = subprocess.run([sys.executable, "-c", serve.HC_IFC_RUN_PY], cwd=td,
                           env=env, capture_output=True, text=True, timeout=120)
        assert r.returncode == 0, r.stderr[-500:]
        ir = json.load(open(cfg["out"]))["ifc_run"]
    api = ir.get("bad_ifc_api") or []
    kinds = {(x[0], x[1], x[2]) for x in api}
    assert (5, "ifc_local_import_shadow", "ifcopenshell") in kinds, api
    assert (19, "ifc_local_import_shadow", "ifcopenshell") in kinds, api
    assert not any(x[0] in (9, 13) for x in api), api
    sections = serve._hc_ifc_scan_sections({"bad_ifc_api": api})
    text = "\n".join("\n".join(bits) for _label, bits in sections)
    assert "函数内 import 把 `ifcopenshell` 变局部变量" in text, text
    assert "移到模块顶层" in text, text


def test_cap_finish_nudge_integration():
    def _agent(summary, left=600, trigger="", cap=30):
        a = serve.Agent.__new__(serve.Agent)
        a.messages = []
        a.finish_margin = 60
        a.conv_cap = cap
        a.conv_rounds = cap
        a.conv_hard_trigger = trigger
        a._incomplete_final_nudges = 0
        a._cap_finish_nudges = 0
        a.bits = 0
        a.ledger = None
        a._da_cache = {}
        logs, calls = [], []

        async def log(msg):
            logs.append(msg)

        async def save():
            pass

        async def ensure_deliverable(_text):
            pass

        async def complete(tool_choice=None, reserve=0, head=""):
            calls.append(tool_choice)
            return types.SimpleNamespace(text=summary)

        a.session = types.SimpleNamespace(time_left=lambda: left, log=log,
                                          final_message="")
        a.save_hc_state = save
        a.ensure_deliverable = ensure_deliverable
        a.complete = complete
        a.state_line = lambda: "[state] bits=deliverable"
        return a, logs, calls

    # Real finish() returns a plan-only summary -> nudge + one recovery turn.
    a, logs, calls = _agent("Let me rewrite the entire solution.py with the fixes:")
    text, nudged = asyncio.run(a.finish_cap_with_nudge("cap reached"))
    assert nudged is True and text.startswith("Let me rewrite"), (text, nudged)
    assert calls == ["none"], calls
    assert any("Stop working now" in m["content"] for m in a.messages), a.messages
    assert any("[harness gate]" in m["content"]
               and "call the needed tool" in m["content"]
               for m in a.messages), a.messages
    assert [m["role"] for m in a.messages] == ["user", "assistant", "user"], a.messages
    assert a.messages[1]["content"].startswith("Let me rewrite"), a.messages[1]
    assert a.conv_rounds == 29, a.conv_rounds
    assert any("incomplete final answer nudge #1" in x for x in logs), logs
    # CAP_FINISH_NUDGES=1 and P1-47: a still plan-only reply after nudge #1
    # gets exactly one extra bounded nudge (total 2), then the cap path stops.
    assert serve.CAP_FINISH_NUDGES == 1, serve.CAP_FINISH_NUDGES
    assert a._cap_finish_nudges == 1, a._cap_finish_nudges
    a.conv_rounds = 30
    assert asyncio.run(a.finish_cap_with_nudge("cap reached"))[1] is True
    assert a._cap_finish_nudges == 2 and a.conv_rounds == 29, (
        a._cap_finish_nudges, a.conv_rounds)
    a.conv_rounds = 30
    assert asyncio.run(a.finish_cap_with_nudge("cap reached"))[1] is False
    assert a.conv_rounds == 30 and len(calls) == 3, (a.conv_rounds, calls)
    assert any("plan_only_final_accepted=1" in x for x in logs), logs
    # P1-42: hard caps use the same bounded cap-finish nudge path (no skip).
    b, blogs, bcalls = _agent(
        "Let me rewrite the entire solution.py with the fixes:",
        trigger="prompt", cap=0)
    assert asyncio.run(b.finish_cap_with_nudge("hard cap"))[1] is True
    assert b._cap_finish_nudges == 1 and bcalls == ["none"], (b._cap_finish_nudges, bcalls)
    assert any("[harness gate]" in m["content"] for m in b.messages), b.messages
    assert any("hard_cap_active=1" in x and "nudges=1" in x for x in blogs), blogs
    # normal final summary passes through
    c, _clogs, ccalls = _agent("Delivered solution.py; all checks rc=0.")
    text, nudged = asyncio.run(c.finish_cap_with_nudge("cap"))
    assert nudged is False and text.startswith("Delivered"), (text, nudged)
    assert not any("[harness gate]" in m["content"] for m in c.messages), c.messages
    assert ccalls == ["none"], ccalls

def test_closing_turn_constant():
    assert serve.CAP_FATAL_REPAIR_CLOSING_TURNS >= 1
    src = open(os.path.join(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__))), "serve.py")).read()
    assert "CAP_FATAL_REPAIR_CLOSING_TURNS" in src
    assert "closing turn" in src


def main():
    test_templates_in_fix_prompt()
    test_placement_relto_static_lint()
    test_local_import_shadow_static_lint()
    test_cap_finish_nudge_integration()
    test_closing_turn_constant()
    print("ok")


if __name__ == "__main__":
    main()
