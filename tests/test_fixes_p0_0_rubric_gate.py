"""P0-0 regression tests: rubric layer only for rubric-graded tasks.

checks / checks-judge tasks run M3-M7 only (no ledger, no direct_answers,
no blind auditor); rubric tasks keep the full v4 rubric layer.

Run:  ../.venv/bin/python tests/test_fixes_p0_0_rubric_gate.py  (repo root)
"""

import asyncio
import os
import sys
import types

os.environ.setdefault("MODEL_NAME", "deepseek-ai/DeepSeek-V3.2")
os.environ.setdefault("MODEL_BASE_URL", "https://example.invalid/v1")
os.environ.setdefault("MODEL_API_KEY", "dummy")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import serve  # noqa: E402

RUBRIC = {
    "fire-solve-convergence", "pre-application-capacity-response",
    "footing-settlement-verification", "solar-witness-test-package",
    "les-mesh-resolution", "fire-test-validation-memo",
    "emergency-spillway-check", "shoring-design-verification",
    "fill-compaction-acceptance", "permission-to-operate-memo",
    "engineers-estimate-check", "solar-supplemental-review",
    "backfeed-energization-reply", "landscape-sheet-revision",
}
CHECKS_JUDGE = {"eor-review-corrections", "lv-cable-sizing", "foundation-strategy"}
CHECKS = {
    "data-hall-device-takeoff", "frame-extension-method",
    "seismic-diaphragm-shear", "roof-deck-design",
    "cooling-water-flush-plan", "mv-conveyance-study",
    "division-26-specifications", "data-center-site-model",
    "data-hall-mep-routing-offset", "data-hall-mep-routing",
    "heat-rejection-life-cycle-cost", "wind-diaphragm-shear",
}
BATCH_A = {
    "solar-witness-test-package": ("rubric", True),
    "fire-test-validation-memo": ("rubric", True),
    "data-center-site-model": ("checks", False),
    "data-hall-mep-routing": ("checks", False),
    "data-hall-mep-routing-offset": ("checks", False),
    "foundation-strategy": ("checks-judge", False),
    "heat-rejection-life-cycle-cost": ("checks", False),
    "wind-diaphragm-shear": ("checks", False),
}


def test_lists_cover_29_tasks():
  assert len(RUBRIC | CHECKS | CHECKS_JUDGE) == 29
  assert not (RUBRIC & CHECKS) and not (RUBRIC & CHECKS_JUDGE) and not (CHECKS & CHECKS_JUDGE)
  assert serve.RUBRIC_TASKS == RUBRIC
  assert serve.CHECKS_TASKS == CHECKS
  assert serve.CHECKS_JUDGE_TASKS == CHECKS_JUDGE


def test_session_key_and_matched_by():
  # evaluator metadata may only carry a `session` field
  assert serve.task_grading_kind(
      "", {"session": "data-hall-mep-routing__ZHHJxid__agent"}) == "checks"
  assert serve.task_grading_kind(
      "", {"session": "solar-witness-test-package__abc"}) == "rubric"
  assert serve.task_grading_info("", {"session": "foundation-strategy__wotaALH"}) == (
      "checks-judge", "metadata:foundation-strategy")
  assert serve.task_grading_info("checked mechanically", None) == ("checks", "heuristic")
  assert serve.task_grading_info("write a memo", None) == ("rubric", "default")
  old = os.environ.get("TASK_GRADING")
  try:
    os.environ["TASK_GRADING"] = "checks"
    assert serve.task_grading_info("write a memo", None) == ("checks", "env")
  finally:
    if old is None:
      os.environ.pop("TASK_GRADING", None)
    else:
      os.environ["TASK_GRADING"] = old


def test_grading_kind_by_task_metadata():
  for name in CHECKS:
    assert serve.task_grading_kind("", {"task_id": name}) == "checks", name
    assert serve.task_grading_kind("", {"task_name": "ple/" + name}) == "checks", name
  for name in CHECKS_JUDGE:
    assert serve.task_grading_kind("", {"name": name}) == "checks-judge", name
  for name in RUBRIC:
    assert serve.task_grading_kind("", {"id": name}) == "rubric", name
  # trial-dir style name with a run suffix and nested metadata path
  assert serve.task_grading_kind(
      "", {"task_id": {"path": "/tmp/tasks/foundation-strategy__wotaALH"}}) == "checks-judge"
  assert serve.task_grading_kind(
      "", {"metadata": {"task_name": "data-hall-mep-routing__CbwpdWa"}}) == "checks"


