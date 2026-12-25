"""P1-41: IFC4 schema static lint (batch AE mep/offset evidence).

Evidence (2026-12-25, @e0d206b):
- AE mep `17829073909`: grader ERR_VALIDATE 385 = 257 IfcProduct.ObjectPlacement
  directly pointing at IfcAxis2Placement3D (128 IfcColumn + 128 IfcFurniture +
  1 IfcSpace) + 128 IfcColumn PredefinedType=.USERDEFINED. with empty ObjectType.
- AE offset `17829146598`: grader ERR_VALIDATE 32 = 1
  IfcGeometricRepresentationContext missing WorldCoordinateSystem + 13
  IfcAxis2Placement3D Axis parallel RefDirection (5 busway + 8 CHW) + 18
  IfcExtrudedAreaSolid.ExtrudedDirection z=0 (5 tray + 5 busway + 8 CHW).
- Real final solution.py fixtures are byte-exact AE outputs (mep 10,320 B;
  offset 17,761 B / sha256 00401062...).  mep model.ifc was generated from the
  real mep script; offset model was generated from the real script with the
  missing WCS restored for 0.9.0 runtime then stripped back to `$`, reproducing
  grader validate(express_rules=True) exactly 385 / 32 errors.
"""
import gzip
import json
import os
import subprocess
import sys
import tempfile

os.environ.setdefault("MODEL_NAME", "deepseek-ai/DeepSeek-V3.2")
os.environ.setdefault("MODEL_BASE_URL", "https://example.invalid/v1")
os.environ.setdefault("MODEL_API_KEY", "dummy")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FIX = os.path.join(ROOT, "tests", "fixtures")
sys.path.insert(0, ROOT)
import serve  # noqa: E402

_NS = {"__name__": "hc_probe_test"}
exec(compile(serve.HC_PROBE_PY, "hc_probe.py", "exec"), _NS)  # noqa: S102
analyze_ifc = _NS["analyze_ifc"]

_RUN_NS = {"__name__": "ifc_run_test"}
exec(compile(serve.HC_IFC_RUN_PY, "ifc_run.py", "exec"), _RUN_NS)  # noqa: S102
scan_schema = _RUN_NS["_scan_bad_ifc_schema_patterns"]

KEYS = (
    "ifc_object_placement_type_n",
    "ifc_userdefined_no_objecttype_n",
    "ifc_context_missing_wcs_n",
    "ifc_axis_ref_parallel_n",
    "ifc_extruded_dir_perp_n",
)


def _guid(n: int) -> str:
    body = "%021d" % n
    assert len(body) == 21
    return "0" + body


def _ifc(lines) -> bytes:
    head = [
        "ISO-10303-21;",
        "HEADER;",
        "FILE_DESCRIPTION(('ViewDefinition [CoordinationView]'),'2;1');",
        "FILE_NAME('m.ifc','2026-01-01T00:00:00',(''),(''),'','','');",
        "FILE_SCHEMA(('IFC4'));",
        "ENDSEC;",
        "DATA;",
    ]
    tail = ["ENDSEC;", "END-ISO-10303-21;"]
    return ("\n".join(head + list(lines) + tail) + "\n").encode("latin1")


def _base_entities():
    return [
        "#1=IFCPROJECT('%s',$,'P',$,$,$,$,(#10),#5);" % _guid(1),
        "#2=IFCSIUNIT(*,.LENGTHUNIT.,$,.METRE.);",
        "#3=IFCSIUNIT(*,.AREAUNIT.,$,.SQUARE_METRE.);",
        "#4=IFCSIUNIT(*,.VOLUMEUNIT.,$,.CUBIC_METRE.);",
        "#5=IFCUNITASSIGNMENT((#2,#3,#4));",
        "#6=IFCCARTESIANPOINT((0.,0.,0.));",
        "#7=IFCDIRECTION((0.,0.,1.));",
        "#8=IFCDIRECTION((1.,0.,0.));",
        "#9=IFCAXIS2PLACEMENT3D(#6,#7,#8);",
        "#10=IFCGEOMETRICREPRESENTATIONCONTEXT($,'Model',3,1.E-05,#9,$);",
        "#11=IFCLOCALPLACEMENT($,#9);",
        "#12=IFCRECTANGLEPROFILEDEF(.AREA.,$,$,10.0,10.0);",
        "#13=IFCEXTRUDEDAREASOLID(#12,#9,#7,4.0);",
    ]


