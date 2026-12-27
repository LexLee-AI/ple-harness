"""Offline tests for tools/writeup_gate.py — the pre-submit gate for the Kaggle Writeup.

Stage 1 full-marks contract (#4 7872320014) hard rules, enforced on every push by ci-unit:
  W1 Project Description <= 2000 words INCLUDING the 40-char SHA line (and the WRITEUP body
     counting its H1 also <= 2000);
  W2 KAGGLE_PACK.md §4 description block == WRITEUP.md body minus the H1, and the quoted
     `body = N words` figure matches the real count;
  W3 KAGGLE_PACK.md is in one of two legal SHA states: TEMPLATE (a `<...SHA_40 ...>` placeholder
     is present, §4 starts with the team line) or FINAL (the real 40-hex SHA line is the first
     line of §4 and the placeholder is removed);
  W4 tools/claims_lint.py exits 0.

Run: ../.venv/bin/python tests/test_writeup_gate.py   (stdlib only; also works with system python3)
"""

import importlib.util
import pathlib
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
GATE = ROOT / "tools" / "writeup_gate.py"


def load_gate_module():
  spec = importlib.util.spec_from_file_location("writeup_gate", GATE)
  mod = importlib.util.module_from_spec(spec)
  spec.loader.exec_module(mod)
  return mod


def build_fixture(tmp: pathlib.Path, *, title="# Title words", desc="alpha beta gamma", quoted=None,
                  template="<FINAL_MASTER_SHA_40 — git rev-parse origin/master at paste time>",
                  pack_desc=None, final_sha=None, stub_rc=0, with_lint=True):
  (tmp / "writeup").mkdir(parents=True, exist_ok=True)
  (tmp / "tools").mkdir(parents=True, exist_ok=True)
  (tmp / "writeup" / "WRITEUP.md").write_text(
      title + "\n\n" + desc + "\n\n---\n\n<!-- editorial notes after the separator are not part of the body -->\n",
      encoding="utf-8")
  body_words = len((title + "\n" + desc).split())
  q = body_words if quoted is None else quoted
  block_body = desc if pack_desc is None else pack_desc
  block = ("\n" + final_sha + "\n" + block_body + "\n") if final_sha else ("\n" + block_body + "\n")
  pack = ("# pack\n\n" + (template + "\n\n" if template else "")
          + "Source of truth: `WRITEUP.md` (body = " + str(q) + " words counting the H1).\n\n"
          "<!-- BEGIN DESCRIPTION -->" + block + "<!-- END DESCRIPTION -->\n")
  (tmp / "writeup" / "KAGGLE_PACK.md").write_text(pack, encoding="utf-8")
  if with_lint:
    (tmp / "tools" / "claims_lint.py").write_text(
        "import sys\nprint('VERDICT: ' + ('PASS' if %d == 0 else 'FAIL'))\nraise SystemExit(%d)\n" % (stub_rc, stub_rc),
        encoding="utf-8")
  return tmp


def run_gate(root: pathlib.Path, *extra):
  r = subprocess.run([sys.executable, str(GATE), "--root", str(root), *extra], capture_output=True, text=True)
  return r.returncode, r.stdout + r.stderr


def test_repo_tree_passes():
  rc, out = run_gate(ROOT)
  assert rc == 0 and "VERDICT: PASS" in out, (rc, out)
  w1 = [l for l in out.splitlines() if l.startswith("W1")][0]
  assert "desc+SHA=" in w1 and "limit=2000" in w1 and "OK" in w1, out
  print("ok   test_repo_tree_passes ::", w1.strip())


def test_clean_fixture_passes():
  with tempfile.TemporaryDirectory() as d:
    rc, out = run_gate(build_fixture(pathlib.Path(d)))
    assert rc == 0 and "VERDICT: PASS" in out, (rc, out)
  print("ok   test_clean_fixture_passes")


def test_sync_drift_fails():
  with tempfile.TemporaryDirectory() as d:
    fx = build_fixture(pathlib.Path(d), desc="alpha beta gamma", pack_desc="alpha beta DELTA")
    rc, out = run_gate(fx)
    assert rc == 1 and "W2  pack sync     FAIL" in out and "sync_pack.py" in out, (rc, out)
  print("ok   test_sync_drift_fails")


def test_over_budget_with_sha_line_fails():
  # desc 2000 words -> +1 SHA line = 2001 > 2000 (even though body w/ H1 would also fail)
  with tempfile.TemporaryDirectory() as d:
    fx = build_fixture(pathlib.Path(d), title="# T", desc=" ".join(["w"] * 2000))
    rc, out = run_gate(fx)
    assert rc == 1 and "W1  word budget   FAIL" in out and "desc+SHA=2001" in out, (rc, out)
  print("ok   test_over_budget_with_sha_line_fails")


def test_exact_boundary_passes():
  # 2-token H1 ("#" + "T") + 1998-word desc = 2000 body words; desc + SHA line = 1999 -> PASS
  with tempfile.TemporaryDirectory() as d:
    fx = build_fixture(pathlib.Path(d), title="# T", desc=" ".join(["w"] * 1998))
    rc, out = run_gate(fx)
    assert rc == 0 and "body(w/ H1)=2000" in out and "desc+SHA=1999" in out, (rc, out)
  print("ok   test_exact_boundary_passes")


