"""P1-39: batch AD evidence — STEP lint (bare # refs / unknown classes /
missing commas / PDS content), spatial WR41 static check, in-function import
shadow lint (ImportFrom / no-top-level / control-flow), prompt templates and
the cap-finish plan-only digest gate.

Real batch AD evidence (2026-12-25, @94fb72d):
- data-center (kit0): 9,255 B submission/model.ifc, EXTRACTION_FAILED 8x
  no_body; 78 bare `# ` refs on 46 lines; 16 unknown class lines
  (IFCCARTIANPOINTLIST2D x8, IFCCARBONINDEXEDPOLYCURVE x8); 8 missing commas
  in IFCPROPERTYSET('DCD_Layout'(#...)); 7 Building.Representation -> EAS/
  profile; 8 PDS.Representations -> EAS/profile; 9 spatial orphans
  (1 Site + 8 Buildings); #133=ENDSEC;/#134=END-ISO-10303-21; lines.
- mep (kit1): generated 33,374-entity IFC; validate(express_rules=True)
  reproduced exactly one EXPRESS WR41: #2 IfcSite Decomposes=() because
  project did not aggregate site.
- offset (kit2): main() line 16 `import ifcopenshell.api.aggregate` shadows
  module-level import; line 7 `ifcopenshell.file(...)` -> UnboundLocalError.
"""
import asyncio
import json
import re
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
import serve  # noqa: E402

_NS = {"__name__": "hc_probe_test"}
exec(compile(serve.HC_PROBE_PY, "hc_probe.py", "exec"), _NS)  # noqa: S102
analyze_ifc = _NS["analyze_ifc"]


def _guid(n: int) -> str:
    """22-char IFC compressed-GUID-shaped id (first char 0-3)."""
    body = ("%021d" % n)
    assert len(body) == 21
    return "0" + body


def _ad_like_ifc() -> str:
    """Compact fixture reproducing every AD s0 lint count exactly."""
    lines = [
        "ISO-10303-21;",
        "HEADER;",
        "FILE_DESCRIPTION(('ViewDefinition [CoordinationView]'),'2;1');",
        "FILE_NAME('m.ifc','2026-01-01T00:00:00',(''),(''),'','','');",
        "FILE_SCHEMA(('IFC4'));",
        "ENDSEC;",
        "DATA;",
        "#1=IFCPROJECT('%s',$,'p',$,$,$,$,(#5),#4);" % _guid(1),
        "#2=IFCSITE('%s',$,'site',$,$,$,$,$,$,$,$,$,$,$,$,$);" % _guid(2),
        "#3=IFCCARTESIANPOINT((0.,0.,0.));",
        "#4=IFCUNITASSIGNMENT((#3));",
        "#5=IFCGEOMETRICREPRESENTATIONCONTEXT($,'Model',3,1.E-05,#6,$);",
        "#6=IFCAXIS2PLACEMENT3D(#3,$,$);",
        "#7=IFCRECTANGLEPROFILEDEF(.AREA.,$,$,10.0,10.0);",
        "#8=IFCDIRECTION((0.,0.,1.));",
        "#9=IFCEXTRUDEDAREASOLID(#7,#6,#8,4.0);",
        "#11=IFCGEOMETRICREPRESENTATIONSUBCONTEXT('Body','Model',*,*,*,*,#5,$,.MODEL_VIEW.,$);",
        "#12=IFCSHAPEREPRESENTATION(#11,'Body','SweptSolid',(#9));",
    ]
    # 8 buildings: #101..#108; 7 point Representation directly at #9 (rep_bad
    # 7) and all 8 get a PDS that points at #9 (pds_bad 8).  No IFCRELAGGREGATES
    # at all -> site + 8 buildings = 9 spatial orphans.
    for i in range(8):
        bid = 101 + i
        rep_id = 201 + i
        lines.append("#%d=IFCPRODUCTDEFINITIONSHAPE($,$,(#9));" % rep_id)
        # 7 buildings point Representation directly at the EAS #9; building 8
        # points at its PDS #208 (so ifc_rep_bad == 7, ifc_pds_bad == 8).
        rep_ref = "#%d" % rep_id if i == 7 else "#9"
        lines.append(
            "#%d=IFCBUILDING('%s',$,'B%d',$,$,$,%s,$,$,$,$,$);"
            % (bid, _guid(bid), i + 1, rep_ref))
    # 6 IFCBUILDINGSTOREY lines with `$0.`/`$5.` missing comma (AD s0
    # L30/31/47/48/64/65) aggregated under buildings #101..#106 so they are
    # not counted as spatial orphans (site + 8 buildings remains 9).
    for i in range(6):
        sid = 601 + i
        val = "$0." if i % 2 == 0 else "$5."
        lines.append(
            "#%d=IFCBUILDINGSTOREY('%s',$,'S%d',$,$,$,$,$,$%s);"
            % (sid, _guid(sid), i + 1, val))
    for i in range(6):
        lines.append(
            "#%d=IFCRELAGGREGATES('%s',$,$,$,#%d,(#%d));"
            % (611 + i, _guid(611 + i), 101 + i, 601 + i))
    # 8 missing-comma IFCPROPERTYSET lines: 'DCD_Layout'(#201,...)
    lines.append("#301=IFCPROPERTYSINGLEVALUE('K',$,IFCLABEL('V'),$);")
    for i in range(8):
        lines.append(
            "#%d=IFCPROPERTYSET('%s',$,'DCD_Layout'(#301,#301));"
            % (310 + i, _guid(310 + i)))
    # 16 unknown class lines (8+8), no `# ` refs inside them.
    for i in range(8):
        lines.append("#%d=IFCCARTIANPOINTLIST2D((1.,2.,3.));" % (401 + i))
    for i in range(8):
        lines.append(
            "#%d=IFCCARBONINDEXEDPOLYCURVE($,(IFCLINEINDEX((1,2,3,4,1))),$);"
            % (411 + i))
    # 78 bare `# ` refs on exactly 46 lines: 32 lines x2 + 14 lines x1.
    for i in range(46):
        eid = 501 + i
        if i < 32:
            lines.append(
                "#%d=IFCPROPERTYSINGLEVALUE('K%d',$,IFCLABEL(# %d),# %d);"
                % (eid, i, 301, 301))
        else:
            lines.append(
                "#%d=IFCPROPERTYSINGLEVALUE('K%d',$,IFCLABEL(# %d),$);"
                % (eid, i, 301))
    # AD s0 L20 `#13=IFCRELAGGREGATES(...,#1,(#11))`: IfcProject aggregates
    # its geometric context (non-spatial) -> ifc_project_nonspatial_n=1.
    lines.append(
        "#903=IFCRELAGGREGATES('%s',$,$,$,#1,(#11));" % _guid(903))
    # AD also had entity-line ENDSEC/END-ISO markers -> paren_bad_n=2.
    lines.append("#901=ENDSEC;")
    lines.append("#902=END-ISO-10303-21;")
    return "\n".join(lines) + "\n"


