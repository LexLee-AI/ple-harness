"""P1-54: local IFC MEP clash / connectivity / row-CRAH diagnostics.

Locks in:
  - AABB >2mm clashes produce exact entity labels, IFC STEP line numbers and
    C_MEP_CLASH defects;
  - disconnected service components and row coverage gaps / unreached CRAHs
    produce C_MEP_CONNECTIVITY / C_MEP_COVERAGE defects;
  - schema_only / incomplete diagnostics fail closed via C_MEP_UNVERIFIED and
    can never be treated as a clash/connectivity PASS;
  - a clean connected model passes all three local gates;
  - task semantic detection enables diagnostics for the MEP routing prompt.
"""
import os
import sys

os.environ.setdefault("MODEL_NAME", "deepseek-ai/DeepSeek-V3.2")
os.environ.setdefault("MODEL_BASE_URL", "https://example.invalid/v1")
os.environ.setdefault("MODEL_API_KEY", "dummy")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import serve  # noqa: E402

_NS = {"__name__": "p1_54_mep_test", "__file__": os.path.join(ROOT, "mep.py")}
exec(compile(serve.HC_MEP_PY, "hc_mep.py", "exec"), _NS)  # noqa: S102


class El:
    def __init__(self, cls, name, otype, aabb, eid):
        self.cls = cls
        self.Name = name
        self.ObjectType = otype
        self.Description = ""
        self.IsDefinedBy = []
        self.GlobalId = "G%03d" % eid
        self._id = eid
        self._fake = aabb

    def is_a(self):
        return self.cls

    def id(self):
        return self._id


class F:
    def __init__(self, els):
        self.els = els

    def by_type(self, _t):
        return self.els


def box(x0, y0, z0, x1, y1, z1):
    return [x0, y0, z0, x1, y1, z1]


def diag(els, tmp_path=None, step_lines=None):
    # Functions bind to the exec namespace's globals, so patch that namespace.
    ns = {"__name__": "p1_54_mep_test", "__file__": os.path.join(ROOT, "mep.py")}
    exec(compile(serve.HC_MEP_PY, "hc_mep.py", "exec"), ns)  # noqa: S102
    ns["_mep_aabb"] = lambda e, _s, _g: e._fake
    if step_lines:
        ns["_mep_step_lines"] = lambda _p: step_lines
    path = str(tmp_path / "model.ifc") if tmp_path else "/tmp/none.ifc"
    if tmp_path:
        (tmp_path / "model.ifc").write_text("#1=IFCPROJECT('g',$,'P',$,$,$,$,$,$);\n")
    return ns["_mep_diag"](F(els), path)


def _base_els(clean=True):
    els = []
    eid = 1
    # Two rack rows along x at y=2..3 and y=8..9.
    for y in (2.0, 8.0):
        for i in range(2):
            els.append(El("IfcFurniture", "Rack", "Rack",
                          box(i * 2.0, y, 0.2, i * 2.0 + 1.5, y + 1.0, 2.2), eid))
            eid += 1

    def add(cls, name, otype, aabb):
        nonlocal eid
        els.append(El(cls, name, otype, aabb, eid))
        eid += 1

    # Tray row runs + connector at x=3.9..4.0.
    add("IfcCableTraySegment", "Cable Tray", "Cable Tray", box(0, 1.9, 3.5, 4, 2.1, 3.6))
    add("IfcCableTraySegment", "Cable Tray", "Cable Tray", box(0, 7.9, 3.5, 4, 8.1, 3.6))
    add("IfcCableTraySegment", "Cable Tray", "Cable Tray", box(3.9, 2.1, 3.5, 4.0, 7.9, 3.6))
    # Busway, separated from tray by 400mm in y.
    add("IfcCableSegment", "Busway", "Busway", box(0, 2.5, 2.6, 4, 2.7, 2.8))
    add("IfcCableSegment", "Busway", "Busway", box(0, 8.5, 2.6, 4, 8.7, 2.8))
    add("IfcCableSegment", "Busway", "Busway", box(3.9, 2.7, 2.6, 4.0, 8.5, 2.8))
    # CHW row runs + connector; reaches CRAH at x=4.1.
    add("IfcPipeSegment", "Chilled Water", "CHW", box(0, 1.5, 3.3, 4, 1.7, 3.5))
    add("IfcPipeSegment", "Chilled Water", "CHW", box(0, 7.5, 3.3, 4, 7.7, 3.5))
    add("IfcPipeSegment", "Chilled Water", "CHW", box(3.9, 1.7, 3.3, 4.0, 7.5, 3.5))
    add("IfcBuildingElementProxy", "CRAH-1", "CRAH", box(4.1, 1.5, 0, 5.1, 2.5, 2.0))
    if not clean:
        # Column intersecting the first tray segment (>2mm on all axes).
        add("IfcColumn", "Column C1", "Column", box(0.8, 1.8, 0.0, 1.2, 2.2, 4.0))
    return els


