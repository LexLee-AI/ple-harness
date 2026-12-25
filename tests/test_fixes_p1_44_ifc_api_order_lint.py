"""P1-44: IFC API call-order + PlacementRelTo parent static lint.

Evidence (batch AI kit0 data-hall-mep-routing, run 51750569233 @877418b0):
- solution.py L100 calls ``ifcopenshell.api.unit.assign_unit(m, ...)`` BEFORE
  ``root.create_entity(..., ifc_class='IfcProject')`` at L108.
  ifcopenshell 0.8.5 ``util/unit.py`` does
  ``ifc_file.by_type("IfcProject")[0].UnitsInContext`` -> IndexError:
  list index out of range -> ERR_EXEC 0.000.
- L125 builds ``storey_lp`` with ``PlacementRelTo=building.ObjectPlacement``
  and L126 reassigns ``storey_lp.PlacementRelTo = building.ObjectPlacement``
  while ``building.ObjectPlacement`` is never assigned (dangling parent).
The real 39,312-byte / 907-line solution.py is kept byte-exact in
``tests/fixtures/p1_44_ai_kit0_solution.py``.
"""
import hashlib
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

_RUN_NS = {"__name__": "ifc_run_test"}
exec(compile(serve.HC_IFC_RUN_PY, "ifc_run.py", "exec"), _RUN_NS)  # noqa: S102
scan_schema = _RUN_NS["_scan_bad_ifc_schema_patterns"]

AI_FIXTURE = os.path.join(FIX, "p1_44_ai_kit0_solution.py")
K_API = "ifc_api_before_project"
K_PLACE = "ifc_placement_parent_unset"


def _scan_code(src: str):
    with tempfile.TemporaryDirectory() as td:
        p = os.path.join(td, "solution.py")
        with open(p, "w", encoding="utf-8") as f:
            f.write(src)
        return scan_schema(p)


def _kinds(rows):
    return [r[1] for r in rows]


def test_ai_kit0_real_fixture_localizes_l100_l125_l126():
    raw = open(AI_FIXTURE, "rb").read()
    assert len(raw) == 39312
    assert hashlib.sha256(raw).hexdigest() == (
        "cc6c68bb368065f74c9427f8634e8e472e88e36c6f5748a11455d18a9ffb53af")
    lines = raw.decode("utf-8").splitlines()
    assert len(lines) == 907
    assert "ifcopenshell.api.unit.assign_unit(" in lines[99]      # L100
    assert "ifc_class='IfcProject'" in lines[107]                # L108
    assert "PlacementRelTo=building.ObjectPlacement" in lines[124]  # L125
    assert "storey_lp.PlacementRelTo = building.ObjectPlacement" in lines[125]

    rows = scan_schema(AI_FIXTURE)
    assert [(r[0], r[1]) for r in rows] == [
        (100, K_API), (125, K_PLACE), (126, K_PLACE)], rows
    api_detail = rows[0][2]
    assert "unit.assign_unit" in api_detail
    assert "IfcProject" in api_detail
    assert "main -> create_spatial_structure" in api_detail
    assert "root.create_entity" in api_detail
    for r in rows[1:]:
        assert "building.ObjectPlacement" in r[2]