def test_ad_s0_lint_counts_and_messages():
    rec = analyze_ifc(_ad_like_ifc().encode("latin1"))
    assert rec["ifc_bare_hash_ref_n"] == 78, rec.get("ifc_bare_hash_ref_n")
    assert rec["ifc_bare_hash_lines"] == 46, rec.get("ifc_bare_hash_lines")
    assert rec["ifc_unknown_class_n"] == 16, rec.get("ifc_unknown_class_n")
    assert rec["ifc_missing_comma_n"] == 14, rec.get("ifc_missing_comma_n")
    _cfirst = rec["ifc_missing_comma_first"]
    assert sum("IFCBUILDINGSTOREY" in x for x in _cfirst) == 6, _cfirst
    assert sum("IFCPROPERTYSET" in x for x in _cfirst) == 8, _cfirst
    assert rec["ifc_rep_bad"] == 7, rec.get("ifc_rep_bad")
    assert rec["ifc_pds_bad"] == 8 and rec["ifc_pds_bad_n"] == 8, (
        rec.get("ifc_pds_bad"), rec.get("ifc_pds_bad_n"))
    assert rec["ifc_spatial_orphans_n"] == 9, rec.get("ifc_spatial_orphans_n")
    assert rec["ifc_project_nonspatial_n"] == 1, rec.get("ifc_project_nonspatial_first")
    _pn0 = rec["ifc_project_nonspatial_first"][0]
    assert "#1 IFCPROJECT" in _pn0 and "#11 IFCGEOMETRICREPRESENTATIONSUBCONTEXT" in _pn0, _pn0
    assert rec["ifc_paren_bad_n"] == 2, rec.get("ifc_paren_bad_n")
    assert rec["ifc_guid_bad"] == 0, rec.get("ifc_guid_bad_first")
    assert rec["ifc_guid_dup"] == 0, rec.get("ifc_guid_dup_first")
    ds = serve._hc_ifc_defects("model.ifc", rec)
    blob = "\n".join(ds)
    assert "16 行使用不存在的 IFC4 实体类名" in blob, blob
    assert "IFCCARTIANPOINTLIST2D`→`IFCCARTESIANPOINTLIST2D" in blob, blob
    assert "IFCCARBONINDEXEDPOLYCURVE`→`IFCINDEXEDPOLYCURVE" in blob, blob
    assert "14 行实体参数缺逗号" in blob, blob
    assert "牵涉行号:" in blob, blob
    _m = re.search(r"牵涉行号: ([^；]+)", blob)
    _nums = {int(x) for x in _m.group(1).split(", ")} if _m else set()
    _storey_lns = [i for i, ln in enumerate(_ad_like_ifc().splitlines(), 1)
                   if "IFCBUILDINGSTOREY" in ln]
    assert len(_storey_lns) == 6 and all(i in _nums for i in _storey_lns), (
        _storey_lns, _nums)
    assert "$0." in blob and "$5." in blob and "$,0.0" in blob and "$,5.0" in blob, blob
    assert "IFCBUILDINGSTOREY" in blob, blob
    assert "IFCPROPERTYSET(guid,$,'Name',$,(#p1,#p2));" in blob, blob
    assert "共 78 处 / 46 行均要改" in blob, blob
    assert "#` 与数字之间不得有空格" in blob, blob
    assert "7 处 IfcProduct.Representation 语义关系错误" in blob, blob
    assert "8 个 IfcProductDefinitionShape.Representations 语义错误" in blob, blob
    assert "IFCSHAPEREPRESENTATION(#body_ctx,'Body','SweptSolid',(#EAS))" in blob, blob
    assert "空间层级违反 EXPRESS WR41（9 处）" in blob, blob
    assert "第" in blob and "IFCSITE 未出现在任何 IFCRELAGGREGATES.RelatedObjects（Decomposes 为空）" in blob, blob
    assert "EXPRESS WR41" in blob and "9 处" in blob, blob
    assert "IfcSpace" in blob and "恰好出现 1 次" in blob, blob
    assert "有 1 处 IFCRELAGGREGATES 空间聚合错误" in blob, blob
    assert "#11 IFCGEOMETRICREPRESENTATIONSUBCONTEXT" in blob, blob
    assert "不能聚合几何上下文" in blob, blob