def test_task_detection_semantic():
    inst = ("Route three overhead services ... telecom cable tray, power busway, "
            "chilled-water pipe ... Zero hard clashes ... Connectivity — each "
            "service must form ONE connected network ... every row served ... "
            "chilled water within 2500 mm of every CRAH.")
    assert serve._task_requires_mep_diagnostics(inst) is True
    assert serve._task_requires_mep_diagnostics("Write a memo about concrete.") is False


def test_clean_connected_model_passes_all_three_gates():
    d = diag(_base_els(clean=True))
    assert d["scope"] == "schema+clash+connectivity", d
    assert d["complete"] and not d["schema_only"], d
    assert d["clash_pass"] is True, d["clash"]
    assert d["connectivity_pass"] is True, d["connectivity"]
    assert d["coverage_pass"] is True, d["coverage"]
    assert d["coverage"]["rows_ok"] == 2 and d["coverage"]["crah_ok"] is True, d["coverage"]
    assert serve._hc_mep_defects({"mep_required": True, "mep_diag": d}) == []


def test_clash_disconnect_and_coverage_gap_emit_exact_entity_lines(tmp_path=None):
    import pathlib
    import tempfile
    _td = None
    if tmp_path is None:
        _td = tempfile.TemporaryDirectory()
        tmp_path = pathlib.Path(_td.name)
    try:
        _run_clash_disconnect_coverage(tmp_path)
    finally:
        if _td is not None:
            _td.cleanup()


def _run_clash_disconnect_coverage(tmp_path):
    els = _base_els(clean=False)
    # Disconnect busway row 2 by removing its connector? Instead shift row 2
    # connector to x=5.0 (far away), splitting busway into 2 components.
    for e in els:
        if e.cls == "IfcCableSegment" and e._fake[0] == 3.9 and e._fake[1] == 2.7:
            e._fake = box(3.9, 2.7, 2.6, 4.0, 7.0, 2.8)
        # Make CHW row 2 absent coverage on its right half.
        if e.cls == "IfcPipeSegment" and e.Name.startswith("Chilled"):
            if e._fake[1] == 7.5 and e._fake[3] == 4.0:
                e._fake = box(0, 7.5, 3.3, 1.0, 7.7, 3.5)
        # Move CRAH far away (>2.5m from CHW).
        if e.Name == "CRAH-1":
            e._fake = box(10.0, 10.0, 0, 11.0, 11.0, 2.0)
    lines = {e.id(): 100 + e.id() for e in els}
    d = diag(els, tmp_path, step_lines=lines)
    assert d["complete"] is True and d["schema_only"] is False
    assert d["clash_pass"] is False and d["clash"]["total"] == 1, d["clash"]
    p = d["clash"]["pairs"][0]
    assert p["a"]["ifc_line"] == 105 and p["b"]["ifc_line"] == 115, p
    assert p["overlap_mm"] == 100.0 and "IfcColumn" in p["b"]["label"], p
    assert d["connectivity_pass"] is False
    bsc = d["connectivity"]["services"]["busway"]
    assert bsc["components"] == 2 and bsc["pass"] is False, bsc
    assert d["coverage_pass"] is False
    gaps = d["coverage"]["row_gaps"]
    assert any(g["service"] == "chw" and g["row"] == 2 for g in gaps), gaps
    assert d["coverage"]["crah_ok"] is False, d["coverage"]
    defs = serve._hc_mep_defects({"mep_required": True, "mep_diag": d})
    codes = [x.split(":", 1)[0] for x in defs]
    assert "C_MEP_CLASH" in codes and "C_MEP_CONNECTIVITY" in codes
    assert "C_MEP_COVERAGE" in codes, codes
    clash_s = next(x for x in defs if x.startswith("C_MEP_CLASH:"))
    assert "IFC_L105" in clash_s and "IFC_L115" in clash_s, clash_s
    conn_s = next(x for x in defs if x.startswith("C_MEP_CONNECTIVITY:"))
    assert "busway segments=3 components=2" in conn_s, conn_s
    cov_s = next(x for x in defs if x.startswith("C_MEP_COVERAGE:"))
    assert "row2/chw" in cov_s and "CRAH" in cov_s and "IFC_L" in cov_s, cov_s