def test_env_override(monkeypatch=None):
  old = os.environ.get("TASK_GRADING")
  try:
    os.environ["TASK_GRADING"] = "checks"
    assert serve.task_grading_kind("", {"task_id": "solar-supplemental-review"}) == "checks"
    assert serve.rubric_layer_enabled("", {"task_id": "solar-supplemental-review"}) is False
    os.environ["TASK_GRADING"] = "rubric"
    assert serve.task_grading_kind("", {"task_id": "foundation-strategy"}) == "rubric"
  finally:
    if old is None:
      os.environ.pop("TASK_GRADING", None)
    else:
      os.environ["TASK_GRADING"] = old


def test_instruction_heuristic_fallback():
  chk = ("The design is scored: each hard gate is checked mechanically; "
         "schema gate -> clash gate -> connectivity gate.")
  assert serve.task_grading_kind(chk, None) == "checks"
  assert serve.rubric_layer_enabled(chk, None) is False
  memo = "Write a memo explaining the basis of your determination."
  assert serve.task_grading_kind(memo, None) == "rubric"
  assert serve.rubric_layer_enabled(memo, None) is True


def test_batch_a_8_tasks_skip_or_enable():
  for name, (kind, enabled) in BATCH_A.items():
    got = serve.task_grading_kind("irrelevant prose", {"task_id": name})
    assert got == kind, (name, got)
    assert serve.rubric_layer_enabled("irrelevant prose", {"task_id": name}) is enabled, name


def test_agent_rubric_layer_flag_and_v4_gate_skip():
  from test_v4_rubric import FakeSession  # tests/ on sys.path
  import tempfile
  with tempfile.TemporaryDirectory() as td:
    sess = FakeSession(td, "Submit `submission/model.ifc`.")
    sess.task = {"task_id": "data-center-site-model"}
    ag = serve.Agent(sess)
    assert ag.grading_kind == "checks" and ag.rubric_layer is False
    assert ag.grading_matched_by == "metadata:data-center-site-model"
    assert asyncio.run(ag.v4_gate()) == "skip"
    assert ag.ledger is None
    sess2 = FakeSession(td, "Write the supplemental review memo.")
    sess2.task = {"task_id": "solar-supplemental-review"}
    ag2 = serve.Agent(sess2)
    assert ag2.grading_kind == "rubric" and ag2.rubric_layer is True


def test_fixture_instructions_29_classification():
  import glob, json
  seen = {}
  for tr in glob.glob(
      "/home/user/Doubao/chats/38461066147510018/runs/sweep_logs/x/*/ple/runs/*/"
      "attempt1/jobs/dev/*/agent/trajectory.json"):
    name = tr.split("/jobs/dev/")[1].split("__")[0]
    if name not in seen:
      try:
        seen[name] = json.load(open(tr))["steps"][0]["message"]
      except Exception:
        pass
  if len(seen) < 29:
    print(f"  (fixture set has {len(seen)}/29 tasks, heuristic check on available)")
  # with task metadata: every available task classifies exactly
  allnames = RUBRIC | CHECKS | CHECKS_JUDGE
  for name, instr in seen.items():
    canon = name
    if canon not in allnames:  # fixture dirs truncate task names to 30 chars
      canon = next((n for n in allnames if n.startswith(name)), name)
    assert canon in allnames, name
    expect = ("rubric" if canon in RUBRIC else
              "checks-judge" if canon in CHECKS_JUDGE else "checks")
    assert serve.task_grading_kind(instr, {"task_id": name}) == expect, name
    assert serve.rubric_layer_enabled(instr, {"task_id": name}) is (expect == "rubric"), name
    # task=None fallback (no slug metadata): all non-rubric tasks must still
    # avoid the rubric layer (QA R101 had 2 checks tasks falling back to rubric)
    kind_none = serve.task_grading_kind(instr, None)
    if canon in RUBRIC:
      assert kind_none == "rubric", (name, kind_none)
    else:
      assert kind_none != "rubric", (name, kind_none)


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