def test_direct_order_and_ifcproject_aliases():
    good = (
        "import ifcopenshell, ifcopenshell.api.root, ifcopenshell.api.unit\n"
        "m = ifcopenshell.file(schema='IFC4')\n"
        "p = ifcopenshell.api.root.create_entity(m, ifc_class='IfcProject', name='P')\n"
        "ifcopenshell.api.unit.assign_unit(m)\n"
    )
    assert _scan_code(good) == [], _scan_code(good)

    bad = (
        "import ifcopenshell, ifcopenshell.api.root, ifcopenshell.api.unit\n"
        "m = ifcopenshell.file(schema='IFC4')\n"
        "ifcopenshell.api.unit.assign_unit(m, length={'is_metric': True})\n"
        "ifcopenshell.api.root.create_entity(m, ifc_class='IfcProject')\n"
    )
    rows = _scan_code(bad)
    assert [(r[0], r[1]) for r in rows] == [(3, K_API)], rows
    assert "root.create_entity" in rows[0][2]

    # aliased imports and from-imports
    alias = (
        "import ifcopenshell\n"
        "import ifcopenshell.api.unit as unit\n"
        "import ifcopenshell.api.root as r\n"
        "m = ifcopenshell.file(schema='IFC4')\n"
        "unit.assign_unit(m)\n"
        "r.create_entity(m, ifc_class='IfcProject')\n"
    )
    rows = _scan_code(alias)
    assert [(r[0], r[1]) for r in rows] == [(5, K_API)], rows

    from_imp = (
        "from ifcopenshell.api import unit, root\n"
        "m = ifcopenshell.file(schema='IFC4')\n"
        "unit.assign_unit(m)\n"
        "root.create_entity(m, ifc_class='IfcProject')\n"
    )
    rows = _scan_code(from_imp)
    assert [(r[0], r[1]) for r in rows] == [(3, K_API)], rows

    # ifcopenshell.api.run dispatch and low-level m.create_entity('IfcProject')
    run_dep = (
        "import ifcopenshell, ifcopenshell.api\n"
        "m = ifcopenshell.file(schema='IFC4')\n"
        "ifcopenshell.api.run('unit.assign_unit', m)\n"
        "ifcopenshell.api.run('root.create_entity', m, ifc_class='IfcProject')\n"
    )
    rows = _scan_code(run_dep)
    assert [(r[0], r[1]) for r in rows] == [(3, K_API)], rows

    low_level_ok = (
        "import ifcopenshell, ifcopenshell.api.unit\n"
        "m = ifcopenshell.file(schema='IFC4')\n"
        "p = m.create_entity('IfcProject')\n"
        "ifcopenshell.api.unit.assign_unit(m)\n"
    )
    assert _scan_code(low_level_ok) == [], _scan_code(low_level_ok)

    low_level_bad = (
        "import ifcopenshell, ifcopenshell.api.unit\n"
        "m = ifcopenshell.file(schema='IFC4')\n"
        "ifcopenshell.api.unit.assign_unit(m)\n"
        "p = m.create_entity('IfcProject')\n"
    )
    assert [(r[0], r[1]) for r in _scan_code(low_level_bad)] == [(3, K_API)]

    ctx = (
        "import ifcopenshell, ifcopenshell.api.context, ifcopenshell.api.root\n"
        "m = ifcopenshell.file(schema='IFC4')\n"
        "ifcopenshell.api.context.add_context(m, context_type='Model')\n"
        "ifcopenshell.api.root.create_entity(m, ifc_class='IfcProject')\n"
    )
    rows = _scan_code(ctx)
    assert [(r[0], r[1]) for r in rows] == [(3, K_API)], rows
    assert "context.add_context" in rows[0][2]

    # A call-like string or comment is not a call (AST, not regex).
    string_only = (
        "import ifcopenshell, ifcopenshell.api.root, ifcopenshell.api.unit\n"
        "m = ifcopenshell.file(schema='IFC4')\n"
        "# ifcopenshell.api.unit.assign_unit(m)\n"
        "txt = 'ifcopenshell.api.unit.assign_unit(m)'\n"
        "ifcopenshell.api.root.create_entity(m, ifc_class='IfcProject')\n"
        "ifcopenshell.api.unit.assign_unit(m)\n"
    )
    assert _scan_code(string_only) == [], _scan_code(string_only)