def test_spatial_wr41_site_orphan_message():
    rec = analyze_ifc((
        "ISO-10303-21;\nHEADER;\nENDSEC;\nDATA;\n"
        "#1=IFCPROJECT('0%s',$,'p',$,$,$,$,$,$);\n"
        "#2=IFCSITE('0%s',$,'s',$,$,$,$,$,$,$,$,$,$,$,$,$);\n"
        "#3=IFCBUILDING('0%s',$,'b',$,$,$,$,$,$,$,$,$);\n"
        "#4=IFCBUILDINGSTOREY('0%s',$,'st',$,$,$,$,$,$,$);\n"
        "#5=IFCRELAGGREGATES('0%s',$,$,$,#2,(#3));\n"
        "#6=IFCRELAGGREGATES('0%s',$,$,$,#3,(#4));\n"
        "ENDSEC;\nEND-ISO-10303-21;\n"
        % (_guid(1)[1:], _guid(2)[1:], _guid(3)[1:], _guid(4)[1:],
           _guid(5)[1:], _guid(6)[1:])
    ).encode("latin1"))
    assert rec["ifc_spatial_orphans_n"] == 1, rec.get("ifc_spatial_orphans_first")
    first = rec["ifc_spatial_orphans_first"][0]
    assert "#2 IFCSITE 未出现在任何 IFCRELAGGREGATES.RelatedObjects（Decomposes 为空）" in first, first
    ds = serve._hc_ifc_defects("model.ifc", rec)
    blob = "\n".join(ds)
    assert "空间层级违反 EXPRESS WR41（1 处）" in blob, blob
    assert "第" in blob and "#2 IFCSITE" in blob, blob
    assert "ifcopenshell.api.aggregate.assign_object(model, products=[site], relating_object=project)" in blob, blob
    assert "#rel=IFCRELAGGREGATES(guid,$,$,$,#project,(#site));" in blob, blob
    assert rec["ifc_project_nonspatial_n"] == 0, rec.get("ifc_project_nonspatial_first")


def _minimal_spatial_ifc(extra_lines=(), space_agg=False):
    """Project #1 -> Site #2 -> Building #3 -> Storey #4 -> (Space #5)."""
    lines = [
        "ISO-10303-21;", "HEADER;", "FILE_SCHEMA(('IFC4'));", "ENDSEC;", "DATA;",
        "#1=IFCPROJECT('0%s',$,'p',$,$,$,$,$,$);" % _guid(1)[1:],
        "#2=IFCSITE('0%s',$,'s',$,$,$,$,$,$,$,$,$,$,$,$,$);" % _guid(2)[1:],
        "#3=IFCBUILDING('0%s',$,'b',$,$,$,$,$,$,$,$,$);" % _guid(3)[1:],
        "#4=IFCBUILDINGSTOREY('0%s',$,'st',$,$,$,$,$,$,$);" % _guid(4)[1:],
        "#5=IFCSPACE('0%s',$,'sp',$,$,$,$,$,$,$);" % _guid(5)[1:],
        "#6=IFCRELAGGREGATES('0%s',$,$,$,#1,(#2));" % _guid(6)[1:],
        "#7=IFCRELAGGREGATES('0%s',$,$,$,#2,(#3));" % _guid(7)[1:],
        "#8=IFCRELAGGREGATES('0%s',$,$,$,#3,(#4));" % _guid(8)[1:],
    ]
    if space_agg:
        lines.append("#9=IFCRELAGGREGATES('0%s',$,$,$,#4,(#5));" % _guid(9)[1:])
    lines.extend(extra_lines)
    lines += ["ENDSEC;", "END-ISO-10303-21;"]
    return "\n".join(lines) + "\n"