def _good_rec():
    ents = _base_entities() + [
        "#14=IFCSHAPEREPRESENTATION(#10,'Body','SweptSolid',(#13));",
        "#15=IFCPRODUCTDEFINITIONSHAPE($,$,(#14));",
        "#16=IFCCOLUMN('%s',$,'C1',$,'Column',#11,#15,$,.USERDEFINED.);" % _guid(16),
        "#17=IFCCOLUMN('%s',$,'C2',$,$,#11,#15,$,.COLUMN.);" % _guid(17),
        "#18=IFCSITE('%s',$,'SITE',$,$,$,$,$,$,$,$,$,$,$,$,$);" % _guid(18),
        "#19=IFCBUILDING('%s',$,'B1',$,$,#11,#15,$,$,$,$,$);" % _guid(19),
        "#20=IFCRELAGGREGATES('%s',$,$,$,#1,(#18));" % _guid(20),
        "#21=IFCRELAGGREGATES('%s',$,$,$,#18,(#19));" % _guid(21),
        "#22=IFCGEOMETRICREPRESENTATIONSUBCONTEXT('Body','Model',*,*,*,*,#10,$,.MODEL_VIEW.,$);",
        "#23=IFCCOLUMNTYPE('%s',$,'CT',$,$,$,$,$,$,$,.USERDEFINED.);" % _guid(23),
    ]
    return analyze_ifc(_ifc(ents))


def _mep_like_ifc() -> bytes:
    """Compact fixture reproducing AE mep: 257 placement + 128 USERDEFINED."""
    ents = _base_entities()
    # 128 columns: both bad ObjectPlacement and USERDEFINED missing ObjectType
    for i in range(128):
        ents.append(
            "#%d=IFCCOLUMN('%s',$,'Column_%d',$,$,#9,$,$,.USERDEFINED.);"
            % (100 + i, _guid(100 + i), i))
    # 128 furniture: bad ObjectPlacement only (ObjectType='Rack' is set)
    for i in range(128):
        ents.append(
            "#%d=IFCFURNITURE('%s',$,'Rack_%d',$,'Rack',#9,$,$,.USERDEFINED.);"
            % (300 + i, _guid(300 + i), i))
    # 1 IfcSpace: bad ObjectPlacement
    ents.append(
        "#500=IFCSPACE('%s',$,'Data Hall',$,$,#9,$,$,$,$,$);" % _guid(500))
    return _ifc(ents)


def _offset_like_ifc() -> bytes:
    """Compact fixture reproducing AE offset: 1 WCS + 13 Axis∥Ref + 18 EAS."""
    ents = _base_entities()
    # Drop the good context; replace with one missing WorldCoordinateSystem.
    ents = [x for x in ents if not x.startswith("#10=")]
    ents.append(
        "#10=IFCGEOMETRICREPRESENTATIONCONTEXT('Body','Model',3,1.E-05,$,$);")
    # 5 tray + 5 busway + 7 CHW = 17? Use exactly 13 parallel placements and
    # 18 extruded directions: 13 bad placements + 5 valid ones; 18 bad EAS + 0.
    ents.append("#30=IFCDIRECTION((0.,1.,0.));")
    ents.append("#31=IFCDIRECTION((1.,0.,0.));")
    for i in range(13):
        # Axis == RefDirection == (0,1,0) -> zero cross product.
        ents.append(
            "#%d=IFCAXIS2PLACEMENT3D(#6,#30,#30);" % (200 + i))
    for i in range(18):
        # ExtrudedDirection z == 0 -> ValidExtrusionDirection fails.
        ents.append(
            "#%d=IFCEXTRUDEDAREASOLID(#12,#9,#31,4.0);" % (400 + i))
    return _ifc(ents)