def test_helper_call_order_tracking_and_uncertain_conservatism():
    bad_helper = (
        "import ifcopenshell\n"
        "import ifcopenshell.api.root\n"
        "import ifcopenshell.api.unit\n"
        "def setup(m):\n"
        "    ifcopenshell.api.unit.assign_unit(m)\n"
        "def main(m):\n"
        "    setup(m)\n"
        "main(ifcopenshell.file(schema='IFC4'))\n"
    )
    rows = _scan_code(bad_helper)
    assert [(r[0], r[1]) for r in rows] == [(5, K_API)], rows
    assert "main -> setup" in rows[0][2]

    after_project = (
        "import ifcopenshell\n"
        "import ifcopenshell.api.root\n"
        "import ifcopenshell.api.unit\n"
        "def setup(m):\n"
        "    ifcopenshell.api.unit.assign_unit(m)\n"
        "def main(m):\n"
        "    ifcopenshell.api.root.create_entity(m, ifc_class='IfcProject')\n"
        "    setup(m)\n"
        "main(ifcopenshell.file(schema='IFC4'))\n"
    )
    assert _scan_code(after_project) == [], _scan_code(after_project)

    # helper itself creates IfcProject before assign_unit
    helper_creates = (
        "import ifcopenshell\n"
        "import ifcopenshell.api.root\n"
        "import ifcopenshell.api.unit\n"
        "def make(m):\n"
        "    return ifcopenshell.api.root.create_entity(m, ifc_class='IfcProject')\n"
        "def main(m):\n"
        "    make(m)\n"
        "    ifcopenshell.api.unit.assign_unit(m)\n"
        "main(ifcopenshell.file(schema='IFC4'))\n"
    )
    assert _scan_code(helper_creates) == [], _scan_code(helper_creates)

    # nested helper chain creates project before assign_unit
    nested_creates = (
        "import ifcopenshell\n"
        "import ifcopenshell.api.root\n"
        "import ifcopenshell.api.unit\n"
        "def inner(m):\n"
        "    ifcopenshell.api.root.create_entity(m, ifc_class='IfcProject')\n"
        "def outer(m):\n"
        "    inner(m)\n"
        "def main(m):\n"
        "    outer(m)\n"
        "    ifcopenshell.api.unit.assign_unit(m)\n"
        "main(ifcopenshell.file(schema='IFC4'))\n"
    )
    assert _scan_code(nested_creates) == [], _scan_code(nested_creates)

    # conditional project creation: may or may not exist -> do not false-positive
    cond_ok = (
        "import ifcopenshell\n"
        "import ifcopenshell.api.root\n"
        "import ifcopenshell.api.unit\n"
        "def main(m, flag):\n"
        "    if flag:\n"
        "        ifcopenshell.api.root.create_entity(m, ifc_class='IfcProject')\n"
        "    ifcopenshell.api.unit.assign_unit(m)\n"
        "main(ifcopenshell.file(schema='IFC4'), True)\n"
    )
    assert _scan_code(cond_ok) == [], _scan_code(cond_ok)


