"""P1-37: STEP line balance / stray `#` lines / GlobalId missing + no-write lint.

Evidence:
- Batch AB kit0 data-center showed analyze_ifc falsely flagged IFCPROJECT as
  `ifc_rep_bad` because IFCPROJECT attr 7 is RepresentationContexts, not
  IfcProduct.Representation.
- Batch AC kit0 data-center wrote 32 lines with unbalanced parentheses and no
  `);` (e.g. `#31=IFCPROPERTYSINGLEVALUE(...,$;`) plus 9 illegal `#DH_P1` /
  `#GEN` comment-like lines inside DATA -> grader no_body.
- Batch AB kit2 offset used 117 bare `m.create_entity("Ifc...")` calls with no
  GlobalId -> 234 `Attribute not optional` schema violations.
- Batch AB kit1 mep wrote a 906-line solution.py with zero `.write(` calls and
  exited rc=0 -> grader ERR_NO_OUTPUT.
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

_NS = {"__name__": "hc_probe_test"}
exec(compile(serve.HC_PROBE_PY, "hc_probe.py", "exec"), _NS)  # noqa: S102
analyze_ifc = _NS["analyze_ifc"]

GOOD = """ISO-10303-21;
HEADER;
FILE_DESCRIPTION(('ViewDefinition [CoordinationView]'),'2;1');
FILE_NAME('m.ifc','2026-01-01T00:00:00',(''),(''),'','','');
FILE_SCHEMA(('IFC4'));
ENDSEC;
DATA;
#1=IFCPROJECT('0CCCCCCCCCCCCCCCCCCCCC',$,'p',$,$,$,$,(#10),#5);
#2=IFCSIUNIT(*,.LENGTHUNIT.,$,.METRE.);
#3=IFCSIUNIT(*,.AREAUNIT.,$,.SQUARE_METRE.);
#4=IFCSIUNIT(*,.VOLUMEUNIT.,$,.CUBIC_METRE.);
#5=IFCUNITASSIGNMENT((#3,#4,#2));
#6=IFCCARTESIANPOINT((0.,0.,0.));
#7=IFCDIRECTION((0.,0.,1.));
#8=IFCDIRECTION((1.,0.,0.));
#9=IFCAXIS2PLACEMENT3D(#6,#7,#8);
#10=IFCGEOMETRICREPRESENTATIONCONTEXT($,'Model',3,1.E-05,#9,$);
#11=IFCGEOMETRICREPRESENTATIONSUBCONTEXT('Body','Model',*,*,*,*,#10,$,.MODEL_VIEW.,$);
#12=IFCSITE('0AAAAAAAAAAAAAAAAAAAAA',$,'SITE',$,$,$,$,$,$,$,$,$,$,$,$,$);
#13=IFCRELAGGREGATES('0AGGREGATES00000000001',$,$,$,#1,(#12));
#14=IFCBUILDING('0BBBBBBBBBBBBBBBBBBBBB',$,'EX_DH1',$,$,$,#22,$,$,$,$,$);
#15=IFCRELAGGREGATES('0AGGREGATES00000000002',$,$,$,#12,(#14));
#16=IFCRECTANGLEPROFILEDEF(.AREA.,$,$,10.0,10.0);
#17=IFCEXTRUDEDAREASOLID(#16,#9,#7,4.0);
#18=IFCSHAPEREPRESENTATION(#11,'Body','SweptSolid',(#17));
#19=IFCPRODUCTDEFINITIONSHAPE($,$,(#18));
#20=IFCPROPERTYSET('0PSET00000000000000000',$,'P',$,(#21));
#21=IFCPROPERTYSINGLEVALUE('Height',$,IFCLABEL('note #DH_P1 not a comment'),$);
#22=IFCPRODUCTDEFINITIONSHAPE($,$,(#18));
#23=IFCRELDEFINESBYPROPERTIES('0RELDEFPROPS0000000001',$,$,$,(#14),#20);
ENDSEC;
END-ISO-10303-21;
"""


def _good_rec():
    return analyze_ifc(GOOD.encode("latin1"))


def test_ifcproject_context_is_not_flagged_as_representation():
    rec = _good_rec()
    assert rec["ifc_rep_bad"] == 0, rec
    assert rec["ifc_guid_bad"] == 0, rec
    assert rec["ifc_paren_bad_n"] == 0, rec
    assert not any("IFCPROJECT Representation" in x
                   for x in (rec.get("ifc_rep_bad_first") or [])), rec

    # A building whose Representation points at a non-PDS is still flagged.
    bad = GOOD.replace(
        "#14=IFCBUILDING('0BBBBBBBBBBBBBBBBBBBBB',$,'EX_DH1',$,$,$,#22,$,$,$,$,$);",
        "#14=IFCBUILDING('0BBBBBBBBBBBBBBBBBBBBB',$,'EX_DH1',$,$,$,#21,$,$,$,$,$);")
    e = analyze_ifc(bad.encode("latin1"))
    assert e["ifc_rep_bad"] == 1, e
    assert "IFCBUILDING Representation->#21" in e["ifc_rep_bad_first"][0], e
    assert "IFCPROJECT" not in e["ifc_rep_bad_first"][0], e


def test_step_line_paren_balance_and_stray_hash_lines_aggregated():
    bad = GOOD.replace(
        "#21=IFCPROPERTYSINGLEVALUE('Height',$,IFCLABEL('note #DH_P1 not a comment'),$);",
        "#21=IFCPROPERTYSINGLEVALUE('Height',$,IFCLABEL('Height'),$;\n"
        "#DH_P1: data hall (illegal comment-like line)\n"
        "#GEN: generator (illegal comment-like line)\n"
        "# ==== section ====")
    assert bad != GOOD
    rec = analyze_ifc(bad.encode("latin1"))
    assert rec["ifc_paren_bad_n"] == 1, rec
    assert "第 " in rec["ifc_paren_bad_first"][0]
    assert "IFCPROPERTYSINGLEVALUE" in rec["ifc_paren_bad_first"][0]
    assert rec["ifc_hash_junk_n"] == 3, rec
    joined = " ".join(rec["ifc_hash_junk_first"])
    assert "#DH_P1" in joined and "#GEN" in joined and "# ====" in joined, rec
    dd = serve._hc_ifc_defects("model.ifc", rec)
    j = "\n".join(dd)
    assert "括号不平衡" in j and "`);`" in j, dd
    assert "不是合法的 `#<数字>=`" in j and "#DH_P1" in j, dd


def test_globalid_missing_flagged_in_step_file():
    bad = GOOD.replace(
        "#14=IFCBUILDING('0BBBBBBBBBBBBBBBBBBBBB',$,'EX_DH1'",
        "#14=IFCBUILDING($,$,'EX_DH1'", 1)
    rec = analyze_ifc(bad.encode("latin1"))
    assert rec["ifc_missing_globalid_n"] == 1, rec
    assert "IFCBUILDING 缺 GlobalId" in rec["ifc_missing_globalid_first"][0], rec
    dd = serve._hc_ifc_defects("model.ifc", rec)
    assert any(d.startswith("C_IFC_SCHEMA:") and "缺 GlobalId" in d for d in dd), dd


def test_solution_missing_globalid_scanner_and_prompt_format():
    src = (
        "import ifcopenshell\n"
        "m = ifcopenshell.file(schema='IFC4')\n"
        "a = m.create_entity('IfcSanitaryTerminal')\n"
        "b = m.create_entity('IfcFurniture', Name='rack')\n"
        "c = m.create_entity('IfcCartesianPoint', Coordinates=(0.0, 0.0, 0.0))\n"
        "d = m.create_entity('IfcColumn', GlobalId='0BBBBBBBBBBBBBBBBBBBBB')\n"
        "e = m.create_entity('IfcRelAggregates', GlobalId=ifcopenshell.guid.new())\n"
        "f = m.create_entity('IfcBuilding', '0BBBBBBBBBBBBBBBBBBBBB')\n"
    )
    with tempfile.TemporaryDirectory() as td:
        sp = os.path.join(td, "solution.py")
        open(sp, "w").write(src)
        ns = {"__name__": "ifc_run_test"}
        exec(compile(serve.HC_IFC_RUN_PY, "hc_ifc_run.py", "exec"), ns)  # noqa: S102
        hits = ns["_scan_bad_ifc_missing_globalid"](sp)
    assert len(hits) == 2, hits
    assert [h[1] for h in hits] == ["IfcSanitaryTerminal", "IfcFurniture"], hits
    msg = "\n".join(serve._hc_ifc_run_defects({
        "script": "output/solution.py", "ok": False, "rc": 1, "sec": 0.2,
        "stderr_tail": "Attribute not optional",
        "bad_ifc_missing_globalid": hits,
    }))
    assert "缺 `GlobalId=ifcopenshell.guid.new()`" in msg, msg
    assert "IfcSanitaryTerminal" in msg and "IfcFurniture" in msg, msg
    assert "Attribute not optional" in msg, msg


def _run_probe(src):
    with tempfile.TemporaryDirectory() as td:
        open(os.path.join(td, "solution.py"), "w").write(src)
        cfg = {"script": "solution.py", "timeout": 30, "expect_ifc": True,
               "out": os.path.join(td, "out.json")}
        env = dict(os.environ, PLE_HC_IN=json.dumps(cfg))
        r = subprocess.run([sys.executable, "-c", serve.HC_IFC_RUN_PY], cwd=td,
                           env=env, capture_output=True, text=True, timeout=120)
        assert r.returncode == 0, r.stderr[-500:]
        return json.load(open(os.path.join(td, "out.json")))["ifc_run"]


def test_no_write_call_pre_diagnostic_in_no_output():
    ir = _run_probe("print('only checking, no file written')\n")
    assert ir.get("no_write_call") is True, ir
    assert ir.get("script_has_write") is False, ir
    assert "no output" in str(ir.get("error") or ""), ir
    d = serve._hc_ifc_run_defects(ir)
    assert len(d) == 1 and d[0].startswith("C_IFC_NO_OUTPUT:"), d
    assert "全文未出现 `.write(`" in d[0], d
    assert "model.write(sys.argv[1])" in d[0], d

    ir2 = _run_probe(
        "import sys\nopen(sys.argv[1], 'w').write('ISO-10303-21;\\n')\n")
    assert ir2.get("no_write_call") is False, ir2
    assert ir2.get("script_has_write") is True, ir2


def test_hints_carry_new_step_and_globalid_rules():
    h = serve.HC_IFC_STEP_STANDALONE_HINT
    for s in (
        "balanced parentheses and end with `);`",
        "IFCPROPERTYSINGLEVALUE",
        "#DH_P1",
        "GlobalId is mandatory",
        "unbalanced/end lines",
        "non-entity lines",
    ):
        assert s in h, s
    h2 = serve.HC_IFC_API_HINT
    for s in (
        "GlobalId is REQUIRED on every IfcRoot entity",
        "GlobalId=ifcopenshell.guid.new()",
        "IfcSanitaryTerminal",
        "model.write(sys.argv[1])",
        "C_IFC_NO_OUTPUT",
    ):
        assert s in h2, s


def _append_entities(doc, ents):
    return doc.replace("ENDSEC;\nEND-ISO", "\n".join(ents) + "\nENDSEC;\nEND-ISO")


def test_all_ifcroot_globalid_missing_bad_duplicate():
    counts = [("IFCSANITARYTERMINAL", 104), ("IFCFURNITURE", 102),
              ("IFCCOLUMN", 16), ("IFCFLOWTERMINAL", 12)]
    ents = []
    eid = 100
    for cls, n in counts:
        for i in range(n):
            eid += 1
            ents.append("#%d=%s($,$,'%s_%d',$,$,$,$,$,$);" % (eid, cls, cls, i))
    # non-IfcRoot with `$` first arg must NOT be counted as missing GlobalId
    ents.append("#900=IFCAXIS2PLACEMENT3D($,$,$);")
    rec = analyze_ifc(_append_entities(GOOD, ents).encode("latin1"))
    assert rec["ifc_missing_globalid_n"] == 234, rec
    assert "IFCSANITARYTERMINAL 缺 GlobalId" in rec["ifc_missing_globalid_first"][0], rec
    assert len(rec["ifc_missing_globalid_first"]) == 3, rec
    dd = serve._hc_ifc_defects("model.ifc", rec)
    assert any(d.startswith("C_IFC_SCHEMA:") and "234 个 IfcRoot 实体缺 GlobalId"
               in d for d in dd), dd

    # bad 22-char GUID on IfcRelAggregates / IfcPropertySet (all-IfcRoot lint)
    short_rel = GOOD.replace("'0AGGREGATES00000000001'", "'0AGGREGATES0000000001'")
    assert short_rel != GOOD
    r_bad = analyze_ifc(short_rel.encode("latin1"))
    assert r_bad["ifc_guid_bad"] == 1, r_bad
    assert "IFCRELAGGREGATES GlobalId=" in r_bad["ifc_guid_bad_first"][0], r_bad
    short_pset = GOOD.replace("'0PSET00000000000000000'", "'0PSET0000000000000000'")
    assert short_pset != GOOD
    r_bad2 = analyze_ifc(short_pset.encode("latin1"))
    assert r_bad2["ifc_guid_bad"] == 1, r_bad2
    assert "IFCPROPERTYSET GlobalId=" in r_bad2["ifc_guid_bad_first"][0], r_bad2

    # duplicate GUID on non-spatial IfcRoot (PropertySet / RelDefinesByProperties)
    dup = _append_entities(GOOD, [
        "#31=IFCPROPERTYSET('0PSET00000000000000000',$,'P2',$,(#21));",
        "#32=IFCRELDEFINESBYPROPERTIES('0RELDEFPROPS0000000001',$,$,$,(#14),#20);",
    ])
    r_dup = analyze_ifc(dup.encode("latin1"))
    assert r_dup["ifc_guid_dup"] == 2, r_dup
    jd = " ".join(r_dup["ifc_guid_dup_first"])
    assert "IFCPROPERTYSET" in jd and "IFCRELDEFINESBYPROPERTIES" in jd, jd


def test_legal_multiline_entity_no_false_positive():
    pretty = (
        "ISO-10303-21;\nHEADER;\nFILE_SCHEMA(('IFC4'));\nENDSEC;\nDATA;\n"
        "#1=IFCPROJECT('0CCCCCCCCCCCCCCCCCCCCC',$,'p',$,$,$,$,$,$);\n"
        "#2=IFCPROPERTYSET(\n"
        "  '0PSET00000000000000000',\n"
        "  $,\n"
        "  'P (note ) inside string',\n"
        "  $,\n"
        "  /* comment with ( and ) */\n"
        "  (#3)\n"
        ");\n"
        "#3=IFCPROPERTYSINGLEVALUE('Height',$,$,$);\n"
        "ENDSEC;\nEND-ISO-10303-21;\n"
    )
    rec = analyze_ifc(pretty.encode("latin1"))
    assert rec["ifc_paren_bad_n"] == 0, rec
    assert rec["ifc_hash_junk_n"] == 0, rec
    # single-line `$;` (missing `)`) is still flagged
    bad = pretty.replace("  (#3)\n);", "  (#3);")
    r_bad = analyze_ifc(bad.encode("latin1"))
    assert r_bad["ifc_paren_bad_n"] == 1, r_bad
    assert "IFCPROPERTYSET" in r_bad["ifc_paren_bad_first"][0], r_bad


def test_globalid_ast_scanner_complete_root_table():
    src = (
        "m.create_entity('IfcFurniture', Name='rack')\n"
        "m.create_entity('IfcColumn')\n"
        "m.create_entity('IfcSanitaryTerminal')\n"
        "m.create_entity('IfcFlowTerminal')\n"
        "m.create_entity('IfcPropertySet', Name='P')\n"
        "m.create_entity('IfcCartesianPoint', Coordinates=(0.0, 0.0, 0.0))\n"
        "m.create_entity('IfcAxis2Placement3D')\n"
        "m.create_entity('IfcRelAggregates', RelatingObject=None, RelatedObjects=[])\n"
        "m.create_entity('IfcRelDefinesByProperties', RelatedObjects=[], RelatingPropertyDefinition=None)\n"
        "m.create_entity('IfcDoorLiningProperties', Name='root_pset_def')\n"
    )
    with tempfile.TemporaryDirectory() as td:
        sp = os.path.join(td, "solution.py")
        open(sp, "w").write(src)
        ns = {"__name__": "ifc_run_test"}
        exec(compile(serve.HC_IFC_RUN_PY, "hc_ifc_run.py", "exec"), ns)  # noqa: S102
        hits = ns["_scan_bad_ifc_missing_globalid"](sp)
    # 8 IfcRoot call sites (including IfcDoorLiningProperties -> IfcRoot
    # property-set-definition); IfcCartesianPoint/IfcAxis2Placement3D are not.
    assert [h[1] for h in hits] == [
        "IfcFurniture", "IfcColumn", "IfcSanitaryTerminal", "IfcFlowTerminal",
        "IfcPropertySet", "IfcRelAggregates", "IfcRelDefinesByProperties",
        "IfcDoorLiningProperties"], hits


def _timeline_agent(snapshot, left=600, cap=30):
    import types
    a = serve.Agent.__new__(serve.Agent)
    a.convergence = False
    a.fatal_bounce_done = False
    a.fatal_bounce_count = 0
    a.fatal_bounce_digest = ""
    a.hc_round = 0
    a.hc_last_round = None
    a.hc_pass = False
    a.hc_log = []
    a.hc_snapshot = snapshot
    a.hc_contract = {}
    a.messages = []
    a.bits = 0
    a.conv_rounds = 0
    a.conv_cap = cap
    a.conv_hard_trigger = ""
    a.conv_trigger = ""
    a.verify_fails = 0
    a.verify_rounds = 0
    a.cum_prompt_tokens = 0
    a.cum_completion_tokens = 0
    a.rubric_layer = False
    a.verify_rounds = serve.VERIFY_ROUNDS
    a.finish_margin = 0
    a.deliverables = []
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
        return ["C_SOLUTION_CRASH: `solution.py` rc=1"], {
            "files": ["solution.py"], "codes": ["C_SOLUTION_CRASH"]}

    async def register(_spec):
        return [], {"rows": 1, "verified": 1, "wrong": 0, "precision_est": 1.0}

    async def conflict():
        return [], {"items": [], "warnings": []}

    async def truth(_spec, _snap):
        return [], {}

    a.hc_contract_check = contract
    a.hc_register_check = register
    a.hc_conflict_check = conflict
    a.hc_truth_check = truth
    a.logs = logs
    return a


def test_p1_37_convergence_timeline():
    """Full P1-30/P1-33 convergence timeline ordering + counters.

    bounce 1/2 -> convergence ON -> fatal 1/2 -> same-digest skip -> changed
    digest fatal 2/2 -> wrap_up_gates(allow_fatal_bounce=True) force fallback
    -> cap fatal repair cycle 1/2 then 2/2 (6 tool turns + closing) -> finish.
    """
    snap = {"files": {"model.ifc": {"sha256": "a" * 64, "size": 12}}}
    a = _timeline_agent(snap)
    assert serve.HC_CONVERGE_MAX_ROUNDS == 30
    assert serve.CAP_FATAL_REPAIR_TURNS == 6
    assert serve.CAP_FATAL_REPAIR_CLOSING_TURNS == 1
    assert serve.CAP_FATAL_REPAIR_ROUNDS == 2
    assert serve.HC_FATAL_BOUNCE_MAX == 2

    assert asyncio.run(a.hc_gate()) == "bounce"
    assert a.hc_round == 1 and a.fatal_bounce_count == 0
    assert len(a.messages) == 1
    # same-round soft convergence trigger
    asyncio.run(a.enter_convergence(
        "prompt tokens 2550000 >= 2500000"))
    assert a.convergence is True and a.conv_cap == 30 and a.conv_rounds == 0
    assert len(a.messages) == 2
    assert asyncio.run(a.hc_gate()) == "bounce"
    assert a.fatal_bounce_count == 1 and len(a.messages) == 3
    # same digest -> fatal bounce skipped (log-only, hc_last_round reset)
    assert asyncio.run(a.hc_gate()) == "pass"
    assert a.fatal_bounce_count == 1 and len(a.messages) == 3
    assert any("fatal bounce skipped - deliverables unchanged" in x
               for x in a.logs), a.logs
    # deliverable changed -> second fatal bounce allowed
    snap["files"]["model.ifc"]["sha256"] = "b" * 64
    assert asyncio.run(a.hc_gate()) == "bounce"
    assert a.fatal_bounce_count == 2 and len(a.messages) == 4
    # fatal bounces spent: next gate is log-only
    assert asyncio.run(a.hc_gate()) == "pass"
    assert a.fatal_bounce_count == 2 and len(a.messages) == 4

    # convergence cap: allow_fatal_bounce=True but count == max -> non-force
    # gate is skipped (_hc_cap_gate_ran stays False) and force fallback logs
    a.conv_rounds = a.conv_cap
    a.verify_rounds = serve.VERIFY_ROUNDS
    before_wrap = len(a.logs)
    r = asyncio.run(a.wrap_up_gates(allow_fatal_bounce=True))
    assert r is False
    assert a._hc_cap_gate_ran is False
    new_logs = a.logs[before_wrap:]
    assert any("v4 hc M6 contract:" in x for x in new_logs), new_logs
    assert any(x.startswith("v4 hc: convergence mode - ")
               for x in new_logs), new_logs
    assert not any("fatal bounce" in x or x.startswith("v4 hc: bounce")
                   for x in new_logs), new_logs
    assert len(a.messages) == 4

    # cap repairs: cycle 1/2 then 2/2, each resets conv_rounds to 30-6-1
    assert asyncio.run(a.cap_fatal_repair()) is True
    assert a.conv_rounds == 23 and a._cap_repair_count == 1
    assert len(a.messages) == 5
    assert any("convergence cap fatal repair cycle 1/2 (6 tool turns + 1 closing)"
               in x for x in a.logs), a.logs
    a.conv_rounds = a.conv_cap
    assert asyncio.run(a.cap_fatal_repair()) is True
    assert a.conv_rounds == 23 and a._cap_repair_count == 2
    assert len(a.messages) == 6
    assert any("convergence cap fatal repair cycle 2/2 (6 tool turns + 1 closing)"
               in x for x in a.logs), a.logs
    assert a._cap_repair_done is True
    assert asyncio.run(a.cap_fatal_repair()) is False
    # finish follows the spent cycle budget
    fin = []
    async def fake_finish(why):
        fin.append(("finish", why))
        return "Final summary."
    a.finish = fake_finish
    async def fake_nudge(*_a, **_kw):
        return False
    a.nudge_incomplete_final = fake_nudge
    text, nudged = asyncio.run(a.finish_cap_with_nudge(
        "Convergence round budget reached; delivering the current state."))
    assert (text, nudged) == ("Final summary.", False) and len(fin) == 1

    # ordered key events in the log (the same-digest gate logs its skip and
    # a convergence-mode log line before the deliverable change allows fatal 2)
    keys = ["v4 hc: bounce 1/2", "v4 hc: convergence ON",
            "v4 hc: convergence fatal bounce (once)",
            "v4 hc: convergence fatal bounce skipped - deliverables unchanged",
            "v4 hc: convergence fatal bounce (2/2)",
            "convergence cap fatal repair cycle 1/2",
            "convergence cap fatal repair cycle 2/2"]
    idx = [next(i for i, x in enumerate(a.logs) if k in x) for k in keys]
    assert idx == sorted(idx), (idx, a.logs)
    assert any(x.startswith("v4 hc: convergence mode - ")
               for x in a.logs[idx[4]:]), a.logs[idx[4]:]

    # non-force allow_fatal_bounce=True path: changed digest at cap ->
    # hc_conv_cap_check runs and sets _hc_cap_gate_ran=True; caller resets
    # conv_rounds to conv_cap-1 and continues the loop instead of finishing.
    snap2 = {"files": {"model.ifc": {"sha256": "c" * 64, "size": 12}}}
    b = _timeline_agent(snap2, cap=3)
    b.convergence = True
    b.conv_rounds = 3
    b.hc_round = 1
    b.fatal_bounce_count = 1
    b.fatal_bounce_done = True
    b.fatal_bounce_digest = "x" * 16
    b.hc_last_round = None
    snap2["files"]["model.ifc"]["sha256"] = "d" * 64
    rb = asyncio.run(b.wrap_up_gates(allow_fatal_bounce=True))
    assert rb is True and b._hc_cap_gate_ran is True
    assert b.fatal_bounce_count == 2
    assert any("convergence fatal bounce (2/2)" in x for x in b.logs), b.logs
    # source loop order at the convergence cap
    src = open(os.path.join(ROOT, "serve.py")).read()
    seg = src[src.index("if self.conv_rounds >= self.conv_cap:"):]
    assert "await self.wrap_up_gates(allow_fatal_bounce=True)" in seg[:200]
    assert seg.index("wrap_up_gates(allow_fatal_bounce=True)") < \
        seg.index("await self.cap_fatal_repair()") < \
        seg.index("await self.finish_cap_with_nudge(")



def test_p1_37_convergence_defers_one_repair_round():
    """P1-38 / R194 A (§7.15.5): the first hc bounce coinciding with a soft
    budget trigger keeps convergence OFF for one ordinary repair round.

    Timeline A (deliverable edited, still defective):
      bounce 1/2 (NO convergence ON) -> model repair turn -> digest changed,
      still deferred -> next hc still has defects -> convergence ON + fatal
      bounce 1/2 (never ordinary bounce 2/2); fatal budget remains <= 2.
    Timeline B (deliverable not edited): after the model turn the digest is
    unchanged -> convergence ON immediately; next hc is fatal 1/2.
    Timeline C (repair fixed the defect): next hc passes -> normal finish
    path, no convergence ON and no fatal bounce.
    """
    # Only soft token/elapsed triggers may be deferred.
    assert serve.Agent._hc_convergence_deferrable(
        "prompt tokens 2550000 >= 2500000")
    assert serve.Agent._hc_convergence_deferrable(
        "95 min elapsed >= 90 min")
    assert not serve.Agent._hc_convergence_deferrable(
        "hard cap prompt tokens 12000000 >= 10000000")
    assert not serve.Agent._hc_convergence_deferrable(
        "verifier FAILED 2 times")

    # ---- Timeline A: tokens=2.55M + defects + deliverable present --------
    snap = {"files": {"model.ifc": {"sha256": "a" * 64, "size": 12}}}
    a = _timeline_agent(snap)
    a.cum_prompt_tokens = 2_550_000

    async def probe():
      a.hc_snapshot = snap

    a.hc_probe = probe
    reason = a.hc_budget_reason()
    assert "prompt tokens" in reason, reason

    # Same-moment round: ordinary bounce 1/2 ONLY, no convergence ON / fatal.
    assert asyncio.run(a.hc_gate()) == "bounce"
    assert a.hc_round == 1 and a.hc_defer_repair is True
    assert a.hc_defer_waiting_model is True
    assert len(a.messages) == 1
    assert a.hc_defer_digest == a.hc_snapshot_digest()
    assert any("v4 hc: bounce 1/2" in x for x in a.logs), a.logs
    assert not any("convergence ON" in x for x in a.logs), a.logs
    assert not any("fatal bounce" in x for x in a.logs), a.logs

    # Loop top right after the bounce: convergence is deferred so the model
    # gets its ordinary repair turn.
    assert asyncio.run(a.hc_defer_convergence_round(reason)) is True
    assert a.hc_defer_waiting_model is False
    assert any("convergence deferred one repair round" in x
               for x in a.logs), a.logs
    assert not any("convergence ON" in x for x in a.logs), a.logs

    # Model edits the deliverable; next loop top still stays ordinary while
    # the digest differs from the bounce snapshot.
    snap["files"]["model.ifc"]["sha256"] = "b" * 64
    assert asyncio.run(a.hc_defer_convergence_round(reason)) is True
    assert any("deliverable changed; next hc evaluates in ordinary mode" in x
               for x in a.logs), a.logs
    assert not any("convergence ON" in x for x in a.logs), a.logs

    # Next hc evaluates the edited deliverable; defects remain -> convergence
    # turns ON now and the fatal-bounce budget applies (fatal 1/2), NOT
    # ordinary bounce 2/2.
    assert asyncio.run(a.hc_gate()) == "bounce"
    assert a.convergence is True and a.conv_rounds == 0
    assert a.conv_cap == serve.HC_CONVERGE_MAX_ROUNDS
    assert a.fatal_bounce_count == 1 and a.fatal_bounce_done is True
    assert a.hc_round == 2 and a.hc_defer_repair is False
    assert len(a.messages) == 3  # bounce 1 fixpr + convergence notice + fatal fixpr
    assert any("next hc after one ordinary repair round still has defects" in x
               for x in a.logs), a.logs
    assert any("v4 hc: convergence ON" in x for x in a.logs), a.logs
    assert any("convergence fatal bounce (once)" in x for x in a.logs), a.logs
    assert not any("bounce 2/2" in x for x in a.logs), a.logs
    # ordered events: bounce 1/2 -> defer -> convergence ON -> fatal 1/2
    keys = ["v4 hc: bounce 1/2", "convergence deferred one repair round",
            "v4 hc: convergence ON", "convergence fatal bounce (once)"]
    idx = [next(i for i, x in enumerate(a.logs) if k in x) for k in keys]
    assert idx == sorted(idx), (idx, a.logs)

    # Bounded fatal budget: same digest skips fatal 2; changed digest allows
    # fatal 2/2; after that convergence only logs (no further bounce).
    assert asyncio.run(a.hc_gate()) == "pass"
    assert a.fatal_bounce_count == 1 and len(a.messages) == 3
    assert any("fatal bounce skipped - deliverables unchanged" in x
               for x in a.logs), a.logs
    snap["files"]["model.ifc"]["sha256"] = "c" * 64
    assert asyncio.run(a.hc_gate()) == "bounce"
    assert a.fatal_bounce_count == 2 and len(a.messages) == 4
    assert any("convergence fatal bounce (2/2)" in x for x in a.logs), a.logs
    assert asyncio.run(a.hc_gate()) == "pass"
    assert a.fatal_bounce_count == 2 and len(a.messages) == 4
    assert a.conv_rounds == 0 and a.conv_cap == serve.HC_CONVERGE_MAX_ROUNDS

    # ---- Timeline B1: no-op tool turn -> loop top sees unchanged digest
    # -> convergence ON immediately (no wasted ordinary bounce) ------------
    snap2 = {"files": {"model.ifc": {"sha256": "d" * 64, "size": 12}}}
    b = _timeline_agent(snap2)
    b.cum_prompt_tokens = 2_550_000

    async def probe2():
      b.hc_snapshot = snap2

    b.hc_probe = probe2
    r2 = b.hc_budget_reason()
    assert asyncio.run(b.hc_gate()) == "bounce"
    assert b.hc_defer_repair is True and b.hc_round == 1
    assert asyncio.run(b.hc_defer_convergence_round(r2)) is True
    assert asyncio.run(b.hc_defer_convergence_round(r2)) is False
    assert any("deliverable digest unchanged" in x for x in b.logs), b.logs
    assert not any("convergence ON" in x for x in b.logs), b.logs
    asyncio.run(b.enter_convergence(r2))
    assert any("convergence ON" in x for x in b.logs), b.logs

    # ---- Timeline B2: final reply without editing -> hc_gate sees the same
    # digest after the repair turn and turns convergence ON immediately
    # before fatal 1/2 (no ordinary bounce 2/2) ----------------------------
    snap3 = {"files": {"model.ifc": {"sha256": "e" * 64, "size": 12}}}
    c = _timeline_agent(snap3)
    c.cum_prompt_tokens = 2_550_000

    async def probe3():
      c.hc_snapshot = snap3

    c.hc_probe = probe3
    r3 = c.hc_budget_reason()
    assert asyncio.run(c.hc_gate()) == "bounce"
    assert asyncio.run(c.hc_defer_convergence_round(r3)) is True
    assert asyncio.run(c.hc_gate()) == "bounce"
    assert c.convergence is True and c.fatal_bounce_count == 1
    assert c.hc_round == 2 and len(c.messages) == 3
    assert any("deliverable digest unchanged after repair round" in x
               for x in c.logs), c.logs
    assert any("convergence ON" in x for x in c.logs), c.logs
    assert any("convergence fatal bounce (once)" in x for x in c.logs), c.logs
    assert not any("bounce 2/2" in x for x in c.logs), c.logs

    # ---- Timeline C: repair fixes the defect -> next hc passes in normal
    # path, convergence/fatal must NOT be forced by the same-moment budget --
    snap4 = {"files": {"model.ifc": {"sha256": "f" * 64, "size": 12}}}
    d = _timeline_agent(snap4)
    d.cum_prompt_tokens = 2_550_000

    async def probe4():
      d.hc_snapshot = snap4

    d.hc_probe = probe4
    r4 = d.hc_budget_reason()
    assert asyncio.run(d.hc_gate()) == "bounce"
    assert asyncio.run(d.hc_defer_convergence_round(r4)) is True
    snap4["files"]["model.ifc"]["sha256"] = "0" * 64

    async def good_contract():
      d.hc_snapshot = snap4
      return [], {"files": ["solution.py"], "codes": []}

    d.hc_contract_check = good_contract
    assert asyncio.run(d.hc_gate()) == "pass"
    assert d.hc_pass is True and d.convergence is False
    assert d.fatal_bounce_count == 0 and d.hc_defer_repair is False
    assert any("v4 hc: PASS" in x for x in d.logs), d.logs
    assert not any("convergence ON" in x for x in d.logs), d.logs
    assert not any("fatal bounce" in x for x in d.logs), d.logs

    # ---- Timeline E: elapsed=95 min soft trigger behaves the same as tokens
    snap5 = {"files": {"model.ifc": {"sha256": "1" * 64, "size": 12}}}
    e = _timeline_agent(snap5, left=300)
    e.session.limits = {"agent_timeout_sec": 6000}

    async def probe5():
      e.hc_snapshot = snap5

    e.hc_probe = probe5
    assert e.hc_budget_reason() == "95 min elapsed >= 90 min", e.hc_budget_reason()
    assert asyncio.run(e.hc_gate()) == "bounce"
    assert e.hc_defer_repair is True and e.convergence is False
    assert e.hc_defer_digest == e.hc_snapshot_digest()
    assert not any("convergence ON" in x for x in e.logs), e.logs
    assert not any("fatal bounce" in x for x in e.logs), e.logs
    assert asyncio.run(e.hc_defer_convergence_round(e.hc_budget_reason())) is True
    assert not any("convergence ON" in x for x in e.logs), e.logs


def test_p1_37_convergence_defer_run_loop():
    """Full run() wiring: bounce 1/2 is followed by one ordinary repair turn;
    when that edit fixes the defect the next hc passes normally and the
    same-moment token threshold must NOT drag the run into convergence or a
    fatal bounce."""
    sys.path.insert(0, os.path.join(ROOT, "tests"))
    from test_v4_hardchecks import SMALL_INST, build_small_zip, _hc_env  # noqa: E402
    from test_v4_rubric import FakeSession, make_reply  # noqa: E402

    old = (serve.HC_ROUNDS, serve.HC_MIN_SECONDS, serve.STATE_DIR,
           serve.HARDCHECK_ENABLED, serve.HC_CONVERGE_MAX_ROUNDS,
           serve.VERIFY_ROUNDS, serve.LEDGER_ENABLED, serve.AUDIT_ROUNDS)
    try:
      serve.HARDCHECK_ENABLED = True
      serve.HC_ROUNDS = 2
      serve.HC_MIN_SECONDS = 240
      serve.AUDIT_ROUNDS = 0
      serve.VERIFY_ROUNDS = 0
      serve.LEDGER_ENABLED = False
      serve.HC_CONVERGE_MAX_ROUNDS = 5
      tmp = _hc_env(tempfile.mkdtemp(prefix="ple_defer_run_"))
      serve.STATE_DIR = os.path.join(tmp, "ple_state")
      zpath = os.path.join(tmp, "output", "submission.zip")
      build_small_zip(zpath, good=False)
      sess = FakeSession(tmp, SMALL_INST, seconds=3600)
      ag = serve.Agent(sess)
      state = {"n": 0}

      async def fake_complete(self, tool_choice="auto", reserve=None, head=None):
        state["n"] += 1
        n = state["n"]
        self.prompt_tokens = 100
        self.total_tokens += 100
        if n == 1:
          self.cum_prompt_tokens = 2_550_000
          return make_reply("Wrote the package to output/submission.zip.")
        # repair turn: fix the archive; the next hc must pass in normal mode
        build_small_zip(zpath, good=True)
        return make_reply("Wrote the package to output/submission.zip.")

      orig = serve.Agent.complete
      serve.Agent.complete = fake_complete
      try:
        out = asyncio.run(ag.run())
      finally:
        serve.Agent.complete = orig
      assert "Wrote the package to output/submission.zip." in out, out
      assert state["n"] >= 2
      assert ag.hc_round == 1 and ag.hc_pass is True
      assert ag.convergence is False and ag.fatal_bounce_count == 0
      logs = sess.logs
      i1 = next(i for i, x in enumerate(logs) if "v4 hc: bounce 1/2" in x)
      idf = next(i for i, x in enumerate(logs)
                 if "convergence deferred one repair round" in x)
      ipass = next(i for i, x in enumerate(logs) if "v4 hc: PASS" in x)
      assert i1 < idf < ipass, (i1, idf, ipass, logs)
      assert not any("v4 hc: convergence ON" in x for x in logs), logs
      assert not any("fatal bounce" in x for x in logs), logs
    finally:
      (serve.HC_ROUNDS, serve.HC_MIN_SECONDS, serve.STATE_DIR,
       serve.HARDCHECK_ENABLED, serve.HC_CONVERGE_MAX_ROUNDS,
       serve.VERIFY_ROUNDS, serve.LEDGER_ENABLED,
       serve.AUDIT_ROUNDS) = old

def test_p1_38_hc_pass_does_not_swallow_hard_caps():
    """R195 blocker A: hc_pass=True must suppress only a soft (deferrable)
    budget reason; a hard prompt/cost cap at the loop top must still enter
    convergence immediately (never be cleared by hc_pass)."""
    sys.path.insert(0, os.path.join(ROOT, "tests"))
    from test_v4_hardchecks import SMALL_INST, build_small_zip, _hc_env  # noqa: E402
    from test_v4_rubric import FakeSession, make_reply  # noqa: E402

    old = (serve.HC_ROUNDS, serve.HC_MIN_SECONDS, serve.STATE_DIR,
           serve.HARDCHECK_ENABLED, serve.HC_CONVERGE_MAX_ROUNDS,
           serve.HC_HARD_CONVERGE_MAX_ROUNDS, serve.HC_HARD_PROMPT_TOKENS,
           serve.HC_HARD_COST_USD, serve.VERIFY_ROUNDS,
           serve.LEDGER_ENABLED, serve.AUDIT_ROUNDS,
           serve.FINAL_SELFCHECK_ENABLED)
    try:
      serve.HARDCHECK_ENABLED = True
      serve.HC_ROUNDS = 1
      serve.HC_MIN_SECONDS = 0
      serve.AUDIT_ROUNDS = 0
      serve.VERIFY_ROUNDS = 1
      serve.LEDGER_ENABLED = False
      serve.FINAL_SELFCHECK_ENABLED = False
      serve.HC_CONVERGE_MAX_ROUNDS = 5
      serve.HC_HARD_CONVERGE_MAX_ROUNDS = 0
      serve.HC_HARD_PROMPT_TOKENS = 12_000_000
      serve.HC_HARD_COST_USD = 45.0

      def run_case(kind):
        tmp = _hc_env(tempfile.mkdtemp(prefix="ple_hc_hardcap_"))
        serve.STATE_DIR = os.path.join(tmp, "ple_state")
        zpath = os.path.join(tmp, "output", "submission.zip")
        build_small_zip(zpath, good=True)
        sess = FakeSession(tmp, SMALL_INST, seconds=3600)
        ag = serve.Agent(sess)
        # Sanity: this deliverable passes hc before the verifier FAIL.
        state = {"n": 0, "hc_pass_before_verify": False}

        async def fake_complete(self, tool_choice="auto", reserve=None, head=None):
          state["n"] += 1
          self.prompt_tokens = 100
          self.total_tokens += 100
          if state["n"] == 1:
            if kind == "prompt":
              self.cum_prompt_tokens = serve.HC_HARD_PROMPT_TOKENS + 1
            else:
              self.cum_prompt_tokens = 0
              self.cum_completion_tokens = 3_000_100  # $45.00+ at $15/Mtok
            return make_reply("Wrote the package to output/submission.zip.")
          return make_reply("Final summary.")

        async def fake_verify(self):
          state["hc_pass_before_verify"] = self.hc_pass
          return False, ["verifier mock issue"], "mock detail"

        orig_complete, orig_verify = serve.Agent.complete, serve.Agent.verify
        serve.Agent.complete = fake_complete
        serve.Agent.verify = fake_verify
        try:
          out = asyncio.run(ag.run())
        finally:
          serve.Agent.complete = orig_complete
          serve.Agent.verify = orig_verify

        assert state["hc_pass_before_verify"] is True, (kind, ag.logs)
        assert ag.hc_pass is True, (kind, ag.logs)
        assert ag.convergence is True, (kind, ag.logs)
        assert ag.conv_hard_trigger == kind, (kind, ag.conv_hard_trigger, ag.logs)
        conv = [x for x in sess.logs if "v4 hc: convergence ON" in x]
        assert conv, (kind, sess.logs)
        if kind == "prompt":
          assert any("hard cap prompt tokens" in x for x in conv), (kind, conv)
        else:
          assert any("hard cap cost $" in x for x in conv), (kind, conv)
        assert out == "Final summary.", (kind, out)
        return ag

      run_case("prompt")
      run_case("cost")
    finally:
      (serve.HC_ROUNDS, serve.HC_MIN_SECONDS, serve.STATE_DIR,
       serve.HARDCHECK_ENABLED, serve.HC_CONVERGE_MAX_ROUNDS,
       serve.HC_HARD_CONVERGE_MAX_ROUNDS, serve.HC_HARD_PROMPT_TOKENS,
       serve.HC_HARD_COST_USD, serve.VERIFY_ROUNDS,
       serve.LEDGER_ENABLED, serve.AUDIT_ROUNDS,
       serve.FINAL_SELFCHECK_ENABLED) = old


if __name__ == "__main__":
    test_ifcproject_context_is_not_flagged_as_representation()
    test_step_line_paren_balance_and_stray_hash_lines_aggregated()
    test_globalid_missing_flagged_in_step_file()
    test_solution_missing_globalid_scanner_and_prompt_format()
    test_no_write_call_pre_diagnostic_in_no_output()
    test_hints_carry_new_step_and_globalid_rules()
    test_all_ifcroot_globalid_missing_bad_duplicate()
    test_legal_multiline_entity_no_false_positive()
    test_globalid_ast_scanner_complete_root_table()
    test_p1_37_convergence_timeline()
    test_p1_37_convergence_defers_one_repair_round()
    test_p1_37_convergence_defer_run_loop()
    test_p1_38_hc_pass_does_not_swallow_hard_caps()
    print("ok")