def test_spatial_wr41_multiple_parents_detected():
    # Two IfcProject both aggregate the same IfcSite (WR41 requires exactly
    # one parent / hiindex(Decomposes)==1).  Old setdefault kept only the
    # first parent and reported 0 orphans.
    rec = analyze_ifc(_minimal_spatial_ifc(space_agg=True, extra_lines=[
        "#10=IFCPROJECT('0%s',$,'p2',$,$,$,$,$,$);" % _guid(10)[1:],
        "#11=IFCRELAGGREGATES('0%s',$,$,$,#10,(#2));" % _guid(11)[1:],
    ]).encode("latin1"))
    assert rec["ifc_spatial_orphans_n"] == 1, rec.get("ifc_spatial_orphans_first")
    first = rec["ifc_spatial_orphans_first"][0]
    assert "#2 IFCSITE 出现在 2 个 IFCRELAGGREGATES.RelatedObjects" in first, first
    assert "#1 IFCPROJECT" in first and "#10 IFCPROJECT" in first, first
    assert rec["ifc_project_nonspatial_n"] == 0, rec.get("ifc_project_nonspatial_first")
    blob = "\n".join(serve._hc_ifc_defects("model.ifc", rec))
    assert "空间层级违反 EXPRESS WR41（1 处）" in blob, blob
    assert "多父级/重复聚合也违反 WR41" in blob, blob


def test_spatial_wr41_orphan_ifcspace_and_legal_space_chain():
    # Space #5 is not aggregated -> orphan IfcSpace must be reported (old
    # code never traversed IFCSPACE and returned 0).
    rec = analyze_ifc(_minimal_spatial_ifc().encode("latin1"))
    assert rec["ifc_spatial_orphans_n"] == 1, rec.get("ifc_spatial_orphans_first")
    first = rec["ifc_spatial_orphans_first"][0]
    assert "#5 IFCSPACE 未出现在任何 IFCRELAGGREGATES.RelatedObjects（Decomposes 为空）" in first, first
    blob = "\n".join(serve._hc_ifc_defects("model.ifc", rec))
    assert "#5 IFCSPACE" in blob and "IfcSpace" in blob, blob
    # Adding Space -> Storey aggregate makes the whole chain legal: 0 orphans,
    # no WR41/project-nonspatial defect.
    rec2 = analyze_ifc(_minimal_spatial_ifc(space_agg=True).encode("latin1"))
    assert rec2["ifc_spatial_orphans_n"] == 0, rec2.get("ifc_spatial_orphans_first")
    assert rec2["ifc_project_nonspatial_n"] == 0, rec2.get("ifc_project_nonspatial_first")
    blob2 = "\n".join(serve._hc_ifc_defects("model.ifc", rec2))
    assert "WR41" not in blob2 and "非空间" not in blob2, blob2


def test_spatial_wr41_project_aggregates_nonspatial_context_and_project_child():
    # AD data-center #13: IfcProject #1 aggregates #11 geometric subcontext.
    rec = analyze_ifc(_minimal_spatial_ifc(space_agg=True, extra_lines=[
        "#11=IFCGEOMETRICREPRESENTATIONSUBCONTEXT('Body','Model',*,*,*,*,$,$,.MODEL_VIEW.,$);",
        "#12=IFCRELAGGREGATES('0%s',$,$,$,#1,(#11));" % _guid(12)[1:],
        "#13=IFCRELAGGREGATES('0%s',$,$,$,#2,(#1));" % _guid(13)[1:],
    ]).encode("latin1"))
    assert rec["ifc_spatial_orphans_n"] == 0, rec.get("ifc_spatial_orphans_first")
    assert rec["ifc_project_nonspatial_n"] == 2, rec.get("ifc_project_nonspatial_first")
    pf = " | ".join(rec["ifc_project_nonspatial_first"])
    assert "#1 IFCPROJECT" in pf and "#11 IFCGEOMETRICREPRESENTATIONSUBCONTEXT" in pf, pf
    assert "IfcProject 不能作任何聚合的子级" in pf, pf
    blob = "\n".join(serve._hc_ifc_defects("model.ifc", rec))
    assert "有 2 处 IFCRELAGGREGATES 空间聚合错误" in blob, blob
    assert "不能聚合几何上下文" in blob and "RepresentationContexts" in blob, blob