def test_placement_parent_unset_cases():
    good = (
        "import ifcopenshell, ifcopenshell.api.root\n"
        "m = ifcopenshell.file(schema='IFC4')\n"
        "site = ifcopenshell.api.root.create_entity(m, ifc_class='IfcSite')\n"
        "building = ifcopenshell.api.root.create_entity(m, ifc_class='IfcBuilding')\n"
        "storey = ifcopenshell.api.root.create_entity(m, ifc_class='IfcBuildingStorey')\n"
        "site_lp = m.create_entity('IfcLocalPlacement', PlacementRelTo=None, RelativePlacement=ax0)\n"
        "site.ObjectPlacement = site_lp\n"
        "building_lp = m.create_entity('IfcLocalPlacement', PlacementRelTo=site.ObjectPlacement, RelativePlacement=ax1)\n"
        "building.ObjectPlacement = building_lp\n"
        "storey_lp = m.create_entity('IfcLocalPlacement', PlacementRelTo=building.ObjectPlacement, RelativePlacement=ax2)\n"
        "storey.ObjectPlacement = storey_lp\n"
    )
    assert _scan_code(good) == [], _scan_code(good)

    kw_bad = (
        "import ifcopenshell, ifcopenshell.api.root\n"
        "m = ifcopenshell.file(schema='IFC4')\n"
        "building = ifcopenshell.api.root.create_entity(m, ifc_class='IfcBuilding')\n"
        "storey = ifcopenshell.api.root.create_entity(m, ifc_class='IfcBuildingStorey')\n"
        "storey_lp = m.create_entity('IfcLocalPlacement', PlacementRelTo=building.ObjectPlacement, RelativePlacement=ax2)\n"
    )
    rows = _scan_code(kw_bad)
    assert [(r[0], r[1]) for r in rows] == [(5, K_PLACE)], rows
    assert "building.ObjectPlacement" in rows[0][2]

    assign_bad = (
        "import ifcopenshell, ifcopenshell.api.root\n"
        "m = ifcopenshell.file(schema='IFC4')\n"
        "building = ifcopenshell.api.root.create_entity(m, ifc_class='IfcBuilding')\n"
        "lp = m.create_entity('IfcLocalPlacement', PlacementRelTo=None, RelativePlacement=ax0)\n"
        "lp.PlacementRelTo = building.ObjectPlacement\n"
    )
    rows = _scan_code(assign_bad)
    assert [(r[0], r[1]) for r in rows] == [(5, K_PLACE)], rows

    positional_bad = (
        "import ifcopenshell, ifcopenshell.api.root\n"
        "m = ifcopenshell.file(schema='IFC4')\n"
        "building = ifcopenshell.api.root.create_entity(m, ifc_class='IfcBuilding')\n"
        "lp = m.create_entity('IfcLocalPlacement', building.ObjectPlacement, ax0)\n"
    )
    rows = _scan_code(positional_bad)
    assert [(r[0], r[1]) for r in rows] == [(4, K_PLACE)], rows

    parent_later = (
        "import ifcopenshell, ifcopenshell.api.root\n"
        "m = ifcopenshell.file(schema='IFC4')\n"
        "building = ifcopenshell.api.root.create_entity(m, ifc_class='IfcBuilding')\n"
        "lp = m.create_entity('IfcLocalPlacement', PlacementRelTo=building.ObjectPlacement, RelativePlacement=ax0)\n"
        "building.ObjectPlacement = m.create_entity('IfcLocalPlacement', PlacementRelTo=None, RelativePlacement=ax1)\n"
    )
    assert [(r[0], r[1]) for r in _scan_code(parent_later)] == [(4, K_PLACE)]

    none_parent = (
        "import ifcopenshell, ifcopenshell.api.root\n"
        "m = ifcopenshell.file(schema='IFC4')\n"
        "building = ifcopenshell.api.root.create_entity(m, ifc_class='IfcBuilding')\n"
        "building.ObjectPlacement = None\n"
        "lp = m.create_entity('IfcLocalPlacement', PlacementRelTo=building.ObjectPlacement, RelativePlacement=ax0)\n"
    )
    assert [(r[0], r[1]) for r in _scan_code(none_parent)] == [(5, K_PLACE)]

    # Unknown parameter / helper return is not provably a locally-unset parent.
    unknown_param = (
        "import ifcopenshell\n"
        "def child(m, parent, ax):\n"
        "    return m.create_entity('IfcLocalPlacement', PlacementRelTo=parent.ObjectPlacement, RelativePlacement=ax)\n"
    )
    assert _scan_code(unknown_param) == [], _scan_code(unknown_param)

    unknown_return = (
        "import ifcopenshell, ifcopenshell.api.root\n"
        "def get_b(m):\n"
        "    return ifcopenshell.api.root.create_entity(m, ifc_class='IfcBuilding')\n"
        "def main(m):\n"
        "    b = get_b(m)\n"
        "    return m.create_entity('IfcLocalPlacement', PlacementRelTo=b.ObjectPlacement, RelativePlacement=ax0)\n"
    )
    assert _scan_code(unknown_return) == [], _scan_code(unknown_return)

    # Helper that assigns the parent ObjectPlacement clears the unset state...
    helper_set = (
        "import ifcopenshell, ifcopenshell.api.root\n"
        "m = ifcopenshell.file(schema='IFC4')\n"
        "def set_lp(parent, lp):\n"
        "    parent.ObjectPlacement = lp\n"
        "def main(m):\n"
        "    b = ifcopenshell.api.root.create_entity(m, ifc_class='IfcBuilding')\n"
        "    lp = m.create_entity('IfcLocalPlacement', PlacementRelTo=None, RelativePlacement=ax0)\n"
        "    set_lp(b, lp)\n"
        "    return m.create_entity('IfcLocalPlacement', PlacementRelTo=b.ObjectPlacement, RelativePlacement=ax1)\n"
    )
    assert _scan_code(helper_set) == [], _scan_code(helper_set)

    # ...but reading it inside a helper before assignment is still reported.
    helper_read = (
        "import ifcopenshell, ifcopenshell.api.root\n"
        "m = ifcopenshell.file(schema='IFC4')\n"
        "def child(m, b, ax):\n"
        "    return m.create_entity('IfcLocalPlacement', PlacementRelTo=b.ObjectPlacement, RelativePlacement=ax)\n"
        "def main(m):\n"
        "    b = ifcopenshell.api.root.create_entity(m, ifc_class='IfcBuilding')\n"
        "    return child(m, b, ax0)\n"
    )
    rows = _scan_code(helper_read)
    assert [(r[0], r[1]) for r in rows] == [(4, K_PLACE)], rows
    assert "b.ObjectPlacement" in rows[0][2]

    # Root placement with PlacementRelTo=None never reads a parent.
    root_only = (
        "import ifcopenshell, ifcopenshell.api.root\n"
        "m = ifcopenshell.file(schema='IFC4')\n"
        "b = ifcopenshell.api.root.create_entity(m, ifc_class='IfcBuilding')\n"
        "lp = m.create_entity('IfcLocalPlacement', PlacementRelTo=None, RelativePlacement=ax0)\n"
    )
    assert _scan_code(root_only) == [], _scan_code(root_only)