def test_body_with_h1_over_limit_fails():
  # desc 1996 words + SHA = 1997 OK, but the H1 ("#" + 5 words = 6 tokens) makes the body 2002 -> FAIL
  with tempfile.TemporaryDirectory() as d:
    fx = build_fixture(pathlib.Path(d), title="# one two three four five", desc=" ".join(["w"] * 1996))
    rc, out = run_gate(fx)
    assert rc == 1 and "W1  word budget   FAIL" in out and "body(w/ H1)=2002" in out, (rc, out)
  print("ok   test_body_with_h1_over_limit_fails")


def test_finalized_state_passes():
  sha = "436701135f13321b4ce55524f397fadcbfd007bf"
  with tempfile.TemporaryDirectory() as d:
    fx = build_fixture(pathlib.Path(d), desc="alpha beta gamma", final_sha=sha, template=None)
    rc, out = run_gate(fx)
    assert rc == 0 and "[FINAL]" in out and ("finalized: top SHA line = " + sha) in out, (rc, out)
  print("ok   test_finalized_state_passes")


def test_finalized_with_placeholder_left_fails():
  sha = "436701135f13321b4ce55524f397fadcbfd007bf"
  with tempfile.TemporaryDirectory() as d:
    fx = build_fixture(pathlib.Path(d), desc="alpha beta gamma", final_sha=sha)  # template kept on purpose
    rc, out = run_gate(fx)
    assert rc == 1 and "W3  sha line      FAIL" in out and "STILL PRESENT" in out, (rc, out)
  print("ok   test_finalized_with_placeholder_left_fails")


def test_finalized_block_drift_fails():
  sha = "436701135f13321b4ce55524f397fadcbfd007bf"
  with tempfile.TemporaryDirectory() as d:
    # SHA line prepended, but the body under it drifted from WRITEUP.md
    fx = build_fixture(pathlib.Path(d), desc="alpha beta gamma", pack_desc="alpha beta DELTA",
                       final_sha=sha, template=None)
    rc, out = run_gate(fx)
    assert rc == 1 and "W2  pack sync     FAIL" in out and "[FINAL?]" in out, (rc, out)
  print("ok   test_finalized_block_drift_fails")


def test_missing_template_marker_fails():
  with tempfile.TemporaryDirectory() as d:
    fx = build_fixture(pathlib.Path(d), template=None)  # draft tree, no placeholder, no SHA line
    rc, out = run_gate(fx)
    assert rc == 1 and "W3  sha line      FAIL" in out and "placeholder MISSING" in out, (rc, out)
  print("ok   test_missing_template_marker_fails")


def test_quoted_body_count_mismatch_fails():
  with tempfile.TemporaryDirectory() as d:
    fx = build_fixture(pathlib.Path(d), quoted=999)
    rc, out = run_gate(fx)
    assert rc == 1 and "W2  pack sync     FAIL" in out and "999" in out, (rc, out)
  print("ok   test_quoted_body_count_mismatch_fails")


def test_missing_markers_fails():
  with tempfile.TemporaryDirectory() as d:
    fx = build_fixture(pathlib.Path(d))
    (fx / "writeup" / "KAGGLE_PACK.md").write_text("# pack without description markers\n", encoding="utf-8")
    rc, out = run_gate(fx)
    assert rc == 1 and "missing the BEGIN/END DESCRIPTION markers" in out, (rc, out)
  print("ok   test_missing_markers_fails")


def test_claims_lint_failure_fails():
  with tempfile.TemporaryDirectory() as d:
    fx = build_fixture(pathlib.Path(d), stub_rc=3)
    rc, out = run_gate(fx)
    assert rc == 1 and "W4  claims_lint   FAIL" in out and "rc=3" in out, (rc, out)
  print("ok   test_claims_lint_failure_fails")


def test_skip_claims_lint():
  with tempfile.TemporaryDirectory() as d:
    fx = build_fixture(pathlib.Path(d), with_lint=False)
    rc, out = run_gate(fx, "--skip-claims-lint")
    assert rc == 0 and "W4  claims_lint   SKIP" in out and "VERDICT: PASS" in out, (rc, out)
  print("ok   test_skip_claims_lint")


def test_sha_line_first_is_not_double_counted():
  mod = load_gate_module()
  sha = "0" * 40
  wc = mod.word_counts("# T\n\n" + sha + "\n\nalpha beta gamma\n")
  assert wc["has_sha_line"] is True and wc["desc_words"] == 4 and wc["desc_words_sha"] == 4, wc
  wc2 = mod.word_counts("# T\n\nalpha beta gamma\n")
  assert wc2["has_sha_line"] is False and wc2["desc_words_sha"] == wc2["desc_words"] + 1, wc2
  print("ok   test_sha_line_first_is_not_double_counted")


if __name__ == "__main__":
  test_repo_tree_passes()
  test_clean_fixture_passes()
  test_sync_drift_fails()
  test_over_budget_with_sha_line_fails()
  test_exact_boundary_passes()
  test_body_with_h1_over_limit_fails()
  test_finalized_state_passes()
  test_finalized_with_placeholder_left_fails()
  test_finalized_block_drift_fails()
  test_missing_template_marker_fails()
  test_quoted_body_count_mismatch_fails()
  test_missing_markers_fails()
  test_claims_lint_failure_fails()
  test_skip_claims_lint()
  test_sha_line_first_is_not_double_counted()
  print("\nPASSED")