"""P0-2 regression tests: static IFC pre-checks (fixes).

Covers:
  A. _hc_role: .ifc -> "ifc"; prose-only "Submit `submission/model.ifc`." is
     parsed as a single-file contract (skipped when solution.py is present).
  B. HC_PROBE_PY analyze_ifc: buildings / IFCPROJECT 9-arg units link /
     IFCSIUNIT length unit / abstract entity counts.
  C. validate_contract role=ifc: C_IFC_NO_BUILDING, C_IFC_UNIT,
     C_IFC_ABSTRACT, clean synthetic model passes.
  D. Fixture replay (skipped if absent): 6bhUDHA model.ifc -> C_IFC_UNIT.

Run:  ../.venv/bin/python tests/test_fixes_p0_2_ifc_precheck.py  (repo root)
"""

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

GOOD_IFC = """ISO-10303-21;
HEADER;
FILE_DESCRIPTION(('ViewDefinition [CoordinationView]'),'2;1');
FILE_NAME('m.ifc','2026-01-01T00:00:00',(''),(''),'','','');
FILE_SCHEMA(('IFC4'));
ENDSEC;
DATA;
#1=IFCPROJECT('0000000000000000000001',$,'proj',$,$,$,$,$,#3);
#2=IFCSIUNIT(*,.LENGTHUNIT.,$,.METRE.);
#3=IFCUNITASSIGNMENT((#2));
#4=IFCSITE('0000000000000000000002',$,'site',$,$,$,$,$,$);
#5=IFCBUILDING('0000000000000000000003',$,'hall1',$,$,#14,#10,$,$);
#6=IFCBUILDING('0000000000000000000004',$,'hall2',$,$,#14,#15,$,$);
#7=IFCGEOMETRICREPRESENTATIONCONTEXT($,'Model',3,1.E-5,#8,$);
#8=IFCAXIS2PLACEMENT3D(#9,$,$);
#9=IFCCARTESIANPOINT((0.,0.,0.));
#10=IFCPRODUCTDEFINITIONSHAPE($,$,(#11));
#11=IFCSHAPEREPRESENTATION(#7,'Body','BoundingBox',(#9));
#12=IFCRELAGGREGATES('0000000000000000000005',$,$,$,#1,(#4));
#13=IFCRELAGGREGATES('0000000000000000000006',$,$,$,#4,(#5,#6));
#14=IFCLOCALPLACEMENT($,#8);
#15=IFCPRODUCTDEFINITIONSHAPE($,$,(#16));
#16=IFCSHAPEREPRESENTATION(#7,'Body','BoundingBox',(#9));
ENDSEC;
END-ISO-10303-21;
"""


def _snap_with(ifc_text):
  rec = {"size": len(ifc_text), "ext": ".ifc"}
  rec.update(serve_analyze(ifc_text))
  return {"files": {"model.ifc": rec}}


