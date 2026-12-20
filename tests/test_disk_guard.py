"""Offline tests for the two runner-disk guards in .github/workflows/ple-kit.yml.

Run 50513721538 kit(1) ran 5 serial tasks in 88.7 min and the GitHub-hosted
runner died with `No space left on device` before any upload step. The workflow
now has:

1. `Eval task-count guard` (inline python, stdlib only): fail fast when a job
   would run more than `inputs.max_tasks_per_job` tasks (default 2).
2. An inline bash `disk_guard.sh` started by the Run step for eval: logs
   `df -Pm /` every 30 s, prunes Docker build cache / dangling images at
   < 10 GB, and prunes unused images older than 10 min at < 6 GB.

Both are inline so they work whatever target_branch is checked out. These
tests extract the two snippets from the YAML and run them against stub
`df` / `docker` binaries; no Docker, no network.

Run: python3 tests/test_disk_guard.py
"""

import os
import pathlib
import re
import stat
import subprocess
import sys
import tempfile

ROOT = pathlib.Path(__file__).resolve().parents[1]
WORKFLOW = ROOT / ".github" / "workflows" / "ple-kit.yml"
TEXT = WORKFLOW.read_text(encoding="utf-8")
PY_INDENT = " " * 10  # `run: |` content indent of the task-count guard step


def task_guard_source() -> str:
  marker = '- name: "Eval task-count guard'
  i = TEXT.index(marker)
  j = TEXT.index("<<'PY'", i)
  start = TEXT.index("\n", j) + 1
  k = TEXT.index("\n" + PY_INDENT + "PY\n", start)
  lines = TEXT[start:k].split("\n")
  out = []
  for ln in lines:
    assert ln.startswith(PY_INDENT), repr(ln)
    out.append(ln[len(PY_INDENT):])
  src = "\n".join(out) + "\n"
  compile(src, "<task_count_guard>", "exec")
  return src


def disk_guard_source() -> str:
  marker = 'cat > "$RUNNER_TEMP/disk_guard.sh" <<\'GUARD\''
  i = TEXT.index(marker)
  start = TEXT.index("\n", i) + 1
  k = TEXT.index("\n" + PY_INDENT + "GUARD\n", start)
  # The Run step's `run: |` block drops PY_INDENT spaces from every line; the
  # heredoc body was written 4 spaces deeper for readability.
  lines = TEXT[start:k].split("\n")
  out = []
  for ln in lines:
    assert ln.startswith(PY_INDENT), repr(ln)
    out.append(ln[len(PY_INDENT):])
  src = "\n".join(out) + "\n"
  assert src.startswith("    #!/bin/bash"), repr(src[:40])
  return src


def run_task_guard(tasks: str, max_tasks: str):
  p = subprocess.run(
      [sys.executable, "-", tasks, max_tasks],
      input=task_guard_source(), capture_output=True, text=True, timeout=60)
  return p.returncode, p.stdout + p.stderr


def test_task_guard_accepts_up_to_two_tasks():
  for tasks in ("a", "a,b"):
    rc, out = run_task_guard(tasks, "2")
    assert rc == 0, out
    assert "max_tasks_per_job=2" in out, out
  print("ok   test_task_guard_accepts_up_to_two_tasks")


def test_task_guard_fails_fast_on_five_tasks():
  rc, out = run_task_guard("a,b,c,d,e", "2")
  assert rc != 0, out
  assert "FAIL - 5 tasks in one job > max_tasks_per_job=2" in out, out
  assert "50513721538" in out and "shards=N" in out, out
  print("ok   test_task_guard_fails_fast_on_five_tasks")


def test_task_guard_zero_or_empty_means_no_cap():
  for mx in ("0", ""):
    rc, out = run_task_guard("a,b,c,d,e", mx)
    assert rc == 0, (mx, out)
    rc, out = run_task_guard("", mx)
    assert rc == 0, (mx, out)
  print("ok   test_task_guard_zero_or_empty_means_no_cap")


def test_task_guard_empty_tasks_means_all_and_fails():
  rc, out = run_task_guard("", "2")
  assert rc != 0, out
  assert "ALL dev tasks" in out and "max_tasks_per_job=2" in out, out
  assert "empty tasks input means ALL dev tasks" in out, out
  print("ok   test_task_guard_empty_tasks_means_all_and_fails")


def test_task_guard_rejects_non_integer_cap():
  rc, out = run_task_guard("a,b", "two")
  assert rc != 0 and "not an integer" in out, out
  print("ok   test_task_guard_rejects_non_integer_cap")