def test_qa_r202_run_root_create_entity_and_aliases():
    legal_run = (
        "import ifcopenshell, ifcopenshell.api\n"
        "m = ifcopenshell.file(schema='IFC4')\n"
        "ifcopenshell.api.run('root.create_entity', m, ifc_class='IfcProject')\n"
        "ifcopenshell.api.run('unit.assign_unit', m)\n"
    )
    assert _scan_code(legal_run) == [], _scan_code(legal_run)

    legal_run_pos = (
        "import ifcopenshell, ifcopenshell.api, ifcopenshell.api.unit\n"
        "m = ifcopenshell.file(schema='IFC4')\n"
        "ifcopenshell.api.run('root.create_entity', m, 'IfcProject')\n"
        "ifcopenshell.api.unit.assign_unit(m)\n"
    )
    assert _scan_code(legal_run_pos) == [], _scan_code(legal_run_pos)

    bad_run = (
        "import ifcopenshell, ifcopenshell.api\n"
        "m = ifcopenshell.file(schema='IFC4')\n"
        "ifcopenshell.api.run('unit.assign_unit', m)\n"
        "ifcopenshell.api.run('root.create_entity', m, ifc_class='IfcProject')\n"
    )
    rows = _scan_code(bad_run)
    assert [(r[0], r[1]) for r in rows] == [(3, K_API)], rows

    # root.createIfcProject does not exist in ifcopenshell; must not satisfy lint
    legacy = (
        "import ifcopenshell, ifcopenshell.api\n"
        "m = ifcopenshell.file(schema='IFC4')\n"
        "ifcopenshell.api.run('root.createIfcProject', m)\n"
        "ifcopenshell.api.run('unit.assign_unit', m)\n"
    )
    rows = _scan_code(legacy)
    assert [(r[0], r[1]) for r in rows] == [(4, K_API)], rows

    run_building = (
        "import ifcopenshell, ifcopenshell.api\n"
        "m = ifcopenshell.file(schema='IFC4')\n"
        "b = ifcopenshell.api.run('root.create_entity', m, ifc_class='IfcBuilding')\n"
        "lp = m.create_entity('IfcLocalPlacement', PlacementRelTo=b.ObjectPlacement, RelativePlacement=ax0)\n"
    )
    rows = _scan_code(run_building)
    assert [(r[0], r[1]) for r in rows] == [(4, K_PLACE)], rows
    assert "b.ObjectPlacement" in rows[0][2]

    alias_from = (
        "import ifcopenshell\n"
        "from ifcopenshell import api as ifcapi\n"
        "m = ifcopenshell.file(schema='IFC4')\n"
        "ifcapi.unit.assign_unit(m)\n"
        "ifcapi.root.create_entity(m, ifc_class='IfcProject')\n"
    )
    rows = _scan_code(alias_from)
    assert [(r[0], r[1]) for r in rows] == [(4, K_API)], rows

    alias_from_ok = (
        "import ifcopenshell\n"
        "from ifcopenshell import api as ifcapi\n"
        "m = ifcopenshell.file(schema='IFC4')\n"
        "ifcapi.root.create_entity(m, ifc_class='IfcProject')\n"
        "ifcapi.unit.assign_unit(m)\n"
    )
    assert _scan_code(alias_from_ok) == [], _scan_code(alias_from_ok)

    alias_ifc = (
        "import ifcopenshell as ifc\n"
        "m = ifc.file(schema='IFC4')\n"
        "ifc.api.unit.assign_unit(m)\n"
        "ifc.api.root.create_entity(m, ifc_class='IfcProject')\n"
    )
    rows = _scan_code(alias_ifc)
    assert [(r[0], r[1]) for r in rows] == [(3, K_API)], rows