def test_schema_only_and_missing_diag_fail_closed():
    # No service routes: analyzer must label schema_only, not pass.
    els = [El("IfcFurniture", "Rack", "Rack", box(0, 0, 0, 1, 1, 2), 1)]
    d = diag(els)
    assert d["schema_only"] is True and d["scope"] == "schema_only", d
    assert d["clash_pass"] is False and d["connectivity_pass"] is False
    assert d["coverage_pass"] is False
    defs = serve._hc_mep_defects({"mep_required": True, "mep_diag": d})
    assert any(x.startswith("C_MEP_UNVERIFIED:") for x in defs), defs
    assert "schema-only validation is NOT a clash/connectivity pass" in " ".join(defs)
    # Missing diag altogether (e.g. hc_ifc_run never produced it).
    defs2 = serve._hc_mep_defects({"mep_required": True})
    assert defs2 and defs2[0].startswith("C_MEP_UNVERIFIED:"), defs2
    # Non-MEP tasks are untouched.
    assert serve._hc_mep_defects({"mep_required": False}) == []


def test_geom_missing_marks_schema_only_not_pass():
    els = _base_els(clean=True)
    # Remove geometry from one service segment: analyzer must report incomplete.
    for e in els:
        if e.cls == "IfcCableTraySegment":
            e._fake = None
            break
    d = diag(els)
    assert d["geom_missing"] >= 1
    assert d["schema_only"] is True and d["complete"] is False, d
    defs = serve._hc_mep_defects({"mep_required": True, "mep_diag": d})
    assert any(x.startswith("C_MEP_UNVERIFIED:") for x in defs), defs


