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



def test_cap_finish_nudge_integration():
    a = serve.Agent.__new__(serve.Agent)
    a.messages = []
    a.finish_margin = 60
    a.conv_cap = 30
    a.conv_rounds = 30
    a.conv_hard_trigger = ""
    a._incomplete_final_nudges = 0
    logs = []

    async def log(msg):
        logs.append(msg)

    async def save():
        pass

    async def finish(why):
        return "Let me rewrite the entire solution.py with the fixes:"

    a.session = types.SimpleNamespace(time_left=lambda: 600, log=log,
                                      final_message="")
    a.save_hc_state = save
    a.state_line = lambda: "[state] bits=deliverable"
    a.finish = finish
    text, nudged = asyncio.run(a.finish_cap_with_nudge("cap reached"))
    assert nudged is True and text.startswith("Let me rewrite"), (text, nudged)
    assert a.conv_rounds == 29, a.conv_rounds
    assert any("incomplete final answer nudge #1" in x for x in logs), logs
    assert any("[harness gate]" in m["content"] for m in a.messages), a.messages
    # 2nd recovery allowed, 3rd is bounded off
    assert asyncio.run(a.finish_cap_with_nudge("cap reached"))[1] is True
    assert asyncio.run(a.finish_cap_with_nudge("cap reached"))[1] is False
    # hard cap never nudges
    b = serve.Agent.__new__(serve.Agent)
    b.messages = []
    b.finish_margin = 60
    b.conv_cap = 0
    b.conv_rounds = 0
    b.conv_hard_trigger = "prompt"
    b._incomplete_final_nudges = 0
    b.session = types.SimpleNamespace(time_left=lambda: 600, log=log,
                                      final_message="")
    b.state_line = lambda: "[state]"
    b.finish = finish
    assert asyncio.run(b.finish_cap_with_nudge("hard cap"))[1] is False
    # normal final summary passes through
    c = serve.Agent.__new__(serve.Agent)
    c.messages = []
    c.finish_margin = 60
    c.conv_cap = 30
    c.conv_rounds = 30
    c.conv_hard_trigger = ""
    c._incomplete_final_nudges = 0
    c.session = types.SimpleNamespace(time_left=lambda: 600, log=log,
                                      final_message="")
    c.state_line = lambda: "[state]"
    async def finish_ok(why):
        return "Delivered solution.py; all checks rc=0."
    c.finish = finish_ok
    assert asyncio.run(c.finish_cap_with_nudge("cap"))[1] is False

def test_closing_turn_constant():
    assert serve.CAP_FATAL_REPAIR_CLOSING_TURNS >= 1
    src = open(os.path.join(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__))), "serve.py")).read()
    assert "CAP_FATAL_REPAIR_CLOSING_TURNS" in src
    assert "closing turn" in src


def main():
    test_templates_in_fix_prompt()
    test_placement_relto_static_lint()
    test_cap_finish_nudge_integration()
    test_closing_turn_constant()
    print("ok")


if __name__ == "__main__":
    main()