def test_qa_r202_edit_object_placement_and_constructor_placement():
    prefix = (
        "import ifcopenshell, ifcopenshell.api.root, ifcopenshell.api.geometry\n"
        "m = ifcopenshell.file(schema='IFC4')\n"
        "site = ifcopenshell.api.root.create_entity(m, ifc_class='IfcSite')\n"
    )
    tail = (
        "lp = m.create_entity('IfcLocalPlacement', "
        "PlacementRelTo=site.ObjectPlacement, RelativePlacement=ax0)\n"
    )
    for call in (
        "ifcopenshell.api.geometry.edit_object_placement("
        "m, product=site, matrix=M, is_si=False)\n",
        "ifcopenshell.api.geometry.edit_object_placement(m, site, matrix=M)\n",
        "ifcopenshell.api.run('geometry.edit_object_placement', "
        "m, product=site, matrix=M)\n",
        "ifcopenshell.api.run('geometry.edit_object_placement', m, site, matrix=M)\n",
    ):
        src = prefix + call + tail
        assert _scan_code(src) == [], (call, _scan_code(src))

    alias = (
        "import ifcopenshell, ifcopenshell.api.root\n"
        "import ifcopenshell.api.geometry as g\n"
        "m = ifcopenshell.file(schema='IFC4')\n"
        "site = ifcopenshell.api.root.create_entity(m, ifc_class='IfcSite')\n"
        "g.edit_object_placement(m, product=site, matrix=M)\n"
        + tail
    )
    assert _scan_code(alias) == [], _scan_code(alias)

    rows = _scan_code(prefix + tail)
    assert [(r[0], r[1]) for r in rows] == [(4, K_PLACE)], rows

    ctor_ok = (
        "import ifcopenshell\n"
        "m = ifcopenshell.file(schema='IFC4')\n"
        "site_lp = m.create_entity('IfcLocalPlacement', "
        "PlacementRelTo=None, RelativePlacement=ax0)\n"
        "site = m.create_entity('IfcSite', ObjectPlacement=site_lp)\n"
        "lp = m.create_entity('IfcLocalPlacement', "
        "PlacementRelTo=site.ObjectPlacement, RelativePlacement=ax1)\n"
    )
    assert _scan_code(ctor_ok) == [], _scan_code(ctor_ok)

    ctor_none = (
        "import ifcopenshell\n"
        "m = ifcopenshell.file(schema='IFC4')\n"
        "site = m.create_entity('IfcSite', ObjectPlacement=None)\n"
        "lp = m.create_entity('IfcLocalPlacement', "
        "PlacementRelTo=site.ObjectPlacement, RelativePlacement=ax0)\n"
    )
    rows = _scan_code(ctor_none)
    assert [(r[0], r[1]) for r in rows] == [(4, K_PLACE)], rows


def test_qa_r202_nonblocking_helper_attr_and_case_normalization():
    helper_bad = (
        "import ifcopenshell, ifcopenshell.api.root\n"
        "m = ifcopenshell.file(schema='IFC4')\n"
        "def make_local_placement(m, placement_rel_to, axis):\n"
        "    return m.create_entity('IfcLocalPlacement', "
        "PlacementRelTo=placement_rel_to, RelativePlacement=axis)\n"
        "def main(m):\n"
        "    building = ifcopenshell.api.root.create_entity("
        "m, ifc_class='IfcBuilding')\n"
        "    return make_local_placement(m, building.ObjectPlacement, ax)\n"
    )
    rows = _scan_code(helper_bad)
    assert [(r[0], r[1]) for r in rows] == [(7, K_PLACE)], rows
    assert "building.ObjectPlacement" in rows[0][2]

    helper_ok = (
        "import ifcopenshell, ifcopenshell.api.root\n"
        "m = ifcopenshell.file(schema='IFC4')\n"
        "def make_local_placement(m, placement_rel_to, axis):\n"
        "    return m.create_entity('IfcLocalPlacement', "
        "PlacementRelTo=placement_rel_to, RelativePlacement=axis)\n"
        "def main(m):\n"
        "    building = ifcopenshell.api.root.create_entity("
        "m, ifc_class='IfcBuilding')\n"
        "    building.ObjectPlacement = m.create_entity('IfcLocalPlacement', "
        "PlacementRelTo=None, RelativePlacement=ax0)\n"
        "    return make_local_placement(m, building.ObjectPlacement, ax1)\n"
    )
    assert _scan_code(helper_ok) == [], _scan_code(helper_ok)

    upper_project_ok = (
        "import ifcopenshell, ifcopenshell.api.unit\n"
        "m = ifcopenshell.file(schema='IFC4')\n"
        "p = m.create_entity('IFCPROJECT')\n"
        "ifcopenshell.api.unit.assign_unit(m)\n"
    )
    assert _scan_code(upper_project_ok) == [], _scan_code(upper_project_ok)

    upper_building_bad = (
        "import ifcopenshell, ifcopenshell.api.root\n"
        "m = ifcopenshell.file(schema='IFC4')\n"
        "b = ifcopenshell.api.root.create_entity(m, ifc_class='IFCBUILDING')\n"
        "lp = m.create_entity('IFCLOCALPLACEMENT', "
        "PlacementRelTo=b.ObjectPlacement, RelativePlacement=ax0)\n"
    )
    rows = _scan_code(upper_building_bad)
    assert [(r[0], r[1]) for r in rows] == [(4, K_PLACE)], rows


