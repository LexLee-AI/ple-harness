"""P0-3 regression tests: foundation-strategy JSON schema pre-checks (fixes).

Covers:
  A. _hc_role: .json -> "json"; HC_PROBE_PY analyze_file exposes json_ok / json_doc
     and a 20000-char `head` for .md memos.
  B. validate_contract role=json: foundation_geometry.json pads[*].foundations[*]
     must carry numeric B_in/L_in/thickness_in; alias keys (B/L/th) are named.
  C. design_basis.md must open with a parseable fenced ```json block holding
     frost/pads/campus/rejected_criteria.
  D. ground_improvement_plan.json must not be empty.
  E. Fixture replay (skipped when the v3.8 sweep fixture is absent): the
     foundation-strategy__wotaALH submission.zip must now raise C_MISSING_JSON_KEY.

Run:  ../.venv/bin/python tests/test_fixes_p0_3_json_schema.py  (repo root)
"""

import json
import math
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

FIXTURE_JOB = (
    "/home/user/Doubao/chats/38461066147510018/runs/sweep_logs/x/17254188420/"
    "ple/runs/lex-ple-harness-20261218-151450/attempt1/jobs/dev/"
    "foundation-strategy__wotaALH"
)


def _spec(extra_files=()):
  files = [
      {"name": "foundation_geometry.json", "ext": ".json", "role": "json"},
      {"name": "ground_improvement_plan.json", "ext": ".json", "role": "json"},
      {"name": "design_basis.md", "ext": ".md", "role": "memo"},
  ]
  files.extend(extra_files)
  return {"archive": "submission.zip", "files": files}


def _snap(geo=None, plan=None, basis=None):
  files = {
      "submission.zip": {"size": 1000, "ext": ".zip", "zip_ok": True},
      "foundation_geometry.json": {
          "size": 500, "ext": ".json", "chars": 500, "json_ok": True,
          "json_doc": geo if geo is not None else {"pads": {}},
      },
      "ground_improvement_plan.json": {
          "size": 200, "ext": ".json", "chars": 200, "json_ok": True,
          "json_doc": plan if plan is not None else {"pads_improved": [1, 2]},
      },
      "design_basis.md": {
          "size": 400, "ext": ".md", "chars": 400, "lines": 20,
          "head": basis if basis is not None else _good_basis(),
      },
  }
  return {"files": files}


def _good_basis():
  block = {"frost": {"frost_depth_in": 30}, "pads": {"CR-P1": {}},
           "campus": {}, "rejected_criteria": []}
  return "```json\n" + json.dumps(block) + "\n```\n\nNarrative follows.\n"


def _geo_good():
  return {"project": "x", "pads": {
      "CR-P1": {"foundations": {"F1": {
          "B_in": 105, "L_in": 105, "thickness_in": 48, "ft": "SPREAD"}}},
      "CR-P2": {"foundations": [
          {"B_in": 96.0, "L_in": 96.0, "thickness_in": 36.0, "ft": "SPREAD"}]},
  }}


# ---------------------------------------------------------------- A: role/probe
def test_role_json():
  assert serve._hc_role("foundation_geometry.json", ".json", "") == "json"
  assert serve._hc_role("notes.txt", ".txt", "") == "memo"