def _stub_bin(tmp: pathlib.Path, avail: str):
  bin_dir = tmp / "bin"
  bin_dir.mkdir()
  df = bin_dir / "df"
  df.write_text(
      "#!/bin/bash\n"
      'echo "Filesystem 1048576-blocks Used Available Capacity Mounted on"\n'
      'if [ "$FAKE_AVAIL" = "GARBAGE" ]; then echo "not-a-df-output"; exit 0; fi\n'
      'echo "/dev/root 145000 1000 $FAKE_AVAIL 1% /"\n',
      encoding="utf-8")
  docker = bin_dir / "docker"
  docker.write_text(
      "#!/bin/bash\n"
      'echo "docker $@" >> "$FAKE_DOCKER_LOG"\n'
      'if [ "$1" = "system" ]; then echo "TYPE TOTAL ACTIVE SIZE RECLAIMABLE"; fi\n'
      'if [ "$1" = "image" ] && [ "$2" = "ls" ]; then\n'
      '  printf "harbor-env-task1:latest|sha256:ccc\\nplebench-task-foo:abc|sha256:bbb\\nnginx:latest|sha256:aaa\\n"\n'
      'fi\n'
      'if [ "$1" = "image" ] && [ "$2" = "inspect" ]; then\n'
      '  case "$*" in\n'
      '    *Created*) echo "2026-12-19T00:00:00Z";;\n'
      '    *plebench-task-foo*) echo "sha256:bbb";;\n'
      '    *harbor-env-task1*) echo "sha256:ccc";;\n'
      '    *) echo "sha256:aaa";;\n'
      '  esac\n'
      'fi\n'
      "exit 0\n",
      encoding="utf-8")
  du = bin_dir / "du"
  du.write_text(
      "#!/bin/bash\n"
      'echo "du $@" >> "$FAKE_DOCKER_LOG"\n'
      'echo "2.0G\t/var/lib/docker"\n'
      "exit 0\n",
      encoding="utf-8")
  for p in (df, docker, du):
    p.chmod(p.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
  return bin_dir


def run_disk_guard(avail: str, extra_env=None):
  tmp = pathlib.Path(tempfile.mkdtemp(prefix="disk_guard_"))
  bin_dir = _stub_bin(tmp, avail)
  script = tmp / "disk_guard.sh"
  script.write_text(disk_guard_source(), encoding="utf-8")
  log = tmp / "docker_calls.log"
  env = {
      **os.environ,
      "PATH": f"{bin_dir}:{os.environ.get('PATH', '')}",
      "DISK_GUARD_ONCE": "1",
      "FAKE_DOCKER_LOG": str(log),
      "FAKE_AVAIL": avail,
  }
  env.update(extra_env or {})
  p = subprocess.run(
      ["bash", str(script)], env=env, capture_output=True, text=True,
      timeout=60)
  calls = log.read_text(encoding="utf-8") if log.exists() else ""
  return p.returncode, p.stdout + p.stderr, calls


def test_disk_guard_no_prune_when_plenty_of_space():
  rc, out, calls = run_disk_guard("30000")
  assert rc == 0, out
  assert "avail=30000MB soft=10240MB hard=6144MB" in out, out
  assert "prune" not in calls, calls
  assert "system df" in calls and "du -shx" in calls, calls  # baseline diagnostics
  assert "] baseline: " in out and "[disk-guard du]" in out, out
  print("ok   test_disk_guard_no_prune_when_plenty_of_space")


def test_disk_guard_soft_threshold_prunes_cache_and_dangling():
  rc, out, calls = run_disk_guard("8000")
  assert rc == 0, out
  assert "soft threshold:" in out, out
  assert "docker container prune -f" in calls, calls
  assert "docker builder prune -af" in calls, calls
  assert "du -shx" in calls and "[disk-guard du]" in out, out
  assert re.search(r"(?m)^docker image prune -f$", calls), calls
  assert "image prune -af --filter" not in calls, calls
  print("ok   test_disk_guard_soft_threshold_prunes_cache_and_dangling")


def test_disk_guard_hard_threshold_prunes_old_unused_images():
  rc, out, calls = run_disk_guard("3000")
  assert rc == 0, out
  assert "soft threshold:" in out and "hard threshold:" in out, out
  assert "docker image rm harbor-env-task1:latest" in calls, calls
  assert "removing unused image older than 10m: harbor-env-task1:latest" in out, out
  assert "docker image rm plebench-task-foo" not in calls, calls
  assert "removing unused image older than 10m: plebench-task-foo" not in out, out
  assert "docker image prune -af --filter" not in calls, calls
  assert "system df" in calls, calls
  print("ok   test_disk_guard_hard_threshold_prunes_old_unused_images")


def test_disk_guard_ignores_unparseable_df():
  rc, out, calls = run_disk_guard("GARBAGE")
  assert rc == 0, out
  assert "avail=999999MB" in out, out
  assert "prune" not in calls, calls
  print("ok   test_disk_guard_ignores_unparseable_df")


def test_workflow_wires_guard_and_uploads_log():
  assert "max_tasks_per_job:" in TEXT and 'default: "2"' in TEXT
  assert "disk_guard.sh" in TEXT and "disk_guard.log" in TEXT
  i_run = TEXT.index("- name: Run")
  i_tail = TEXT.index("--- disk after eval ---", i_run)
  assert i_run < i_tail, "Run step must log disk after eval"
  assert "${{ runner.temp }}/disk_guard.log" in TEXT, "upload logs must include disk_guard.log"
  print("ok   test_workflow_wires_guard_and_uploads_log")


if __name__ == "__main__":
  test_task_guard_accepts_up_to_two_tasks()
  test_task_guard_fails_fast_on_five_tasks()
  test_task_guard_zero_or_empty_means_no_cap()
  test_task_guard_empty_tasks_means_all_and_fails()
  test_task_guard_rejects_non_integer_cap()
  test_disk_guard_no_prune_when_plenty_of_space()
  test_disk_guard_soft_threshold_prunes_cache_and_dangling()
  test_disk_guard_hard_threshold_prunes_old_unused_images()
  test_disk_guard_ignores_unparseable_df()
  test_workflow_wires_guard_and_uploads_log()
  print("ALL DISK GUARD TESTS PASSED")