def test_scanner_runs_without_ifcopenshell_and_wiring_to_hard_defects():
    """CI has no ifcopenshell: prove the pure-AST scanner imports nothing."""
    code = (
        "import os, sys\n"
        "sys.path.insert(0, %r)\n"
        "import serve\n"
        "ns = {'__name__': 'probe'}\n"
        "exec(compile(serve.HC_IFC_RUN_PY, 'ifc_run.py', 'exec'), ns)\n"
        "rows = ns['_scan_bad_ifc_schema_patterns'](%r)\n"
        "print(','.join('%%s@%%s' %% (r[1], r[0]) for r in rows))\n"
    ) % (ROOT, AI_FIXTURE)
    with tempfile.TemporaryDirectory() as td:
        with open(os.path.join(td, "ifcopenshell.py"), "w") as f:
            f.write("raise ImportError('simulated missing ifcopenshell')\n")
        env = dict(os.environ, PYTHONPATH=td)
        r = subprocess.run([sys.executable, "-c", code], env=env,
                           capture_output=True, text=True, timeout=60)
        assert r.returncode == 0, r.stderr[-500:]
        assert r.stdout.strip().split(",") == [
            "%s@100" % K_API, "%s@125" % K_PLACE, "%s@126" % K_PLACE
        ], r.stdout

    rows = scan_schema(AI_FIXTURE)
    ir = {
        "script": "output/solution.py", "ok": False, "rc": 1, "sec": 0.2,
        "stderr_tail": "IndexError: list index out of range",
        "bad_ifc_schema_patterns": rows,
    }
    ds = serve._hc_ifc_run_defects(ir)
    assert len(ds) == 1 and ds[0].startswith("C_SOLUTION_CRASH:"), ds
    msg = ds[0]
    for s in (
        "第 100 行 [ifc_api_before_project]",
        "第 125 行 [ifc_placement_parent_unset]",
        "第 126 行 [ifc_placement_parent_unset]",
        "先 root.create_entity",
        "IndexError",
        "先为父对象赋值",
        "building.ObjectPlacement",
    ):
        assert s in msg, (s, msg[:2000])
    assert msg.find("静态反模式") < msg.find("stderr 末尾")

    ir2 = dict(ir, rc=0, ifc_header_ok=True, ifc_step_body=True,
               ifc_buildings=1, ifc_building_bodies=1, ifc_projects=1,
               ifc_project_units_ok=True, ifc_length_unit_ok=True,
               ifc_sites=0, expect_ifc=True)
    ds2 = serve._hc_ifc_run_defects(ir2)
    assert any(
        "静态反模式" in d and K_API in d and K_PLACE in d for d in ds2), ds2