def test_probe_json_and_md_head():
  with tempfile.TemporaryDirectory() as td:
    outp = os.path.join(td, "output")
    os.makedirs(outp)
    with open(os.path.join(outp, "a.json"), "w") as f:
      json.dump({"pads": {"P": {"foundations": [{"B_in": 1}]}}}, f)
    with open(os.path.join(outp, "design_basis.md"), "w") as f:
      f.write(_good_basis())
    with open(os.path.join(outp, "bad.json"), "w") as f:
      f.write("{not json")
    snap_path = os.path.join(td, "snap.json")
    env = dict(os.environ, PLE_HC_IN=json.dumps({
        "out": snap_path,
        "deliverables": ["output/a.json", "output/design_basis.md", "output/bad.json"],
    }))
    r = subprocess.run([sys.executable, "-c", serve.HC_PROBE_PY], cwd=td, env=env,
                       capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr[-400:]
    snap = json.load(open(snap_path))
    a = snap["files"]["a.json"]
    assert a["json_ok"] is True and a["json_doc"]["pads"]["P"]["foundations"][0]["B_in"] == 1
    assert snap["files"]["bad.json"]["json_ok"] is False
    assert snap["files"]["design_basis.md"]["head"].startswith("```json")


# ------------------------------------------------- B: foundation schema check
def test_foundation_schema_good_passes():
  d = serve.validate_contract(_spec(), _snap(geo=_geo_good()))
  assert d == [], d


def test_foundation_schema_alias_keys_flagged():
  geo = _geo_good()
  f1 = geo["pads"]["CR-P1"]["foundations"]["F1"]
  f1.pop("B_in"); f1["B"] = 105
  f1.pop("L_in"); f1["L"] = 105
  f1.pop("thickness_in"); f1["th"] = 48
  d = serve.validate_contract(_spec(), _snap(geo=geo))
  assert len(d) == 1 and d[0].startswith("C_MISSING_JSON_KEY:"), d
  msg = d[0]
  for field, alias in (("B_in", "`B`"), ("L_in", "`L`"), ("thickness_in", "`th`")):
    assert f"缺 `{field}`" in msg and f"别名 {alias}" in msg, msg
  assert "CR-P1/F1" in msg
  # the untouched CR-P2 entry must not be reported
  assert "CR-P2" not in msg


def test_foundation_schema_non_numeric_and_missing():
  geo = {"pads": {"CR-P1": {"foundations": {
      "F1": {"B_in": "105", "L_in": 105, "thickness_in": float("nan")},
      "F2": {"ft": "SPREAD"},
  }}}}
  d = serve.validate_contract(_spec(), _snap(geo=geo))
  assert len(d) == 1 and d[0].startswith("C_MISSING_JSON_KEY:"), d
  msg = d[0]
  assert "CR-P1/F1.B_in 非数值" in msg
  assert "CR-P1/F1.thickness_in 非数值" in msg
  assert "CR-P1/F2 缺 `B_in`" in msg and "别名" not in msg.split("F2")[1][:40]


def test_foundation_schema_top_level_pads_missing():
  d = serve.validate_contract(_spec(), _snap(geo={"project": "x"}))
  assert len(d) == 1 and "顶层缺 `pads`" in d[0] and "project" in d[0], d


def test_foundation_schema_pad_without_foundations():
  d = serve.validate_contract(_spec(), _snap(geo={"pads": {"CR-P1": {"a": 1}}}))
  assert len(d) == 1 and "pads/CR-P1 缺 `foundations`" in d[0], d


def test_bad_json_reported():
  snap = _snap(geo=_geo_good())
  snap["files"]["foundation_geometry.json"].update(
      {"json_ok": False, "error": "json: Expecting value", "json_doc": None})
  d = serve.validate_contract(_spec(), snap)
  # probe records `error` for a json decode failure -> validate_contract's
  # generic C_BAD_FILE branch fires first; the message must say it is json.
  assert any("foundation_geometry.json" in x and "json" in x.lower() for x in d), d


# ------------------------------------------------- C: design_basis.md head block
def test_design_basis_good_passes():
  assert serve.validate_contract(_spec(), _snap(geo=_geo_good())) == []


def test_design_basis_missing_key():
  block = {"frost": {}, "pads": {}, "campus": {}}
  basis = "```json\n" + json.dumps(block) + "\n```\n\nNarrative.\n"
  d = serve.validate_contract(_spec(), _snap(geo=_geo_good(), basis=basis))
  assert len(d) == 1 and d[0].startswith("C_MISSING_JSON_KEY:") and "rejected_criteria" in d[0], d


def test_design_basis_not_opening_with_json_block():
  basis = "# Design basis\n\n```json\n" + json.dumps({"frost": 1}) + "\n```\n"
  d = serve.validate_contract(_spec(), _snap(geo=_geo_good(), basis=basis))
  assert len(d) == 1 and d[0].startswith("C_BAD_DESIGN_BASIS:"), d


def test_design_basis_unparseable_block():
  basis = "```json\n{broken,}\n```\n\nNarrative.\n"
  d = serve.validate_contract(_spec(), _snap(geo=_geo_good(), basis=basis))
  assert len(d) == 1 and d[0].startswith("C_BAD_DESIGN_BASIS:") and "无法解析" in d[0], d


# ------------------------------------------------- D: ground_improvement_plan.json
def test_ground_improvement_plan_empty():
  snap = _snap(geo=_geo_good(), plan={})
  snap["files"]["ground_improvement_plan.json"]["chars"] = 2
  d = serve.validate_contract(_spec(), snap)
  assert len(d) == 1 and d[0].startswith("C_EMPTY_JSON:"), d


# ------------------------------------------------- E: v3.8 fixture replay
def test_fixture_foundation_strategy_replay():
  traj = os.path.join(FIXTURE_JOB, "agent", "trajectory.json")
  zpath = os.path.join(
      FIXTURE_JOB, "deliverables", "files", "filesystem",
      "dc_structural__foundation_strategy__blind", "output", "submission.zip")
  if not (os.path.exists(traj) and os.path.exists(zpath)):
    print("  (fixture absent, skipped)")
    return
  msg = json.load(open(traj))["steps"][0]["message"]
  spec = serve.parse_contract_spec(msg)
  roles = {f["name"]: f["role"] for f in spec["files"]}
  assert roles.get("foundation_geometry.json") == "json", roles
  assert roles.get("ground_improvement_plan.json") == "json", roles
  with tempfile.TemporaryDirectory() as td:
    os.makedirs(os.path.join(td, "output"))
    import shutil
    shutil.copy(zpath, os.path.join(td, "output", "submission.zip"))
    snap_path = os.path.join(td, "snap.json")
    env = dict(os.environ, PLE_HC_IN=json.dumps({
        "out": snap_path, "deliverables": ["submission.zip"]}))
    r = subprocess.run([sys.executable, "-c", serve.HC_PROBE_PY], cwd=td, env=env,
                       capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr[-400:]
    snap = json.load(open(snap_path))
  defects = serve.validate_contract(spec, snap)
  hits = [d for d in defects if d.startswith("C_MISSING_JSON_KEY:")
          and "foundation_geometry.json" in d]
  assert hits, defects
  assert "缺 `B_in`" in hits[0] and "别名 `B`" in hits[0], hits[0]
  assert "缺 `thickness_in`" in hits[0] and "别名 `th`" in hits[0], hits[0]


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