def test_good_fixture_has_no_p1_39_false_positives():
    good = (
        "ISO-10303-21;\nHEADER;\nFILE_SCHEMA(('IFC4'));\nENDSEC;\nDATA;\n"
        "#1=IFCPROJECT('0%s',$,'p',$,$,$,$,(#5),#4);\n"
        "#2=IFCSITE('0%s',$,'site',$,$,$,$,$,$,$,$,$,$,$,$,$);\n"
        "#3=IFCCARTESIANPOINT((0.,0.,0.));\n"
        "#4=IFCUNITASSIGNMENT((#20,#21,#19));\n"
        "#5=IFCGEOMETRICREPRESENTATIONCONTEXT($,'Model',3,1.E-05,#6,$);\n"
        "#6=IFCAXIS2PLACEMENT3D(#3,$,$);\n"
        "#7=IFCRECTANGLEPROFILEDEF(.AREA.,$,$,10.0,10.0);\n"
        "#8=IFCDIRECTION((0.,0.,1.));\n"
        "#9=IFCEXTRUDEDAREASOLID(#7,#6,#8,4.0);\n"
        "#10=IFCSHAPEREPRESENTATION(#5,'Body','SweptSolid',(#9));\n"
        "#11=IFCPRODUCTDEFINITIONSHAPE($,$,(#10));\n"
        "#22=IFCLOCALPLACEMENT($,#6);\n"
        "#12=IFCBUILDING('0%s',$,'B',$,$,#22,#11,$,$,$,$,$);\n"
        "#13=IFCBUILDINGSTOREY('0%s',$,'S',$,$,#22,#23,$,$,0.0);\n"
        "#23=IFCPRODUCTDEFINITIONSHAPE($,$,(#24));\n"
        "#24=IFCSHAPEREPRESENTATION(#5,'Body','SweptSolid',(#9));\n"
        "#14=IFCRELAGGREGATES('0%s',$,$,$,#1,(#2));\n"
        "#15=IFCRELAGGREGATES('0%s',$,$,$,#2,(#12));\n"
        "#16=IFCRELAGGREGATES('0%s',$,$,$,#12,(#13));\n"
        "#17=IFCPROPERTYSET('0%s',$,'P',$,(#18));\n"
        "#18=IFCPROPERTYSINGLEVALUE('Height',$,IFCLABEL('4.0'),$);\n"
        "#19=IFCSIUNIT(*,.LENGTHUNIT.,$,.METRE.);\n"
        "#20=IFCSIUNIT(*,.AREAUNIT.,$,.SQUARE_METRE.);\n"
        "#21=IFCSIUNIT(*,.VOLUMEUNIT.,$,.CUBIC_METRE.);\n"
        "ENDSEC;\nEND-ISO-10303-21;\n"
        % (_guid(1)[1:], _guid(2)[1:], _guid(12)[1:], _guid(13)[1:],
           _guid(14)[1:], _guid(15)[1:], _guid(16)[1:], _guid(17)[1:])
    )
    rec = analyze_ifc(good.encode("latin1"))
    assert rec["ifc_bare_hash_ref_n"] == 0, rec.get("ifc_bare_hash_first")
    assert rec["ifc_unknown_class_n"] == 0, rec.get("ifc_unknown_class_first")
    assert rec["ifc_missing_comma_n"] == 0, rec.get("ifc_missing_comma_first")
    assert rec["ifc_rep_bad"] == 0, rec.get("ifc_rep_bad_first")
    assert rec["ifc_pds_bad"] == 0 and rec["ifc_pds_bad_n"] == 0, rec.get("ifc_pds_bad_first")
    assert rec["ifc_spatial_orphans_n"] == 0, rec.get("ifc_spatial_orphans_first")
    assert serve._hc_ifc_defects("model.ifc", rec) == [], serve._hc_ifc_defects("model.ifc", rec)


