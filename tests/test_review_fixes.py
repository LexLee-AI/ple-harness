"""Regression tests for the T2 review fixes (fixes/serve_v34_review_fixes.patch).

The patch changes `serve.py` and one existing assertion in
`tests/test_harness_v3.py` (recomputed_ok no longer accepts "x").  This file
holds one test per finding F1-F6 and F10.

Run (from the repo root, in a venv with `openai` and `websockets`):
  python fixes/test_review_fixes.py
"""

import asyncio
import os
import pathlib
import sys
import tempfile

os.environ.setdefault("MODEL_NAME", "deepseek-ai/DeepSeek-V3.2")
os.environ.setdefault("MODEL_BASE_URL", "https://example.invalid/v1")
os.environ.setdefault("MODEL_API_KEY", "dummy")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))

import serve  # noqa: E402
from test_harness_v3 import FakeSession, make_reply  # noqa: E402


def run_verify(script):
  """Runs one scripted `Agent.verify()` round and returns its outcome."""
  tmp = tempfile.mkdtemp(prefix="ple_fix_")
  pathlib.Path(tmp, "output").mkdir()
  pathlib.Path(tmp, "output/report.md").write_text("the answer is 42")
  sess = FakeSession(tmp, "Save the report to `output/report.md`.", 3600)
  seen = {"n": 0}

  async def fake_complete(self, tool_choice="auto", reserve=None, head=None):
    r = script[min(seen["n"], len(script) - 1)]()
    seen["n"] += 1
    return r

  async def main():
    agent = serve.Agent(sess)
    orig = serve.Agent.complete
    serve.Agent.complete = fake_complete
    try:
      out = await agent.verify()
      return out, agent
    finally:
      serve.Agent.complete = orig

  (passed, issues, _), agent = asyncio.run(main())
  return passed, issues, seen["n"], sess, agent


def test_f1_verifier_bad_tool_args_do_not_crash():
  """A verifier tool call with a wrong argument name must not escape verify()."""
  script = [
      lambda: make_reply(calls=[("bash", {"cmd": "cat output/report.md"})]),
      lambda: make_reply(calls=[("read_file", {"file": "output/report.md"})]),
      lambda: make_reply(calls=[("bash", {"command": "cat output/report.md"})]),
      lambda: make_reply(
          '{"verdict": "PASS", "checked": ["cat"], "recomputed":'
          ' ["no quantitative claims in the deliverable"]}'
      ),
  ]
  passed, issues, n, sess, agent = run_verify(script)
  assert passed and issues == [], (passed, issues)
  assert n == 4, n
  assert agent.messages == []  # conversation restored after verify()
  print("F1 verifier tool-arg guard ok")


def test_f2_nested_verdict_does_not_override():
  assert serve.parse_verdict(
      '{"verdict": "FAIL", "issues": ["x"], "notes": {"verdict": "PASS"}}'
  ) == (False, ["x"])
  assert serve.parse_verdict(
      '{"verdict": "PASS", "recomputed": ["a"], "rounds": [{"verdict": "FAIL"}]}'
  ) == (True, [])
  # a wrapper object with no verdict of its own still resolves
  assert serve.parse_verdict('{"result": {"verdict": "PASS"}}') == (True, [])
  # two top-level verdicts: the last one still wins
  assert serve.parse_verdict(
      '{"verdict": "PASS"} then {"verdict": "FAIL", "issues": ["x"]}'
  ) == (False, ["x"])
  print("F2 nested verdict ok")


def test_f3_unparsable_verdict_reasked_once():
  script = [
      lambda: make_reply('{"verdict": "FAIL", "issues": ["x"]'),  # truncated
      lambda: make_reply(calls=[("bash", {"command": "cat output/report.md"})]),
      lambda: make_reply(
          '{"verdict": "PASS", "checked": ["cat"], "recomputed":'
          ' ["no quantitative claims in the deliverable"]}'
      ),
  ]
  passed, issues, n, sess, _ = run_verify(script)
  assert passed and issues == [], (passed, issues)
  assert n == 3, n
  assert any("no parsable verdict" in x for x in sess.logs), sess.logs
  print("F3 unparsable verdict re-ask ok")