def test_good_fixture_and_edge_cases():
    rec = _good_rec()
    assert [rec[k] for k in KEYS] == [0, 0, 0, 0, 0], rec
    assert rec["ifc_rep_bad"] == 0 and rec["ifc_pds_bad"] == 0

    # Extra negative/positive entity-level checks.
    ents = _base_entities()
    ents += [
        # orthogonal axis/ref: valid
        "#40=IFCAXIS2PLACEMENT3D(#6,#31,#32);",
        "#31=IFCDIRECTION((1.,0.,0.));",
        "#32=IFCDIRECTION((0.,1.,0.));",
        # anti-parallel axis/ref: cross product zero -> flag
        "#41=IFCAXIS2PLACEMENT3D(#6,#33,#34);",
        "#33=IFCDIRECTION((0.,0.,1.));",
        "#34=IFCDIRECTION((0.,0.,-2.));",
        # missing both Axis and RefDirection: optional pair, no parallel flag
        "#42=IFCAXIS2PLACEMENT3D(#6,$,$);",
        # context WCS present: valid
        "#43=IFCGEOMETRICREPRESENTATIONCONTEXT('Body','Model',3,1.E-05,#40,$);",
        # subcontext inherits WCS via derived `*`: must not be flagged
        "#44=IFCGEOMETRICREPRESENTATIONSUBCONTEXT('Body','Model',*,*,*,*,#43,$,.MODEL_VIEW.,$);",
        # EAS z!=0 valid vs z==0 invalid
        "#45=IFCEXTRUDEDAREASOLID(#12,#40,#7,2.0);",
        "#46=IFCEXTRUDEDAREASOLID(#12,#40,#32,2.0);",
        # USERDEFINED with ObjectType set is valid
        "#47=IFCCOLUMN('%s',$,'C3',$,'Column',#11,$,$,.USERDEFINED.);" % _guid(47),
        # empty ObjectType + USERDEFINED -> flag
        "#48=IFCCOLUMN('%s',$,'C4',$,$,#11,$,$,.USERDEFINED.);" % _guid(48),
    ]
    r = analyze_ifc(_ifc(ents))
    assert r["ifc_axis_ref_parallel_n"] == 1, r["ifc_axis_ref_parallel_first"]
    assert r["ifc_extruded_dir_perp_n"] == 1, r["ifc_extruded_dir_perp_first"]
    assert r["ifc_userdefined_no_objecttype_n"] == 1
    assert r["ifc_context_missing_wcs_n"] == 0
    assert r["ifc_object_placement_type_n"] == 0


def test_ae_mep_real_model_and_like_fixture():
    rec = analyze_ifc(_mep_like_ifc())
    assert [rec[k] for k in KEYS] == [257, 128, 0, 0, 0], rec
    assert any("IFCCOLUMN" in x for x in rec["ifc_object_placement_type_first"])
    assert any("IFCCOLUMN" in x for x in rec["ifc_userdefined_no_objecttype_first"])

    gz = os.path.join(FIX, "p1_41_ae_mep_model.ifc.gz")
    real = analyze_ifc(gzip.open(gz, "rb").read())
    assert [real[k] for k in KEYS] == [257, 128, 0, 0, 0], real
    assert real["ifc_pds_bad_n"] == 0 and real["ifc_rep_bad"] == 0
    assert real["ifc_missing_globalid_n"] == 0 and real["ifc_guid_bad"] == 0
    assert "IFCSPACE" in real["ifc_object_placement_type_first"][0]

    ds = serve._hc_ifc_defects("model.ifc", real)
    blob = "\n".join(ds)
    assert len([d for d in ds if d.startswith("C_IFC_SCHEMA:")]) == 2, ds
    assert "257 处 IfcProduct.ObjectPlacement" in blob
    assert "128 个实体 PredefinedType=.USERDEFINED." in blob
    assert "IfcLocalPlacement" in blob and "ObjectType" in blob