def serve_analyze(text):
  # run the real HC_PROBE_PY analyze_file through a tiny subprocess
  with tempfile.TemporaryDirectory() as td:
    os.makedirs(os.path.join(td, "submission"))
    with open(os.path.join(td, "submission", "model.ifc"), "w") as f:
      f.write(text)
    out = os.path.join(td, "snap.json")
    env = dict(os.environ, PLE_HC_IN=json.dumps(
        {"out": out, "deliverables": ["submission/model.ifc"]}))
    r = subprocess.run([sys.executable, "-c", serve.HC_PROBE_PY], cwd=td,
                       env=env, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr[-300:]
    return json.load(open(out))["files"]["model.ifc"]


SPEC = {"archive": None, "files": [{"name": "model.ifc", "ext": ".ifc", "role": "ifc"}]}


def test_role_and_prose_contract():
  assert serve._hc_role("model.ifc", ".ifc", "") == "ifc"
  sp = serve.parse_contract_spec("Submit `submission/model.ifc`.")
  assert [(f["name"], f["role"]) for f in sp["files"]] == [("model.ifc", "ifc")]
  # script tasks keep their script contract; the prose .ifc fallback is off
  sp2 = serve.parse_contract_spec(
      "One self-contained Python script at `output/solution.py` that builds the"
      " model and writes one IFC4 file to `sys.argv[1]` (default `output/model.ifc`).")
  # script tasks (solution.py present) must not get the prose .ifc fallback
  assert all(f["name"] != "model.ifc" for f in sp2["files"]), sp2["files"]


def test_good_ifc_passes():
  snap = _snap_with(GOOD_IFC)
  assert snap["files"]["model.ifc"]["ifc_buildings"] == 2
  assert snap["files"]["model.ifc"]["ifc_project_units_ok"] is True
  assert snap["files"]["model.ifc"]["ifc_length_unit_ok"] is True
  assert serve.validate_contract(SPEC, snap) == []


def test_no_building():
  bad = GOOD_IFC.replace("#5=IFCBUILDING('0000000000000000000003',$,'hall1',$,$,#14,#10,$,$);\n", "") \
                 .replace("#6=IFCBUILDING('0000000000000000000004',$,'hall2',$,$,#14,#15,$,$);\n", "") \
                 .replace("#13=IFCRELAGGREGATES('0000000000000000000006',$,$,$,#4,(#5,#6));\n", "") \
                 .replace("#10=IFCPRODUCTDEFINITIONSHAPE($,$,(#11));\n", "") \
                 .replace("#11=IFCSHAPEREPRESENTATION(#7,'Body','BoundingBox',(#9));\n", "") \
                 .replace("#15=IFCPRODUCTDEFINITIONSHAPE($,$,(#16));\n", "") \
                 .replace("#16=IFCSHAPEREPRESENTATION(#7,'Body','BoundingBox',(#9));\n", "")
  d = serve.validate_contract(SPEC, _snap_with(bad))
  assert len(d) == 1 and d[0].startswith("C_IFC_NO_BUILDING:"), d


def test_unit_project_8_args_like_6bhUDHA():
  bad = GOOD_IFC.replace("#1=IFCPROJECT('0000000000000000000001',$,'proj',$,$,$,$,$,#3);",
                         "#1=IFCPROJECT('p',$,'proj',$,$,$,$,$);")
  d = serve.validate_contract(SPEC, _snap_with(bad))
  assert any(x.startswith("C_IFC_UNIT:") and "参数个数不对" in x for x in d), d


def test_unit_missing_length_unit():
  bad = GOOD_IFC.replace("#2=IFCSIUNIT(*,.LENGTHUNIT.,$,.METRE.);",
                         "#2=IFCSIUNIT(*,.AREAUNIT.,$.SQUARE_METRE.);")
  d = serve.validate_contract(SPEC, _snap_with(bad))
  assert any(x.startswith("C_IFC_UNIT:") and "缺合法长度单位" in x for x in d), d


def test_abstract_entity():
  bad = GOOD_IFC.replace("ENDSEC;\nEND-ISO", "#9=IFCELEMENT('0000000000000000000005',$,'x',$,$,$,$,$,$);\nENDSEC;\nEND-ISO")
  d = serve.validate_contract(SPEC, _snap_with(bad))
  assert any(x.startswith("C_IFC_ABSTRACT:") and "1 个" in x for x in d), d


def test_bad_header():
  d = serve.validate_contract(SPEC, _snap_with("not an ifc file"))
  assert len(d) == 1 and d[0].startswith("C_IFC_BAD:"), d


def test_fixture_6bhUDHA_replay():
  base = ("/home/user/Doubao/chats/38461066147510018/runs/sweep_logs/x/17278981950/"
          "ple/runs/lex-ple-harness-20261218-215811/attempt1/jobs/dev/"
          "data-center-site-model__6bhUDHA/deliverables/files/app/files/"
          "frontier__DCBim__p6_002/submission/model.ifc")
  if not os.path.exists(base):
    print("  (fixture absent, skipped)")
    return
  rec = serve_analyze(open(base, "rb").read().decode("latin1"))
  d = serve.validate_contract(SPEC, {"files": {"model.ifc": rec}})
  assert any(x.startswith("C_IFC_UNIT:") for x in d), d
  assert rec["ifc_buildings"] == 7 and rec["ifc_length_unit_ok"] is True, rec
  assert rec["ifc_project_units_ok"] is False, rec


# ------------------------------------------------- Part B: script-run probe
def _run_ifc_probe(tmpdir, cfg):
  out = os.path.join(tmpdir, "out.json")
  cfg = dict(cfg, out=out)
  env = dict(os.environ, PLE_HC_IN=json.dumps(cfg))
  fake = os.path.join(tmpdir, "fakeifs")
  if os.path.isdir(fake):
    env["PYTHONPATH"] = fake + os.pathsep + os.environ.get("PYTHONPATH", "")
  r = subprocess.run([sys.executable, "-c", serve.HC_IFC_RUN_PY], cwd=tmpdir,
                     env=env, capture_output=True, text=True, timeout=120)
  assert r.returncode == 0, r.stderr[-300:]
  return json.load(open(out))["ifc_run"]


def test_ifc_run_probe_good_script():
  import textwrap
  with tempfile.TemporaryDirectory() as td:
    os.makedirs(os.path.join(td, "output"))
    with open(os.path.join(td, "output", "solution.py"), "w") as f:
      f.write(textwrap.dedent("""
          import sys
          open(sys.argv[1], "w").write(%r)
      """ % GOOD_IFC))
    ir = _run_ifc_probe(td, {"script": "output/solution.py", "timeout": 30})
    assert ir["ok"] is True and ir["rc"] == 0, ir
    assert ir["ifc_buildings"] == 2 and ir.get("error") is None, ir
    assert serve._hc_ifc_run_defects(ir) == [], serve._hc_ifc_run_defects(ir)


def test_ifc_run_probe_no_output():
  with tempfile.TemporaryDirectory() as td:
    os.makedirs(os.path.join(td, "output"))
    with open(os.path.join(td, "output", "solution.py"), "w") as f:
      f.write("print('did nothing')\n")
    ir = _run_ifc_probe(td, {"script": "output/solution.py", "timeout": 30})
    assert ir["ok"] is False and "no output" in ir["error"], ir
    d = serve._hc_ifc_run_defects(ir)
    assert len(d) == 1 and d[0].startswith("C_IFC_NO_OUTPUT:"), d


def test_ifc_run_schema_issue_text():
  ir = {"script": "solution.py", "ok": True, "rc": 0, "ifc_header_ok": True,
        "ifc_schema": "IFC4", "ifc_buildings": 5, "ifc_projects": 1,
        "ifc_sites": 1, "ifc_project_units_ok": True, "ifc_length_unit_ok": True,
        "ifc_abstract": 0, "ifs_available": True, "ifs_issues": 204,
        "ifs_first": ["IfcElement is abstract", "IfcAxis2Placement3D bad"]}
  d = serve._hc_ifc_run_defects(ir)
  assert len(d) == 1 and d[0].startswith("C_IFC_SCHEMA:") and "204" in d[0], d
  assert "IfcElement is abstract" in d[0], d


def test_ifc_run_probe_missing_script():
  with tempfile.TemporaryDirectory() as td:
    ir = _run_ifc_probe(td, {"script": "output/solution.py", "timeout": 30})
    assert ir["error"] == "script missing", ir
    assert serve._hc_ifc_run_defects(ir)[0].startswith("C_IFC_NO_OUTPUT:")


def test_ifc_run_cfg_gate():
  import types
  spec = {"files": [{"name": "solution.py", "role": "script", "runtime_sec": 300}]}
  a = types.SimpleNamespace(hc_contract=spec,
                            session=types.SimpleNamespace(instruction="IFC4 model by script"))
  cfg = serve.Agent._hc_ifc_run_cfg(a)
  assert cfg == {"script": "solution.py", "timeout": 300}, cfg
  b = types.SimpleNamespace(hc_contract=spec,
                            session=types.SimpleNamespace(instruction="just a csv"))
  assert serve.Agent._hc_ifc_run_cfg(b) is None
  c = types.SimpleNamespace(hc_contract={"files": []},
                            session=types.SimpleNamespace(instruction="IFC"))
  assert serve.Agent._hc_ifc_run_cfg(c) is None



def test_ifc_run_filters_non_error_statements():
  """R101: only level=='error' counts toward ifs_issues / C_IFC_SCHEMA."""
  import textwrap
  with tempfile.TemporaryDirectory() as td:
    os.makedirs(os.path.join(td, "output"))
    with open(os.path.join(td, "output", "solution.py"), "w") as f:
      f.write("import sys\nopen(sys.argv[1], 'w').write(%r)\n" % GOOD_IFC)
    fake = os.path.join(td, "fakeifs")
    os.makedirs(os.path.join(fake, "ifcopenshell"))
    with open(os.path.join(fake, "ifcopenshell", "__init__.py"), "w") as f:
      f.write("def open(path):\n    return object()\n")
    with open(os.path.join(fake, "ifcopenshell", "validate.py"), "w") as f:
      f.write(textwrap.dedent("""
          class _L:
              def __init__(self):
                  self.statements = [
                      {"level": "warning", "message": "minor warning"},
                      {"level": "error", "message": "IfcElement is abstract"},
                  ]
          def json_logger():
              return _L()
          def validate(model, logger, express_rules=False):
              return None
      """))
    out = os.path.join(td, "out.json")
    cfg = {"script": "output/solution.py", "timeout": 30, "out": out}
    env = dict(os.environ, PLE_HC_IN=json.dumps(cfg),
               PYTHONPATH=fake + os.pathsep + os.environ.get("PYTHONPATH", ""))
    r = subprocess.run([sys.executable, "-c", serve.HC_IFC_RUN_PY], cwd=td,
                       env=env, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr[-300:]
    ir = json.load(open(out))["ifc_run"]
    assert ir["ifs_available"] is True, ir
    assert ir["ifs_issues"] == 1 and ir["ifs_warnings"] == 1, ir
    assert "IfcElement is abstract" in ir["ifs_first"][0], ir
    d = serve._hc_ifc_run_defects(ir)
    assert any(x.startswith("C_IFC_SCHEMA:") and "1 条" in x for x in d), d
    # warnings-only logger -> no C_IFC_SCHEMA
    with open(os.path.join(fake, "ifcopenshell", "validate.py"), "w") as f:
      f.write("class _L:\n    statements = [{'level': 'warning', 'message': 'w'}]\n"
              "def json_logger():\n    return _L()\n"
              "def validate(model, logger, express_rules=False):\n    return None\n")
    ir2 = _run_ifc_probe(td, {"script": "output/solution.py", "timeout": 30})
    assert ir2["ifs_issues"] == 0 and ir2["ifs_warnings"] == 1, ir2
    assert not serve._hc_ifc_run_defects(ir2), serve._hc_ifc_run_defects(ir2)



def test_ifc_run_cfg_fallback_when_contract_empty():
  """P0-2 gap: offset/mep-routing parse files=[] but still run solution.py."""
  import types
  inst = ("One self-contained Python script at output/solution.py that builds the"
          " model and writes one IFC4 file to sys.argv[1] (default output/model.ifc).")
  spec = {"files": []}
  a = types.SimpleNamespace(hc_contract=spec, hc_snapshot=None,
                            session=types.SimpleNamespace(instruction=inst))
  cfg = serve.Agent._hc_ifc_run_cfg(a)
  assert cfg is not None and cfg["script"] == "output/solution.py", cfg
  assert 60 <= int(cfg["timeout"]) <= 600, cfg
  # data-center-style instruction (no solution.py) -> no fallback
  b = types.SimpleNamespace(hc_contract=spec, hc_snapshot=None,
                            session=types.SimpleNamespace(
                                instruction="Submit `submission/model.ifc`."))
  assert serve.Agent._hc_ifc_run_cfg(b) is None
  # snapshot-only evidence: instruction omits solution.py but probe saw it
  c = types.SimpleNamespace(hc_contract=spec,
                            hc_snapshot={"files": {"solution.py": {"size": 900}}},
                            session=types.SimpleNamespace(instruction="IFC model please"))
  cfg_c = serve.Agent._hc_ifc_run_cfg(c)
  assert cfg_c is not None and cfg_c["script"] == "solution.py", cfg_c
  # non-IFC task -> None
  d = types.SimpleNamespace(hc_contract=spec, hc_snapshot=None,
                            session=types.SimpleNamespace(
                                instruction="Write a memo about output/solution.py."))
  assert serve.Agent._hc_ifc_run_cfg(d) is None


def test_offset_fixture_contract_empty_but_cfg_nonnull():
  import types
  p = ("/home/user/Doubao/chats/38461066147510018/runs/sweep_logs/x/17251745492/"
       "ple/runs/lex-ple-harness-20261218-150502/attempt1/jobs/dev/"
       "data-hall-mep-routing-offset__bA7N5mx/agent/trajectory.json")
  if not os.path.exists(p):
    print("  (offset fixture absent, skipped)")
    return
  inst = json.load(open(p))["steps"][0]["message"]
  spec = serve.parse_contract_spec(inst)
  # P0-1: the prose script is now parsed into the contract (solution.py, script).
  assert [f["name"] for f in spec.get("files") or []] == ["solution.py"], spec
  a = types.SimpleNamespace(hc_contract=spec, hc_snapshot=None,
                            session=types.SimpleNamespace(instruction=inst))
  cfg = serve.Agent._hc_ifc_run_cfg(a)
  assert cfg is not None and cfg["script"] in ("output/solution.py", "solution.py"), cfg
  # P0-2b fallback still holds when the contract has no files at all.
  empty = {"archive": None, "files": []}
  b = types.SimpleNamespace(hc_contract=empty, hc_snapshot=None,
                            session=types.SimpleNamespace(instruction=inst))
  cfg2 = serve.Agent._hc_ifc_run_cfg(b)
  assert cfg2 is not None and cfg2["script"] == "output/solution.py", cfg2


def test_hc_contract_check_does_not_early_return_for_ifc_script():
  """files=[] + solution.py mention must enter the probe/ifc-run branch."""
  import asyncio, types
  from test_v4_rubric import FakeSession
  inst = ("One self-contained Python script at output/solution.py that builds the"
          " model and writes one IFC4 file to sys.argv[1].")
  with tempfile.TemporaryDirectory() as td:
    os.makedirs(os.path.join(td, "output"))
    with open(os.path.join(td, "output", "solution.py"), "w") as f:
      f.write("import sys\nopen(sys.argv[1],'w').write('not an ifc')\n")
    sess = FakeSession(td, inst)
    ag = serve.Agent(sess)
    ag.hc_contract = {"archive": None, "files": []}
    defects, info = asyncio.run(ag.hc_contract_check())
    assert info.get("ifc_run") is not None, info
    assert any(str(d).startswith("C_IFC_") for d in defects), defects



def main():
  tests = [(k, v) for k, v in sorted(globals().items())
           if k.startswith("test_") and callable(v)]
  failed = 0
  for name, fn in tests:
    try:
      fn()
      print("PASS", name)
    except Exception as exc:  # pylint: disable=broad-except
      failed += 1
      import traceback
      traceback.print_exc()
      print("FAIL", name, "->", exc)
  print(f"{len(tests) - failed}/{len(tests)} passed")
  sys.exit(1 if failed else 0)


if __name__ == "__main__":
  main()