def test_f3_second_unparsable_fails_closed_hc_unknown():
  # P1-53: a second unparsable reply must NOT fall back to PASS; the round
  # returns HC_UNKNOWN fail-closed (not verify_invalid, not PASS).
  script = [
      lambda: make_reply('{"verdict": "FAIL"'),
      lambda: make_reply('{"verdict": "FAIL"'),
  ]
  passed, issues, n, sess, _ = run_verify(script)
  assert passed is False and n == 2, (passed, n, issues)
  assert serve.verify_unknown(issues), issues
  assert not serve.verify_invalid(issues), issues
  assert any("no JSON verdict found" in x for x in sess.logs), sess.logs
  assert any("verdict = HC_UNKNOWN" in x for x in sess.logs), sess.logs
  assert not any("verdict = PASS" in x for x in sess.logs), sess.logs
  print("F3 second unparsable HC_UNKNOWN fail-closed ok")


def test_f4_parse_deliverables():
  assert serve.parse_deliverables(
      "Save it as Thelbridge_Verification_Memo_Item051_BlockC.docx."
  ) == ["Thelbridge_Verification_Memo_Item051_BlockC.docx"]
  assert serve.parse_deliverables("Set `max_output_tokens` to 8000.") == []
  assert serve.parse_deliverables(
      "Save the report to `output/report.md`."
  ) == ["output/report.md"]
  got = serve.parse_deliverables(
      "It should be saved as /filesystem/CFDME-2025-041_resolution_note_revA.docx"
      " please."
  )
  assert "/filesystem/CFDME-2025-041_resolution_note_revA.docx" in got, got
  print("F4 parse_deliverables ok")


def test_f5_output_contract_dot_slash():
  inst = (
      "## Where to put your answer\n\nSave everything under `./output/` in this"
      " workspace."
  )
  assert serve.parse_output_contract(inst, "/app/files") == ["/app/files/output"]
  print("F5 ./output contract ok")


def test_f6_recomputed_ok_requires_substance():
  assert not serve.recomputed_ok({"verdict": "PASS", "recomputed": ["x"]})
  assert not serve.recomputed_ok({"verdict": "PASS", "recomputed": [{}]})
  assert serve.recomputed_ok({
      "verdict": "PASS",
      "recomputed": ["no quantitative claims in the deliverable"],
  })
  assert serve.recomputed_ok({
      "verdict": "PASS",
      "recomputed": [{"claim": "diaphragm drift", "recomputed_value": "0.125 in"}],
  })
  print("F6 recomputed_ok substance ok")


def test_f10_collapse_guard_equal_sign_and_suffix():
  msgs = [{
      "role": "tool",
      "content": "wrote file=/work/out/x.csv and output/submission.zip",
  }]
  g = serve.collapse_guard(msgs, "done", ["output/submission.zip"])
  lines = [line[2:] for line in g.splitlines() if line.startswith("- ")]
  assert "/work/out/x.csv" in lines, lines
  # "submission.zip" is a suffix of "output/submission.zip": keep only the
  # longer spelling
  assert lines == ["output/submission.zip", "/work/out/x.csv"], lines
  print("F10 collapse guard ok")


def test_f4b_named_and_output_prose():
  """F4b: two prose shapes seen in the remaining dev instructions."""
  assert serve.parse_deliverables(
      "Return your work as a single Word document named"
      " Bramwick_Commons_Screen_Memo.docx, giving each determination."
  ) == ["Bramwick_Commons_Screen_Memo.docx"]
  got = serve.parse_deliverables(
      "One self-contained Python script at output/solution.py that builds the"
      " model with ifcopenshell."
  )
  assert "output/solution.py" in got, got
  print("F4b named/output prose ok")


if __name__ == "__main__":
  test_f1_verifier_bad_tool_args_do_not_crash()
  test_f2_nested_verdict_does_not_override()
  test_f3_unparsable_verdict_reasked_once()
  test_f3_second_unparsable_fails_closed_hc_unknown()
  test_f4_parse_deliverables()
  test_f4b_named_and_output_prose()
  test_f5_output_contract_dot_slash()
  test_f6_recomputed_ok_requires_substance()
  test_f10_collapse_guard_equal_sign_and_suffix()