def test_ae_offset_real_model_and_like_fixture():
    rec = analyze_ifc(_offset_like_ifc())
    assert [rec[k] for k in KEYS] == [0, 0, 1, 13, 18], rec
    assert "IFCGEOMETRICREPRESENTATIONCONTEXT" in rec["ifc_context_missing_wcs_first"][0]
    assert "Axis=(0,1,0)" in rec["ifc_axis_ref_parallel_first"][0]
    assert "ExtrudedDirection=(1,0,0)" in rec["ifc_extruded_dir_perp_first"][0]

    gz = os.path.join(FIX, "p1_41_ae_offset_model.ifc.gz")
    real = analyze_ifc(gzip.open(gz, "rb").read())
    assert [real[k] for k in KEYS] == [0, 0, 1, 13, 18], real
    assert real["ifc_pds_bad_n"] == 0 and real["ifc_rep_bad"] == 0
    assert real["ifc_missing_globalid_n"] == 0 and real["ifc_guid_bad"] == 0

    ds = serve._hc_ifc_defects("model.ifc", real)
    blob = "\n".join(ds)
    assert len([d for d in ds if d.startswith("C_IFC_SCHEMA:")]) == 3, ds
    assert "1 个 IfcGeometricRepresentationContext 缺必填的第 5 参 WorldCoordinateSystem" in blob
    assert "13 个 IfcAxis2Placement3D 的 Axis 与 RefDirection 平行" in blob
    assert "18 个 IfcExtrudedAreaSolid.ExtrudedDirection" in blob
    assert "ValidExtrusionDirection" in blob
    assert "AxisToRefDirPosition" in blob


def test_ast_scan_real_ae_solution_fixtures():
    mep = os.path.join(FIX, "p1_41_ae_mep_solution.py")
    off = os.path.join(FIX, "p1_41_ae_offset_solution.py")
    rm = scan_schema(mep)
    ro = scan_schema(off)
    by_kind = lambda rows: {
        k: [r for r in rows if r[1] == k]
        for k in (
            "ifc_object_placement_type",
            "ifc_userdefined_no_objecttype",
            "ifc_context_missing_wcs",
            "ifc_axis_ref_parallel",
            "ifc_extruded_dir_perp",
        )
    }
    km, ko = by_kind(rm), by_kind(ro)
    assert len(km["ifc_object_placement_type"]) == 4, rm
    assert {r[0] for r in km["ifc_object_placement_type"]} == {52, 109, 134, 163}
    assert len(km["ifc_userdefined_no_objecttype"]) == 1 and \
        km["ifc_userdefined_no_objecttype"][0][0] == 101, rm
    assert not km["ifc_context_missing_wcs"] and not km["ifc_axis_ref_parallel"]
    assert not km["ifc_extruded_dir_perp"]

    assert len(ko["ifc_context_missing_wcs"]) == 3, ro
    assert {r[0] for r in ko["ifc_context_missing_wcs"]} == {85, 127, 168}
    assert len(ko["ifc_axis_ref_parallel"]) == 5, ro
    assert {r[0] for r in ko["ifc_axis_ref_parallel"]} == {80, 119, 122, 160, 163}
    assert len(ko["ifc_extruded_dir_perp"]) == 3, ro
    assert {r[0] for r in ko["ifc_extruded_dir_perp"]} == {81, 123, 164}
    assert not ko["ifc_object_placement_type"]
    assert not ko["ifc_userdefined_no_objecttype"]


