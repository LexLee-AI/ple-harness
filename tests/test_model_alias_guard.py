"""Offline tests for the ple-kit.yml D-01 guard step.

The guard (`Guard: model_alias == submission.yaml model_api id (D-01)`) is
inline python inside .github/workflows/ple-kit.yml so that it works on any
target_branch checkout (it must not depend on a file the checked-out branch may
not have). These tests extract the heredoc from the workflow and run it the way
the runner would: `python3 - submission.yaml "$MODEL_ALIAS"` with cwd = the
checkout root.

Run: ../.venv/bin/python tests/test_model_alias_guard.py
"""

import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "ple-kit.yml"
STEP_NAME = "Guard: model_alias == submission.yaml model_api id (D-01)"
STEP_MARKER = '- name: "Guard:'  # the step line (the same text also appears in the header comment)
YAML_INDENT = " " * 10  # the `run: |` block sits 10 spaces deep


def guard_step_text() -> str:
  text = WORKFLOW.read_text(encoding="utf-8")
  i = text.index(STEP_MARKER)
  # the step ends at the next step (`- name:` at the step indentation)
  j = text.index("\n      - name:", i)
  return text[i:j]


def guard_source() -> str:
  step = guard_step_text()
  j = step.index("<<'PY'")
  k = step.index("\n" + YAML_INDENT + "PY", j)
  lines = step[j:k].split("\n")[1:]  # drop the `python3 - submission.yaml ... <<'PY'` line
  out = []
  for ln in lines:
    assert ln.startswith(YAML_INDENT), repr(ln)
    out.append(ln[len(YAML_INDENT):])
  src = "\n".join(out) + "\n"
  compile(src, "<model_alias_guard>", "exec")
  return src


def run_guard(submission_text: str | None, alias: str):
  d = pathlib.Path(tempfile.mkdtemp(prefix="guard_"))
  if submission_text is not None:
    (d / "submission.yaml").write_text(submission_text, encoding="utf-8")
  p = subprocess.run(
      [sys.executable, "-", "submission.yaml", alias],
      input=guard_source(), cwd=str(d), capture_output=True, text=True, timeout=60)
  return p.returncode, p.stdout + p.stderr


def test_guard_is_inline_and_stdlib_only():
  src = guard_source()  # compiles
  assert "import yaml" not in src and "from yaml" not in src, "guard must not need PyYAML"
  step = guard_step_text()
  assert "inputs.command == 'check' || inputs.command == 'eval'" in step, step[:300]
  assert "steps.shard.outputs.skip != '1'" in step, step[:300]
  print("ok   test_guard_is_inline_and_stdlib_only")


def test_guard_runs_before_proxy_and_after_shard_selection():
  text = WORKFLOW.read_text(encoding="utf-8")
  i_shard = text.index("- name: Shard selection")
  i_guard = text.index(STEP_MARKER)
  i_proxy = text.index("- name: Start in-job model proxy")
  i_clone = text.index("- name: Clone ple kit")
  assert i_shard < i_guard < i_clone < i_proxy, (i_shard, i_guard, i_clone, i_proxy)
  print("ok   test_guard_runs_before_proxy_and_after_shard_selection")


def test_repo_submission_matches_neon():
  text = (ROOT / "submission.yaml").read_text(encoding="utf-8")
  rc, out = run_guard(text, "gemini-4-neon")
  assert rc == 0, out
  assert "ok - submission.yaml declares google-cloud/gemini-4-neon" in out, out
  print("ok   test_repo_submission_matches_neon")


def test_mismatch_fails_fast_with_fix_hint():
  text = (ROOT / "submission.yaml").read_text(encoding="utf-8")
  rc, out = run_guard(text, "gemma-4-26b")
  assert rc != 0, out
  assert "model_alias guard: FAIL" in out, out
  assert "google-cloud/gemini-4-neon" in out, out
  assert "Fix: pass -f model_alias=gemini-4-neon" in out, out
  assert "400 model-not-found" in out, out
  print("ok   test_mismatch_fails_fast_with_fix_hint")


def test_commented_model_api_is_ignored():
  sub = ("# model_api: google-cloud/gemma-4-26b\n"
         "model_api: google-cloud/gemini-4-neon\n")
  rc, out = run_guard(sub, "gemini-4-neon")
  assert rc == 0, out
  print("ok   test_commented_model_api_is_ignored")


def test_inline_comment_and_quotes_are_ok():
  for line in ("model_api: google-cloud/gemini-4-neon   # declared for D-01\n",
               "model_api: \"google-cloud/gemini-4-neon\"\n",
               "model_api: 'google-cloud/gemini-4-neon'\n",
               "model_api: gemini-4-neon\n"):
    rc, out = run_guard(line, "gemini-4-neon")
    assert rc == 0, (line, out)
  print("ok   test_inline_comment_and_quotes_are_ok")


def test_indented_model_api_is_not_top_level():
  sub = ("entry:\n  model_api: google-cloud/gemini-4-neon\n")
  rc, out = run_guard(sub, "gemini-4-neon")
  assert rc != 0 and "no top-level `model_api:` line" in out, out
  print("ok   test_indented_model_api_is_not_top_level")


def test_missing_or_empty_submission_fails():
  rc, out = run_guard(None, "gemini-4-neon")
  assert rc != 0 and "cannot read submission.yaml" in out, out
  rc, out = run_guard("# nothing declared\n", "gemini-4-neon")
  assert rc != 0 and "no top-level `model_api:` line" in out, out
  print("ok   test_missing_or_empty_submission_fails")


def test_empty_alias_fails():
  sub = "model_api: google-cloud/gemini-4-neon\n"
  rc, out = run_guard(sub, "")
  assert rc != 0 and "model_alias guard: FAIL" in out, (rc, out)
  print("ok   test_empty_alias_fails")


if __name__ == "__main__":
  test_guard_is_inline_and_stdlib_only()
  test_guard_runs_before_proxy_and_after_shard_selection()
  test_repo_submission_matches_neon()
  test_mismatch_fails_fast_with_fix_hint()
  test_commented_model_api_is_ignored()
  test_inline_comment_and_quotes_are_ok()
  test_indented_model_api_is_not_top_level()
  test_missing_or_empty_submission_fails()
  test_empty_alias_fails()
  print("\nPASSED")