def test_hints_add_api_order_and_parent_placement_rules():
    api = serve.HC_IFC_API_HINT
    step = serve.HC_IFC_STEP_STANDALONE_HINT
    for h, label in ((api, "API"), (step, "STEP")):
        assert h.startswith("IFC4 SCHEMA HARD RULES — 4 rules"), (label, h[:80])
        assert "IFC API ORDER / PLACEMENT HARD RULES — 2 rules" in h, label
        assert K_API in h and K_PLACE in h, label
        assert "unit.assign_unit" in h and "IfcProject" in h, label
        assert "L100" in h and "L125-126" in h, label
        assert "parent.ObjectPlacement" in h, label
    assert "create_entity" not in step
    p_order = api.find("IFC API ORDER / PLACEMENT HARD RULES")
    ord_sec = api[p_order:]
    for s in (
        "proj = ifcopenshell.api.root.create_entity(m, ifc_class='IfcProject', name='P')",
        "ifcopenshell.api.unit.assign_unit(m",
        "site_lp = m.create_entity('IfcLocalPlacement', PlacementRelTo=None",
        "site.ObjectPlacement = site_lp",
        "building_lp = m.create_entity('IfcLocalPlacement', PlacementRelTo=site.ObjectPlacement",
        "building.ObjectPlacement = building_lp",
        "storey_lp = m.create_entity('IfcLocalPlacement', PlacementRelTo=building.ObjectPlacement",
        "building.ObjectPlacement was never assigned",
    ):
        assert s in ord_sec, s
    assert ord_sec.find("proj = ") < ord_sec.find("unit.assign_unit(m")
    assert (ord_sec.find("site_lp =") < ord_sec.find("site.ObjectPlacement = site_lp")
            < ord_sec.find("building_lp =")
            < ord_sec.find("building.ObjectPlacement = building_lp")
            < ord_sec.find("storey_lp ="))

    assert "PlacementRelTo=parent.ObjectPlacement" in step
    assert "parent.ObjectPlacement = parent_lp" in step
    assert (
        "#10=IFCLOCALPLACEMENT($,#axis_site); "
        "#11=IFCLOCALPLACEMENT(#10,#axis_bldg); "
        "#12=IFCLOCALPLACEMENT(#11,#axis_storey);"
    ) in step
    assert "parent product whose ObjectPlacement slot is `$`" in step

    p_api = serve.hc_fix_prompt(["C_IFC_SCHEMA: x"], 1, 3, standalone_ifc=False)
    p_step = serve.hc_fix_prompt(["C_IFC_SCHEMA: x"], 1, 3, standalone_ifc=True)
    for p, label in ((p_api, "API"), (p_step, "STEP")):
        assert K_API in p and K_PLACE in p, label
        assert "IFC API ORDER / PLACEMENT HARD RULES — 2 rules" in p, label
        assert p.find("IFC4 SCHEMA HARD RULES") < p.find(
            "IFC API ORDER / PLACEMENT HARD RULES"), label
    assert p_api.find("IFC API ORDER / PLACEMENT HARD RULES") < p_api.find(
        "IFC 0.8.5 API pitfalls")
    assert p_step.find("IFC API ORDER / PLACEMENT HARD RULES") < p_step.find(
        "STANDALONE IFC (STEP)")


def test_ifc_run_probe_script_fits_linux_single_arg_limit():
    """Regression: many tests pass HC_IFC_RUN_PY via python -c (argv arg)."""
    n = len(serve.HC_IFC_RUN_PY.encode("utf-8"))
    # Linux MAX_ARG_STRLEN = 32 pages = 131072 bytes (including NUL).
    assert n < 131072 - 256, (
        "HC_IFC_RUN_PY is %d bytes; `python -c serve.HC_IFC_RUN_PY` in tests "
        "and any argv-based probe would raise E2BIG (Argument list too long); "
        "trim HC_IFC_RUN_PY back under ~130.8KB" % n)


def main():
    test_ai_kit0_real_fixture_localizes_l100_l125_l126()
    test_direct_order_and_ifcproject_aliases()
    test_helper_call_order_tracking_and_uncertain_conservatism()
    test_placement_parent_unset_cases()
    test_qa_r202_run_root_create_entity_and_aliases()
    test_qa_r202_edit_object_placement_and_constructor_placement()
    test_qa_r202_nonblocking_helper_attr_and_case_normalization()
    test_scanner_runs_without_ifcopenshell_and_wiring_to_hard_defects()
    test_hints_add_api_order_and_parent_placement_rules()
    test_ifc_run_probe_script_fits_linux_single_arg_limit()
    print("ok")


if __name__ == "__main__":
    main()