def test_ast_scan_negative_and_direct_patterns():
    good = (
        "import ifcopenshell\n"
        "def build(m, prof):\n"
        "  axis = m.create_entity('IfcAxis2Placement3D', Location=pt, "
        "Axis=m.create_entity('IfcDirection', DirectionRatios=(0.,0.,1.)), "
        "RefDirection=m.create_entity('IfcDirection', DirectionRatios=(1.,0.,0.)))\n"
        "  lp = m.create_entity('IfcLocalPlacement', PlacementRelTo=None, RelativePlacement=axis)\n"
        "  col = ifcopenshell.api.root.create_entity(m, ifc_class='IfcColumn', "
        "predefined_type='USERDEFINED', name='C')\n"
        "  col.ObjectType = 'Column'\n"
        "  col.ObjectPlacement = lp\n"
        "  ctx = m.create_entity('IfcGeometricRepresentationContext', "
        "ContextIdentifier='Body', ContextType='Model', CoordinateSpaceDimension=3, "
        "Precision=1e-5, WorldCoordinateSystem=axis)\n"
        "  pos = m.create_entity('IfcAxis2Placement3D', Location=pt, "
        "Axis=m.create_entity('IfcDirection', DirectionRatios=(1.,0.,0.)), "
        "RefDirection=m.create_entity('IfcDirection', DirectionRatios=(0.,1.,0.)))\n"
        "  solid = m.create_entity('IfcExtrudedAreaSolid', SweptArea=prof, Position=pos, "
        "ExtrudedDirection=m.create_entity('IfcDirection', DirectionRatios=(0.,0.,1.)), Depth=3.0)\n"
    )
    bad = (
        "import ifcopenshell\n"
        "def bad(m, prof, pt, prod):\n"
        "  m.create_entity('IfcGeometricRepresentationContext', ContextIdentifier='Body', "
        "ContextType='Model', CoordinateSpaceDimension=3, Precision=1e-5)\n"
        "  d1 = m.create_entity('IfcDirection', DirectionRatios=(0.,1.,0.))\n"
        "  d2 = m.create_entity('IfcDirection', DirectionRatios=(0.,1.,0.))\n"
        "  m.create_entity('IfcAxis2Placement3D', Location=pt, Axis=d1, RefDirection=d2)\n"
        "  m.create_entity('IfcExtrudedAreaSolid', SweptArea=prof, Position=pt, "
        "ExtrudedDirection=m.create_entity('IfcDirection', DirectionRatios=(1.,0.,0.)), Depth=3.0)\n"
        "  axis = m.create_entity('IfcAxis2Placement3D', Location=pt)\n"
        "  prod.ObjectPlacement = axis\n"
        "  col = ifcopenshell.api.root.create_entity(m, ifc_class='IfcColumn', "
        "predefined_type='USERDEFINED')\n"
    )
    with tempfile.TemporaryDirectory() as td:
        pg = os.path.join(td, "good.py")
        pb = os.path.join(td, "bad.py")
        open(pg, "w").write(good)
        open(pb, "w").write(bad)
        assert scan_schema(pg) == [], scan_schema(pg)
        rows = scan_schema(pb)
        kinds = {r[1] for r in rows}
        assert kinds == {
            "ifc_object_placement_type",
            "ifc_userdefined_no_objecttype",
            "ifc_context_missing_wcs",
            "ifc_axis_ref_parallel",
            "ifc_extruded_dir_perp",
        }, rows


def test_ast_scanner_runs_without_ifcopenshell():
    """CI has no ifcopenshell: prove the AST scanner never imports it."""
    code = (
        "import os, sys\n"
        "sys.path.insert(0, %r)\n"
        "import serve\n"
        "ns = {'__name__': 'probe'}\n"
        "exec(compile(serve.HC_IFC_RUN_PY, 'ifc_run.py', 'exec'), ns)\n"
        "rows = ns['_scan_bad_ifc_schema_patterns'](%r)\n"
        "print(','.join(sorted({r[1] for r in rows})))\n"
    ) % (ROOT, os.path.join(FIX, "p1_41_ae_offset_solution.py"))
    with tempfile.TemporaryDirectory() as td:
        open(os.path.join(td, "ifcopenshell.py"), "w").write(
            "raise ImportError('simulated missing ifcopenshell')\n")
        env = dict(os.environ, PYTHONPATH=td)
        r = subprocess.run([sys.executable, "-c", code], env=env,
                           capture_output=True, text=True, timeout=60)
        assert r.returncode == 0, r.stderr[-500:]
        assert "ifc_context_missing_wcs" in r.stdout, r.stdout
        assert "ifc_axis_ref_parallel" in r.stdout, r.stdout
        assert "ifc_extruded_dir_perp" in r.stdout, r.stdout
        assert "ifc_object_placement_type" not in r.stdout