def _scan_api(src: str, block_ifc: bool = False):
    td = tempfile.mkdtemp()
    os.makedirs(os.path.join(td, "output"))
    open(os.path.join(td, "output", "solution.py"), "w").write(src)
    if block_ifc:
        # Shadow lint is pure AST and must run in the offline CI venv (no
        # ifcopenshell installed): a raising local module simulates that.
        open(os.path.join(td, "ifcopenshell.py"), "w").write(
            "raise ImportError('simulated missing ifcopenshell')\n")
    cfg = {"script": "output/solution.py", "timeout": 30,
           "expect_ifc": False, "out": os.path.join(td, "out.json")}
    r = subprocess.run([sys.executable, "-c", serve.HC_IFC_RUN_PY], cwd=td,
                       env=dict(os.environ, PLE_HC_IN=json.dumps(cfg)),
                       capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr[-400:]
    ir = json.load(open(cfg["out"]))["ifc_run"]
    return [x for x in (ir.get("bad_ifc_api") or [])
            if x[1] == "ifc_local_import_shadow"]


def test_shadow_lint_importfrom_no_top_and_control_flow():
    # 1) top-level import, prior use, later `import ifcopenshell.api.aggregate`
    a = _scan_api(
        "import ifcopenshell\n"
        "def main():\n"
        "    m = ifcopenshell.file(schema='IFC4')\n"
        "    import ifcopenshell.api.aggregate\n"
        "    return m\n"
    )
    assert (4, "ifc_local_import_shadow", "ifcopenshell") in \
        {(x[0], x[1], x[2]) for x in a}, a
    # 2) ImportFrom: binding name (alias) used before the import -> flag
    b = _scan_api(
        "def f():\n"
        "    print(g)\n"
        "    from ifcopenshell import guid as g\n"
        "    return g.new()\n"
    )
    assert (3, "ifc_local_import_shadow", "g") in \
        {(x[0], x[1], x[2]) for x in b}, b
    # 3) no top-level import at all: use before function-local import -> flag
    c = _scan_api(
        "def f():\n"
        "    m = ifcopenshell.file(schema='IFC4')\n"
        "    import ifcopenshell.guid\n"
        "    return ifcopenshell.guid.new(), m\n"
    )
    assert (3, "ifc_local_import_shadow", "ifcopenshell") in \
        {(x[0], x[1], x[2]) for x in c}, c
    # 4) import nested in control flow, name used elsewhere -> flag
    d = _scan_api(
        "def f(flag):\n"
        "    if flag:\n"
        "        import ifcopenshell.guid\n"
        "    return ifcopenshell.guid.new()\n"
    )
    assert (3, "ifc_local_import_shadow", "ifcopenshell") in \
        {(x[0], x[1], x[2]) for x in d}, d
    # 5) legal: direct body import before use -> no flag
    assert _scan_api(
        "def f():\n"
        "    import ifcopenshell.guid\n"
        "    return ifcopenshell.guid.new()\n"
    ) == []
    # 6) legal: ImportFrom binding never used before import -> no flag
    assert _scan_api(
        "import ifcopenshell\n"
        "def f():\n"
        "    from ifcopenshell import guid\n"
        "    return guid.new()\n"
    ) == []
    # 7) no installed ifcopenshell (CI offline venv): shadow lint still works
    e = _scan_api(
        "import ifcopenshell\n"
        "def main():\n"
        "    m = ifcopenshell.file(schema='IFC4')\n"
        "    import ifcopenshell.api.aggregate\n"
        "    return m\n",
        block_ifc=True,
    )
    assert (4, "ifc_local_import_shadow", "ifcopenshell") in \
        {(x[0], x[1], x[2]) for x in e}, e


def test_shadow_crash_section_is_first_and_before_stderr():
    api = [[16, "ifc_local_import_shadow", "ifcopenshell"]]
    sections = serve._hc_ifc_scan_sections({"bad_ifc_api": api})
    assert sections and "最优先" in sections[0][0], sections
    bit = sections[0][1][0]
    assert "第 16 行" in bit and "删除第 16 行" in bit, bit
    assert "UnboundLocalError" in bit and "不要整篇重写" in bit, bit
    assert "移到模块顶层" in bit, bit
    ds = serve._hc_ifc_run_defects({
        "rc": 1, "bad_ifc_api": api, "sec": 1.2,
        "stderr_tail": "Traceback...\nFile line 7\nUnboundLocalError: cannot access local variable 'ifcopenshell'",
    })
    assert len(ds) == 1 and ds[0].startswith("C_SOLUTION_CRASH:"), ds
    d = ds[0]
    pos = d.find("第 16 行")
    assert 0 <= pos < 200, (pos, d[:300])
    assert pos < d.find("stderr 末尾"), d
    # A soft cap finish plan-only prompt must keep hard caps untouched (P1-38).
    assert serve.Agent._hc_convergence_deferrable("hard cap prompt tokens") is False


def test_prompt_templates_cover_ad_fixes():
    s = serve.HC_IFC_STEP_STANDALONE_HINT
    assert "# 27" in s and "78 such refs" in s, "bare # ref warning"
    assert "IFCCARTIANPOINTLIST2D" in s and "IFCCARTESIANPOINTLIST2D" in s, s
    assert "IFCCARBONINDEXEDPOLYCURVE" in s and "IFCINDEXEDPOLYCURVE" in s, s
    assert "IFCPROPERTYSET('0123456789012345678901',$,'DCD_Layout',$,(#27,#28));" in s, s
    assert "Missing comma AFTER `$`" in s and "$0." in s and "$5." in s and "$,0.0" in s and "$,5.0" in s, s
    assert "IFCSHAPEREPRESENTATION(#11,'Body','SweptSolid',(#26))" in s, s
    assert "IFCPRODUCTDEFINITIONSHAPE($,$,(#50))" in s and "NEVER write `IFCPRODUCTDEFINITIONSHAPE($,$,(#26))`" in s, s
    assert "IFCRELAGGREGATES('guid',$,$,$,#1,(#2));" in s, s
    assert "IfcSite Decomposes=0" in s and "WR41" in s, s
    # B2: IfcBuilding 12 attributes: ObjectPlacement is arg 6, Representation
    # arg 7.  The old template put IFCLOCALPLACEMENT inline at arg 9 and #51
    # at arg 10 (CompositionType/ElevationOfRefHeight) -> no_body / schema error.
    _bld = "#12=IFCBUILDING('guid',$,'B1',$,$,#place,#51,$,$,$,$,$);  (ObjectPlacement=#place 如 IFCLOCALPLACEMENT(...), Product Representation=#51 PDS id)"
    assert _bld in s, s
    assert "#12=IFCBUILDING('guid',$,'B1',$,$,$,$,$,IFCLOCALPLACEMENT(...),#51,$,$);" not in s, s
    assert "IfcSpace" in s and "EXACTLY ONCE" in s, s
    assert "NEVER aggregate a geometric context" in s and "#11" in s, s
    assert "IfcProject can never be a RelatedObject" in s, s
    assert "ENDSEC;" in s and "no `#133=` prefix" in s, s
    api = serve.HC_IFC_API_HINT
    assert "products=[site], relating_object=proj" in api, "site->project aggregate"
    assert "UnboundLocalError" in api and "Delete the in-function import" in api, api
    assert "NEVER assign `prod.Representation = solid`" in api, api
    assert "Representations=[rep]" in api, api


def test_offset_plan_sentence_and_negative_summary():
    a = serve.Agent.__new__(serve.Agent)
    # Exact batch AD final_message.md texts (s0/s1 colon cue, s2 period cue).
    ad_s0 = "Let me take a different approach - fix the existing file with targeted edits:"
    ad_s1 = ("Now I need to add the building representation. Let me find where "
             "to insert it in the script:")
    ad_s2 = ("The issue is the `import ifcopenshell.api.aggregate` inside the "
             "`main()` function. Python treats any `import` of a module inside a "
             "function as making that module name a local variable for the entire "
             "function scope. I need to move it to the module level.")
    assert a.incomplete_final_candidate(ad_s0), ad_s0
    assert a.incomplete_final_candidate(ad_s1), ad_s1
    assert a.incomplete_final_candidate(ad_s2), ad_s2
    offset_last = ("The issue is the local import of ifcopenshell.api.aggregate "
                   "inside main(). I need to move it to the module level.")
    assert a.incomplete_final_candidate(offset_last), offset_last
    assert a.incomplete_final_candidate("Next I will remove the shadowing import."), "next"
    assert a.incomplete_final_candidate("I should change line 16."), "should"
    assert not a.incomplete_final_candidate(
        "Delivered solution.py; all checks rc=0, IFC valid with 0 errors."), "summary"
    assert not a.incomplete_final_candidate(
        "Let me know if you need anything else."), "let me know"


def _cap_agent(summary, snap=None, left=600, trigger="", cap=30):
    a = serve.Agent.__new__(serve.Agent)
    a.messages = []
    a.finish_margin = 60
    a.conv_cap = cap
    a.conv_rounds = cap
    a.conv_hard_trigger = trigger
    a._incomplete_final_nudges = 0
    a._cap_finish_nudges = 0
    a._cap_finish_digest = ""
    a.bits = 0
    a.ledger = None
    a._da_cache = {}
    a.hc_snapshot = snap
    a.hc_probe = None  # synthetic agent: use the injected snapshot digest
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


def test_cap_nudge_digest_second_recovery_and_bounds():
    snap_a = {"files": {"output/solution.py": {"sha256": "a" * 64, "size": 10}}}
    snap_b = {"files": {"output/solution.py": {"sha256": "b" * 64, "size": 11}}}
    plan = "The issue is the local import. I need to move it to the module level."

    # 1) no edit after nudge #1 -> exactly one extra nudge (total 2), then stop.
    a, logs, calls = _cap_agent(plan, snap=dict(snap_a))
    text, nudged = asyncio.run(a.finish_cap_with_nudge("cap reached"))
    assert nudged is True and a._cap_finish_nudges == 1, (nudged, a._cap_finish_nudges)
    assert a._cap_finish_digest == serve.Agent.hc_snapshot_digest(a), a._cap_finish_digest
    assert [m["role"] for m in a.messages] == ["user", "assistant", "user"], a.messages
    assert "directly modify the deliverable" in a.messages[-1]["content"], a.messages[-1]
    a.conv_rounds = 30
    text2, nudged2 = asyncio.run(a.finish_cap_with_nudge("cap reached"))
    assert nudged2 is True and a._cap_finish_nudges == 2, (nudged2, a._cap_finish_nudges)
    assert any("incomplete final answer nudge #2 (cap extra recovery)" in x for x in logs), logs
    gate2 = a.messages[-1]["content"]
    assert "这是额外恢复回合：你的第一个工具调用必须直接 edit/write 修改 deliverable 文件内容，禁止只 read_file/hc_probe/重跑校验；改完再验证" in gate2, gate2
    assert len(a.messages) == 6 and a.messages[-1]["role"] == "user", a.messages
    a.conv_rounds = 30
    text3, nudged3 = asyncio.run(a.finish_cap_with_nudge("cap reached"))
    assert nudged3 is False and a._cap_finish_nudges == 2, (nudged3, a._cap_finish_nudges)
    assert any("plan-only final accepted after cap nudge budget exhausted (nudges=2, max=2)" in x for x in logs), logs
    assert len(calls) == 3 and a.messages[-1]["role"] == "user", (calls, a.messages)

    # 2) P1-47: recovery turn edited the deliverable (digest changed) but the
    # reply is STILL plan-only -> one extra bounded nudge, then explicit stop.
    b, blogs, bcalls = _cap_agent(plan, snap=dict(snap_a))
    assert asyncio.run(b.finish_cap_with_nudge("cap"))[1] is True
    b.conv_rounds = 30
    b.hc_snapshot = dict(snap_b)  # edited file
    assert asyncio.run(b.finish_cap_with_nudge("cap"))[1] is True
    assert b._cap_finish_nudges == 2 and len(bcalls) == 2, (
        b._cap_finish_nudges, bcalls)
    assert b._cap_finish_probe["outcome"] == "nudge_2_digest_changed"
    assert b._cap_finish_probe["plan_only_final_accepted"] is False
    assert any("outcome=nudge_2_digest_changed" in x for x in blogs), blogs
    b.conv_rounds = 30
    assert asyncio.run(b.finish_cap_with_nudge("cap"))[1] is False
    assert b._cap_finish_nudges == 2 and len(bcalls) == 3, (
        b._cap_finish_nudges, bcalls)
    assert b._cap_finish_probe["plan_only_final_accepted"] is True
    assert any("plan_only_final_accepted=1" in x
               and "cap_finish_budget_exhausted" in x for x in blogs), blogs
    assert sum("[harness gate]" in m["content"] for m in b.messages) == 2, b.messages

    # 3) P1-42: hard cap trigger uses the same bounded cap-finish nudge path.
    c, clogs, ccalls = _cap_agent(plan, snap=dict(snap_a), trigger="prompt", cap=0)
    assert asyncio.run(c.finish_cap_with_nudge("hard cap"))[1] is True
    assert c._cap_finish_nudges == 1 and ccalls == ["none"], (c._cap_finish_nudges, ccalls)
    assert any("[harness gate]" in m["content"] for m in c.messages), c.messages
    assert any("hard_cap_active=1" in x and "nudges=1" in x for x in clogs), clogs
    assert c.conv_rounds == 0, c.conv_rounds

    # 4) low time margin skips nudge too.
    d, dlogs, _ = _cap_agent(plan, snap=dict(snap_a), left=50)
    assert asyncio.run(d.finish_cap_with_nudge("cap"))[1] is False
    assert any("finish_margin 60s" in x for x in dlogs), dlogs

    # 5) no snapshot attribute (legacy P1-34 style): missing digest still gets
    # the bounded second nudge for a plan-only final, then stops (no crash).
    e, elogs, ecalls = _cap_agent(plan, snap=None)
    assert asyncio.run(e.finish_cap_with_nudge("cap"))[1] is True
    e.conv_rounds = 30
    assert asyncio.run(e.finish_cap_with_nudge("cap"))[1] is True
    assert e._cap_finish_probe["outcome"] == "nudge_2_digest_missing"
    e.conv_rounds = 30
    assert asyncio.run(e.finish_cap_with_nudge("cap"))[1] is False
    assert e._cap_finish_nudges == 2 and len(ecalls) == 3, (
        e._cap_finish_nudges, ecalls)

    # 6) ordinary summary passes through with no nudge.
    f, flogs, fcalls = _cap_agent("Delivered solution.py; all checks rc=0.",
                                  snap=dict(snap_a))
    assert asyncio.run(f.finish_cap_with_nudge("cap"))[1] is False
    assert not any("[harness gate]" in m["content"] for m in f.messages), f.messages
    assert fcalls == ["none"], fcalls

    # 7) real Agent path: fresh async hc_probe overrides stale cached snapshot.
    g, glogs, gcalls = _cap_agent(plan, snap=dict(snap_b))  # stale cache
    live = {"snap": dict(snap_a)}

    async def _fresh_probe():
        g.hc_snapshot = live["snap"]
        return live["snap"]

    g.hc_probe = _fresh_probe
    assert asyncio.run(g.finish_cap_with_nudge("cap"))[1] is True
    assert g._cap_finish_digest == serve.Agent.hc_snapshot_digest(g), g._cap_finish_digest
    g.conv_rounds = 30
    assert asyncio.run(g.finish_cap_with_nudge("cap"))[1] is True  # probe still snap_a -> unchanged
    assert g._cap_finish_nudges == 2, g._cap_finish_nudges

    # 8) real Agent fresh probe failure with a cached snapshot is NOT treated
    # as "unchanged" (QA R197 non-blocking 3): no extra nudge, digest empty.
    h, hlogs, hcalls = _cap_agent(plan, snap=dict(snap_a))
    h.hc_run_script = lambda *a, **k: None  # marker: real-Agent probe path

    async def _fail_probe():
        raise RuntimeError("probe unavailable")

    h.hc_probe = _fail_probe
    assert asyncio.run(h.finish_cap_with_nudge("cap"))[1] is True
    assert h._cap_finish_digest == "", h._cap_finish_digest
    h.conv_rounds = 30
    # Missing digest must not accept a still plan-only final either: bounded
    # second nudge, then explicit plan_only_final_accepted stop.
    assert asyncio.run(h.finish_cap_with_nudge("cap"))[1] is True
    assert h._cap_finish_nudges == 2, h._cap_finish_nudges
    assert h._cap_finish_probe["outcome"] == "nudge_2_digest_missing"
    assert h._cap_finish_probe["digest_changed_label"] == "missing"
    h.conv_rounds = 30
    assert asyncio.run(h.finish_cap_with_nudge("cap"))[1] is False
    assert h._cap_finish_nudges == 2, h._cap_finish_nudges
    assert h._cap_finish_probe["plan_only_final_accepted"] is True
    assert any("outcome=nudge_2_digest_missing" in x for x in hlogs), hlogs
    assert any("plan_only_final_accepted=1" in x for x in hlogs), hlogs


def main():
    test_ad_s0_lint_counts_and_messages()
    test_spatial_wr41_site_orphan_message()
    test_spatial_wr41_multiple_parents_detected()
    test_spatial_wr41_orphan_ifcspace_and_legal_space_chain()
    test_spatial_wr41_project_aggregates_nonspatial_context_and_project_child()
    test_good_fixture_has_no_p1_39_false_positives()
    test_shadow_lint_importfrom_no_top_and_control_flow()
    test_shadow_crash_section_is_first_and_before_stderr()
    test_prompt_templates_cover_ad_fixes()
    test_offset_plan_sentence_and_negative_summary()
    test_cap_nudge_digest_second_recovery_and_bounds()
    print("ok")


if __name__ == "__main__":
    main()