def test_contract_check_runs_hc_mep_helper_and_fails_closed_when_missing():
    import asyncio
    import types

    calls = []

    def make_agent(mep_payload):
        ag = serve.Agent.__new__(serve.Agent)
        ag.hc_contract = None
        ag.hc_snapshot = None
        ag.deliverables = []
        logs = []

        async def log(msg):
            logs.append(msg)

        ag.session = types.SimpleNamespace(
            instruction=("Route overhead telecom cable tray, power busway, "
                         "chilled-water pipe. Zero hard clashes. Connectivity — "
                         "each service must form ONE connected network. Every "
                         "rack row served; chilled water within 2500 mm of "
                         "CRAH. Submit output/solution.py that writes "
                         "sys.argv[1]."),
            log=log)
        ag._hc_ifc_run_cfg = lambda: {
            "script": "output/solution.py", "timeout": 10, "mep_diag": True}

        async def hc_probe():
            return {"files": {}, "dirs": []}

        ag.hc_probe = hc_probe
        ag._latest_python_syntax_error = lambda: _async_none()

        async def save_contract(_spec, _snap, _defects):
            pass

        ag.hc_save_contract = save_contract

        async def hc_run_script(script_name, body, cfg, timeout):
            calls.append((script_name, dict(cfg), len(body)))
            if script_name == serve.HC_IFC_RUN_SCRIPT:
                return {"ifc_run": {
                    "ok": True, "rc": 0, "sec": 0.1, "script": "output/solution.py",
                    "script_has_write": True, "model_path": "/tmp/model.ifc",
                    "expect_ifc": True, "ifc_buildings": 1,
                    "ifc_building_bodies": 1,
                    "ifc_geom_entities": 10,
                }}
            if script_name == serve.HC_MEP_SCRIPT:
                return {"mep_diag": mep_payload}
            return None

        ag.hc_run_script = hc_run_script
        return ag, logs

    # 1) helper returns schema_only: contract check must report C_MEP_UNVERIFIED
    schema_only = {"scope": "schema_only", "schema_only": True, "complete": False,
                   "clash_pass": False, "connectivity_pass": False,
                   "coverage_pass": False, "reason": "geom missing"}
    ag, logs = make_agent(schema_only)
    defs, info = asyncio.run(ag.hc_contract_check())
    assert calls and calls[0][0] == serve.HC_IFC_RUN_SCRIPT, calls
    assert len(calls) == 2, calls
    assert calls[1][0] == serve.HC_MEP_SCRIPT and calls[1][1]["ifc_path"] == "/tmp/model.ifc", calls
    assert any(d.startswith("C_MEP_UNVERIFIED:") for d in defs), defs
    assert info["ifc_run"]["mep_required"] is True
    assert info["ifc_run"]["mep_diag"]["schema_only"] is True
    assert "schema_only" in " ".join(logs), logs

    # 2) helper missing output (timeout/crash): fail closed with C_MEP_UNVERIFIED
    calls.clear()
    ag2, logs2 = make_agent(None)
    defs2, info2 = asyncio.run(ag2.hc_contract_check())
    assert len(calls) == 2, calls
    assert any(d.startswith("C_MEP_UNVERIFIED:") for d in defs2), defs2
    assert "produced no mep_diag" in str(info2["ifc_run"]["mep_diag"].get("reason")), info2


def test_mep_detection_paraphrase_and_set_only_settings():
    # QA B2-2: paraphrased prompt without the literal words clash/connectivity.
    inst = ("Route cable tray, busway and chilled water; no overlaps; "
            "each service must be one continuous run; every row served")
    assert serve._task_requires_mep_diagnostics(inst) is True, inst
    assert serve._task_requires_mep_diagnostics(
        "Route chilled-water pipes; avoid collisions; keep one unbroken network; "
        "all rows served") is True
    assert serve._task_requires_mep_diagnostics("Write a memo about concrete.") is False
    # QA B1-1: ifcopenshell 0.9 ignores attribute assignment; .set() must be used.
    ns = {"__name__": "p1_54_mep_test", "__file__": os.path.join(ROOT, "mep.py")}
    exec(compile(serve.HC_MEP_PY, "hc_mep.py", "exec"), ns)  # noqa: S102

    class _SetOnly:
        def __init__(self):
            self._d = {}

        def set(self, key, val):
            self._d[key] = val

        def get(self, key):
            return self._d.get(key, False)

    class _FakeGeom:
        def settings(self):
            return _SetOnly()

    s = ns["_mep_geom_settings"](_FakeGeom())
    assert s.get("USE_WORLD_COORDS") is True, s._d
    assert s.get("WELD_VERTICES") is False, s._d