def test_hints_cover_four_rules_and_minimal_snippets():
    api = serve.HC_IFC_API_HINT
    step = serve.HC_IFC_STEP_STANDALONE_HINT
    for h, label in ((api, "API"), (step, "STEP")):
        assert h.startswith("IFC4 SCHEMA HARD RULES — 4 rules"), (label, h[:100])
        for name in (
            "ifc_object_placement_type",
            "ifc_userdefined_no_objecttype",
            "ifc_context_missing_wcs",
            "ifc_axis_ref_parallel",
            "ifc_extruded_dir_perp",
        ):
            assert name in h, (label, name)
        assert "4 rules" in h and "validate" in h
    assert "create_entity" not in step
    assert "WorldCoordinateSystem=axis0" in api
    assert "col.ObjectType = 'Column'" in api
    assert "PlacementRelTo=parent.ObjectPlacement" in api
    assert "DirectionRatios=(0.0,0.0,1.0)" in api
    assert "IFCLOCALPLACEMENT(#parent,#21)" in step
    assert "IFCCOLUMN(guid,$,'C1',$,'Column',#20,#30,$,.USERDEFINED.);" in step
    assert "IFCCOLUMN(guid,$,'C1',$,$,#20,#30,$,.COLUMN.);" in step
    assert "'COLUMN'" not in step, "STEP enum must be .COLUMN., not Python/string 'COLUMN'"
    assert "json_logger" in step and "express_rules=True" in step
    assert "python -c" in step and "ifcopenshell.open" in step
    assert "IFCGEOMETRICREPRESENTATIONCONTEXT('Body','Model',3,1.E-05,#9,$);" in step
    assert "IFCEXTRUDEDAREASOLID(#profile,#21,#u,9.0);" in step

    p_api = serve.hc_fix_prompt(["C_IFC_SCHEMA: x"], 1, 3, standalone_ifc=False)
    p_step = serve.hc_fix_prompt(["C_IFC_SCHEMA: x"], 1, 3, standalone_ifc=True)
    assert p_api.find("IFC4 SCHEMA HARD RULES") < p_api.find("IFC 0.8.5 API pitfalls")
    assert p_step.find("IFC4 SCHEMA HARD RULES") < p_step.find("STANDALONE IFC (STEP)")
    assert "ifc_object_placement_type" in p_api and "ifc_object_placement_type" in p_step


def test_qa_r199_regressions():
    """QA R199 blockers B1/B3 + WCS/ObjectType non-blocking fixes."""
    def scan_code(code):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, "solution.py")
            open(path, "w", encoding="utf-8").write(code)
            return scan_schema(path)

    def kinds(rows):
        return {r[1]: r for r in rows}

    # B1: Ifc*Type / Ifc*Style use ElementType, never ObjectType; must not hit.
    type_src = (
        "import ifcopenshell, ifcopenshell.api.root\n"
        "m = ifcopenshell.file(schema='IFC4')\n"
        "t = ifcopenshell.api.root.create_entity(m, ifc_class='IfcColumnType', "
        "predefined_type='USERDEFINED', name='CT')\n"
        "t.ElementType = 'Column'\n"
    )
    assert scan_code(type_src) == [], scan_code(type_src)
    style_src = (
        "import ifcopenshell, ifcopenshell.api.root\n"
        "m = ifcopenshell.file(schema='IFC4')\n"
        "s = ifcopenshell.api.root.create_entity(m, ifc_class='IfcDoorStyle', "
        "predefined_type='USERDEFINED', name='DS')\n"
        "s.ElementType = 'Door'\n"
    )
    assert scan_code(style_src) == [], scan_code(style_src)
    # Real IfcColumn still flags.
    col_bad = (
        "import ifcopenshell, ifcopenshell.api.root\n"
        "m = ifcopenshell.file(schema='IFC4')\n"
        "c = ifcopenshell.api.root.create_entity(m, ifc_class='IfcColumn', "
        "predefined_type='USERDEFINED', name='C')\n"
    )
    assert {r[1] for r in scan_code(col_bad)} == {"ifc_userdefined_no_objecttype"}

    # B3: sequential reassignments must use the latest reaching assignment.
    reassign_extruded = (
        "import ifcopenshell\n"
        "m = ifcopenshell.file(schema='IFC4')\n"
        "p = m.create_entity('IfcRectangleProfileDef', ProfileType='AREA', XDim=1., YDim=1.)\n"
        "pos = m.create_entity('IfcAxis2Placement3D', Location=m.create_entity("
        "'IfcCartesianPoint', Coordinates=(0.,0.,0.)))\n"
        "d = m.create_entity('IfcDirection', DirectionRatios=(1.,0.,0.))\n"
        "d = m.create_entity('IfcDirection', DirectionRatios=(0.,0.,1.))\n"
        "s = m.create_entity('IfcExtrudedAreaSolid', SweptArea=p, Position=pos, "
        "ExtrudedDirection=d, Depth=3.)\n"
    )
    assert scan_code(reassign_extruded) == [], scan_code(reassign_extruded)
    reassign_axis = (
        "import ifcopenshell\n"
        "m = ifcopenshell.file(schema='IFC4')\n"
        "a = m.create_entity('IfcDirection', DirectionRatios=(0.,1.,0.))\n"
        "r = m.create_entity('IfcDirection', DirectionRatios=(0.,1.,0.))\n"
        "a = m.create_entity('IfcDirection', DirectionRatios=(0.,0.,1.))\n"
        "r = m.create_entity('IfcDirection', DirectionRatios=(1.,0.,0.))\n"
        "ap = m.create_entity('IfcAxis2Placement3D', Location=m.create_entity("
        "'IfcCartesianPoint', Coordinates=(0.,0.,0.)), Axis=a, RefDirection=r)\n"
    )
    assert scan_code(reassign_axis) == [], scan_code(reassign_axis)

    # B3: if/else branch merge must keep a bad branch's value (both branches
    # are possible at the join), so offset-style branch defects stay flagged.
    if_else_bad = (
        "import ifcopenshell\n"
        "def probe(m, prof, cond):\n"
        "    if cond:\n"
        "        d = m.create_entity('IfcDirection', DirectionRatios=(1.,0.,0.))\n"
        "    else:\n"
        "        d = m.create_entity('IfcDirection', DirectionRatios=(0.,0.,1.))\n"
        "    return m.create_entity('IfcExtrudedAreaSolid', SweptArea=prof, "
        "ExtrudedDirection=d, Depth=3.)\n"
    )
    rows = scan_code(if_else_bad)
    assert {r[1] for r in rows} == {"ifc_extruded_dir_perp"}, rows
    if_else_axis = (
        "import ifcopenshell\n"
        "def probe(m, pt, cond):\n"
        "    if cond:\n"
        "        a = m.create_entity('IfcDirection', DirectionRatios=(0.,1.,0.))\n"
        "        r = m.create_entity('IfcDirection', DirectionRatios=(0.,1.,0.))\n"
        "    else:\n"
        "        a = m.create_entity('IfcDirection', DirectionRatios=(1.,0.,0.))\n"
        "        r = m.create_entity('IfcDirection', DirectionRatios=(0.,1.,0.))\n"
        "    return m.create_entity('IfcAxis2Placement3D', Location=pt, Axis=a, RefDirection=r)\n"
    )
    rows = scan_code(if_else_axis)
    assert {r[1] for r in rows} == {"ifc_axis_ref_parallel"}, rows

    # Non-blocking 1: explicit positional None / '$' as attribute 5 is a
    # missing WCS and must be flagged; a real positional axis is valid.
    for bad_wcs in ("None", "'$'"):
        src = (
            "import ifcopenshell\n"
            "m = ifcopenshell.file(schema='IFC4')\n"
            "ctx = m.create_entity('IfcGeometricRepresentationContext', "
            "'Body', 'Model', 3, 1e-5, %s)\n" % bad_wcs
        )
        rows = scan_code(src)
        assert "ifc_context_missing_wcs" in kinds(rows), (bad_wcs, rows)
    wcs_ok = (
        "import ifcopenshell\n"
        "m = ifcopenshell.file(schema='IFC4')\n"
        "ax = m.create_entity('IfcAxis2Placement3D')\n"
        "ctx = m.create_entity('IfcGeometricRepresentationContext', "
        "'Body', 'Model', 3, 1e-5, ax)\n"
    )
    assert scan_code(wcs_ok) == [], scan_code(wcs_ok)

    # Non-blocking 2: a later empty/None ObjectType assignment is not set.
    for val in ("''", "None"):
        src = (
            "import ifcopenshell, ifcopenshell.api.root\n"
            "m = ifcopenshell.file(schema='IFC4')\n"
            "c = ifcopenshell.api.root.create_entity(m, ifc_class='IfcColumn', "
            "predefined_type='USERDEFINED')\n"
            "c.ObjectType = %s\n" % val
        )
        rows = scan_code(src)
        assert "ifc_userdefined_no_objecttype" in kinds(rows), (val, rows)
    fixed_later = (
        "import ifcopenshell, ifcopenshell.api.root\n"
        "m = ifcopenshell.file(schema='IFC4')\n"
        "c = ifcopenshell.api.root.create_entity(m, ifc_class='IfcColumn', "
        "predefined_type='USERDEFINED')\n"
        "c.ObjectType = ''\n"
        "c.ObjectType = 'Column'\n"
    )
    assert scan_code(fixed_later) == [], scan_code(fixed_later)