def test_real_ifcopenshell_world_coords_applied():
    """QA B1-1 real-IFC4 integration: placements at x=0 / x=10 must not
    collapse to the local origin, and two 9m-apart tray segments must not be
    reported as one connected component."""
    try:
        import tempfile
        import numpy as np
        import ifcopenshell
        import ifcopenshell.api  # noqa: F401
        import ifcopenshell.geom  # noqa: F401
    except Exception as exc:  # offline CI without ifcopenshell: helper test covers .set
        print("real ifcopenshell test skipped:", exc)
        return
    f = ifcopenshell.file(schema="IFC4")
    ifcopenshell.api.run("root.create_entity", f, ifc_class="IfcProject", name="P")
    ifcopenshell.api.run("unit.assign_unit", f)
    ctx = ifcopenshell.api.run("context.add_context", f, context_type="Model")
    body = ifcopenshell.api.run(
        "context.add_context", f, context_type="Model",
        context_identifier="Body", target_view="MODEL_VIEW", parent=ctx)

    def add(cls, name, otype, dims, depth, mat):
        el = ifcopenshell.api.run("root.create_entity", f, ifc_class=cls, name=name)
        el.ObjectType = otype
        prof = ifcopenshell.api.run(
            "profile.add_parameterized_profile", f,
            ifc_class="IfcRectangleProfileDef")
        prof.XDim, prof.YDim = dims
        rep = ifcopenshell.api.run(
            "geometry.add_profile_representation", f, context=body,
            profile=prof, depth=depth)
        ifcopenshell.api.run("geometry.assign_representation", f,
                             product=el, representation=rep)
        ifcopenshell.api.run("geometry.edit_object_placement", f, product=el,
                             matrix=np.array(mat, dtype=float))
        return el

    add("IfcCableCarrierSegment", "CT-1", "Cable Tray", (400, 100), 100,
        [[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 3], [0, 0, 0, 1]])
    add("IfcCableCarrierSegment", "CT-2", "Cable Tray", (400, 100), 100,
        [[1, 0, 0, 10], [0, 1, 0, 0], [0, 0, 1, 3], [0, 0, 0, 1]])
    add("IfcCableSegment", "BW-1", "Busway", (200, 100), 100,
        [[1, 0, 0, 0], [0, 1, 0, 5], [0, 0, 1, 1], [0, 0, 0, 1]])
    add("IfcPipeSegment", "CHW-1", "Chilled Water", (200, 200), 100,
        [[1, 0, 0, 0], [0, 1, 0, -5], [0, 0, 1, 2], [0, 0, 0, 1]])
    tmp = tempfile.mkdtemp(prefix="p1_54_real_ifc_")
    path = os.path.join(tmp, "model.ifc")
    f.write(path)
    ns = {"__name__": "p1_54_real_ifc_test", "__file__": os.path.join(ROOT, "mep.py")}
    exec(compile(serve.HC_MEP_PY, "hc_mep.py", "exec"), ns)  # noqa: S102
    s = ns["_mep_geom_settings"](ifcopenshell.geom)
    assert s.get("USE_WORLD_COORDS") is True, s.get("USE_WORLD_COORDS")
    trays = [e for e in f.by_type("IfcProduct") if e.Name in ("CT-1", "CT-2")]
    boxes = sorted(ns["_mep_aabb"](e, s, ifcopenshell.geom) for e in trays)
    assert abs(boxes[0][2] - 3.0) < 0.05, boxes
    assert abs(boxes[1][0] - 10.0) < 0.5, boxes
    d = ns["_mep_diag"](f, path)
    assert d["complete"] is True and d["scope"] == "schema+clash+connectivity", d
    assert d["counts"].get("tray") == 2, d["counts"]
    tr = d["connectivity"]["services"]["tray"]
    assert tr["components"] == 2 and tr["pass"] is False, tr
    assert d["connectivity_pass"] is False, d["connectivity"]


async def _async_none():
    return None


if __name__ == "__main__":
    test_task_detection_semantic()
    test_clean_connected_model_passes_all_three_gates()
    test_clash_disconnect_and_coverage_gap_emit_exact_entity_lines(None)
    test_schema_only_and_missing_diag_fail_closed()
    test_geom_missing_marks_schema_only_not_pass()
    test_contract_check_runs_hc_mep_helper_and_fails_closed_when_missing()
    test_mep_detection_paraphrase_and_set_only_settings()
    test_real_ifcopenshell_world_coords_applied()
    print("P1-54 standalone tests OK")