def test_probe_schema_section_and_crash_wiring():
    ir = {
        "script": "output/solution.py",
        "ok": True,
        "rc": 1,
        "sec": 0.2,
        "stderr_tail": "AttributeError: ...",
        "bad_ifc_schema_patterns": [
            [109, "ifc_object_placement_type",
             "ObjectPlacement 直接赋 IfcAxis2Placement3D（必须包 IfcLocalPlacement）"],
            [85, "ifc_context_missing_wcs",
             "IfcGeometricRepresentationContext 缺第 5 参 WorldCoordinateSystem"],
        ],
    }
    ds = serve._hc_ifc_run_defects(ir)
    assert len(ds) == 1 and ds[0].startswith("C_SOLUTION_CRASH:"), ds
    assert "脚本中 IFC4 schema 静态反模式" in ds[0], ds[0]
    assert "ifc_object_placement_type" in ds[0]
    assert "IfcLocalPlacement" in ds[0]
    assert "WorldCoordinateSystem" in ds[0]
    assert ds[0].find("静态反模式") < ds[0].find("stderr 末尾"), ds[0]

    # rc==0 path still surfaces the static findings as C_IFC_SCHEMA
    ir2 = dict(ir, rc=0, ifc_header_ok=True, ifc_step_body=True,
               ifc_buildings=1, ifc_building_bodies=1, ifc_projects=1,
               ifc_project_units_ok=True, ifc_length_unit_ok=True,
               ifc_sites=0, expect_ifc=True)
    ds2 = serve._hc_ifc_run_defects(ir2)
    assert any("静态反模式" in d and "ifc_object_placement_type" in d for d in ds2), ds2


def main():
    test_good_fixture_and_edge_cases()
    test_ae_mep_real_model_and_like_fixture()
    test_ae_offset_real_model_and_like_fixture()
    test_ast_scan_real_ae_solution_fixtures()
    test_ast_scan_negative_and_direct_patterns()
    test_ast_scanner_runs_without_ifcopenshell()
    test_hints_cover_four_rules_and_minimal_snippets()
    test_qa_r199_regressions()
    test_probe_schema_section_and_crash_wiring()
    print("ok")


if __name__ == "__main__":
    main()