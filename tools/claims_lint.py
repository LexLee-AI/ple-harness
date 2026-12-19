#!/usr/bin/env python3
"""Stale-claim lint for the D-01 (gemini-4-neon) switch.

Usage:
    python3 tools/claims_lint.py [entry] [--json]

After D-01 the entry declares `google-cloud/gemini-4-neon` and the artifacts
must be exported with that model_api (rules.md). The writeup, the runbook and
the workflow used to carry Route-A sentences ("dev artifacts were not generated
by the declared model", alias `gemma-4-26b-judge`, ...) and a workflow whose
`model_alias` default was `gemma-4-26b`. This read-only lint finds the ones
that still contradict the manifest. Per the lead ruling in issue #4
(2026-12-19), honest dev stand-in disclosures and historical records are NOT
stale claims and must not be deleted, so H3 is disclosure-aware:

  H1  .github/workflows/ple-kit.yml: `model_alias` default is gemini-4-neon and
      no non-comment line mentions gemma-4-26b (comments may keep history)
                                                                  (FAIL)
  H2  submission.yaml declares a model_api                        (FAIL)
  H3  no unexcused Route-A claim in writeup/**, artifacts_plan/**,
      submission.yaml, the workflow or the top-level *.md         (FAIL)
      A matched line is excused when
        (a) its file is a historical record: RESULTS_S2.md,
            writeup/sweep_failure_buckets.json, or a figure script
            writeup/make_*.py; or
        (b) its paragraph carries a disclosure: stand-in / NVIDIA /
            "not generated (on|by) the declared" / "runs only on the official
            Stage-2" / "previous alias".
  H4  gemma-4-26b mentions left in writeup/**, artifacts_plan/**,
      top-level *.md (may be historical: update or say "dev stand-in")  (WARN)
  H5  artifacts_plan/** still tells the reader to run /tmp/ple_merge.sh
      (that file is not in the repo: use tools/merge_shards.py)   (WARN)

Exit code 0 when no FAIL; 1 otherwise.
"""

from __future__ import annotations

import json
import os
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]

# Sentences that only made sense while the Route-A gemma freeze was in place:
# artifacts were not exported with the declared model, or the declared model
# was said to run only in Stage 2 while the judge was said to be ours too.
STALE_CLAIMS = [
    r"not\s+generated\s+(?:on|by)\s+the\s+declared",
    r"were\s+not\s+generated\s+by\s+the\s+declared",
    r"dev\s+artifacts\s+were\s+not\s+generated",
    r"stage\s*2\s+alone\s+is\s+served",
    r"the\s+declared\s+model\s+runs\s+only\s+on",
    r"declared\s+model\s+and\s+its\s+judge",
    r"gemma-4-26b-judge",
    r"不切回\s*gemini-4-neon",
]
STALE_RE = re.compile("|".join(f"(?:{p})" for p in STALE_CLAIMS), re.I)

# Lead ruling (#4, 2026-12-19): honest dev stand-in disclosures and historical
# records are not stale claims. H3 excuses a matched line when its file is a
# historical record, or when its paragraph carries disclosure wording.
HISTORICAL_FILES = {
    "RESULTS_S2.md",                       # old sweep run configuration record
    "writeup/sweep_failure_buckets.json",  # per-task "judge" field of the sweep
}
FIGURE_SCRIPT_RE = re.compile(r"^writeup/make_[^/]+\.py$")
DISCLOSURE_PATTERNS = [
    r"stand[\s-]?in",
    r"nvidia",
    r"not\s+generated\s+(?:on|by)\s+the\s+declared",
    r"dev\s+artifacts\s+were\s+not\s+generated",
    r"runs?\s+only\s+on\s+the\s+official\s+stage[\s-]*2",
    r"previous\s+alias",
]
DISCLOSURE_RE = re.compile(
    "|".join(f"(?:{p})" for p in DISCLOSURE_PATTERNS), re.I
)
GEMMA_RE = re.compile(r"gemma-4-26b", re.I)
MODEL_ALIAS_RE = re.compile(
    r"^\s*model_alias:\s*\n\s+description:[^\n]*\n\s+default:\s*\"([^\"]+)\"",
    re.M,
)
MODEL_API_RE = re.compile(r"^\s*model_api\s*:\s*([^\s#]+)", re.M)
PLE_MERGE_RE = re.compile(r"/tmp/ple_merge")
TEXT_EXT = {".md", ".txt", ".py", ".yml", ".yaml", ".sh", ".json", ".svg"}
SCAN_DIRS = ("writeup", "artifacts_plan")
MAX_BYTES = 2 * 1024 * 1024


def tracked_files(entry: pathlib.Path) -> list[str]:
  """Returns the repo-relative paths to scan (tracked files if git, else walk).

  Args:
    entry: Repository root.

  Returns:
    Sorted relative paths with a text extension under the scanned areas, plus
    the top-level markdown files and the workflow/submission files.
  """
  rels: list[str] = []
  try:
    out = os.popen(f"git -C {entry} ls-files -z").read()
    if out:
      rels = [p for p in out.split("\0") if p]
  except OSError:
    rels = []
  if not rels:
    for root, dirs, names in os.walk(entry):
      dirs[:] = [d for d in dirs if d not in (".git", "artifacts", "runs")]
      for n in names:
        rels.append(str(pathlib.Path(root, n).relative_to(entry)))
  picked = []
  for r in rels:
    p = pathlib.PurePosixPath(r)
    if p.suffix.lower() not in TEXT_EXT:
      continue
    if (p.parts[0] in SCAN_DIRS or len(p.parts) == 1
        or r in (".github/workflows/ple-kit.yml", "submission.yaml")):
      picked.append(r)
  return sorted(set(picked))


def scan_texts(entry: pathlib.Path) -> list[tuple[str, int, str]]:
  """Yields (path, line number, line) for every line of the scanned files."""
  rows = []
  for rel in tracked_files(entry):
    path = entry / rel
    try:
      if path.stat().st_size > MAX_BYTES:
        continue
      text = path.read_text(encoding="utf-8", errors="ignore")
    except OSError:
      continue
    for i, line in enumerate(text.splitlines(), 1):
      rows.append((rel, i, line))
  return rows


def is_historical(rel: str) -> bool:
  """True for files that record past runs (H3-exempt, H4 still warns)."""
  return rel in HISTORICAL_FILES or bool(FIGURE_SCRIPT_RE.match(rel))


def paragraph_of(rows: list[tuple[str, int, str]]) -> dict[tuple[str, int], str]:
  """Maps every scanned (path, line) to the text of its blank-line paragraph."""
  out: dict[tuple[str, int], str] = {}
  cur_rel = None
  cur: list[tuple[int, str]] = []

  def flush() -> None:
    if cur and cur_rel is not None:
      blob = " ".join(l for _, l in cur)
      for ln, _ in cur:
        out[(cur_rel, ln)] = blob
    cur.clear()

  for rel, i, line in rows:
    if rel != cur_rel:
      flush()
      cur_rel = rel
    if line.strip():
      cur.append((i, line))
    else:
      flush()
  flush()
  return out


def yaml_code_lines(text: str) -> list[tuple[int, str]]:
  """Yields (lineno, line) with YAML '#' comments stripped."""
  out = []
  for i, line in enumerate(text.splitlines(), 1):
    code = re.sub(r"(?:^|\s)#.*$", "", line)
    out.append((i, code))
  return out


def lint(entry: pathlib.Path) -> tuple[list[str], list[str], list[str]]:
  """Runs the checks.

  Args:
    entry: Repository root.

  Returns:
    (fails, warns, oks) message lists.
  """
  fails: list[str] = []
  warns: list[str] = []
  oks: list[str] = []

  wf = entry / ".github/workflows/ple-kit.yml"
  text = wf.read_text(encoding="utf-8", errors="ignore") if wf.is_file() else ""
  m = MODEL_ALIAS_RE.search(text)
  alias = m.group(1) if m else ""
  bad_gemma = [
      i for i, code in yaml_code_lines(text) if GEMMA_RE.search(code)
  ]
  if alias == "gemini-4-neon" and not bad_gemma:
    oks.append("H1 workflow model_alias default gemini-4-neon, no gemma-4-26b")
  else:
    fails.append(
        f"H1 workflow: model_alias default {alias!r} (want 'gemini-4-neon'),"
        f" gemma-4-26b lines: {bad_gemma[:5] or 'none'}"
    )

  sub = entry / "submission.yaml"
  sub_text = sub.read_text(encoding="utf-8", errors="ignore") if sub.is_file() else ""
  mm = MODEL_API_RE.search(sub_text)
  if mm and mm.group(1) == "google-cloud/gemini-4-neon":
    oks.append("H2 submission.yaml model_api google-cloud/gemini-4-neon")
  else:
    fails.append(f"H2 submission.yaml model_api {mm.group(1) if mm else None!r}")

  rows = scan_texts(entry)
  paras = paragraph_of(rows)
  claims = []
  excused = 0
  gemma_files: dict[str, list[int]] = {}
  merge_refs = []
  for rel, i, line in rows:
    if STALE_RE.search(line):
      if is_historical(rel) or DISCLOSURE_RE.search(paras.get((rel, i), line)):
        excused += 1
      else:
        claims.append(f"{rel}:{i}: {line.strip()[:140]}")
    if GEMMA_RE.search(line) and rel not in (
        ".github/workflows/ple-kit.yml", "submission.yaml"):
      gemma_files.setdefault(rel, []).append(i)
    if PLE_MERGE_RE.search(line):
      merge_refs.append(f"{rel}:{i}: {line.strip()[:120]}")
  if claims:
    fails.append(f"H3 stale Route-A claim(s): {len(claims)}\n      "
                 + "\n      ".join(claims[:10]))
  else:
    oks.append("H3 no unexcused Route-A claim in writeup/, artifacts_plan/, "
               "*.md, submission.yaml, workflow "
               f"({excused} disclosure/historical mention(s) allowed)")
  if gemma_files:
    shown = [f"{f}:{len(lines)} line(s)" for f, lines in gemma_files.items()]
    warns.append(f"H4 gemma-4-26b still mentioned in {len(gemma_files)} file(s): "
                 + ", ".join(shown[:10]))
  else:
    oks.append("H4 no gemma-4-26b mention")
  if merge_refs:
    warns.append(f"H5 /tmp/ple_merge.sh named in {len(merge_refs)} line(s) "
                 "(use tools/merge_shards.py): " + "; ".join(merge_refs[:4]))
  else:
    oks.append("H5 no /tmp/ple_merge.sh reference")
  return fails, warns, oks


def main(argv: list[str]) -> int:
  """Prints the report and returns the exit code.

  Args:
    argv: Command line arguments after the program name.

  Returns:
    0 when there is no FAIL, else 1.
  """
  flags = [a for a in argv if a.startswith("--")]
  args = [a for a in argv if not a.startswith("--")]
  entry = pathlib.Path(args[0] if args else ROOT)
  fails, warns, oks = lint(entry)
  if "--json" in flags:
    print(json.dumps({"ok": bool(not fails), "fails": fails, "warns": warns,
                      "oks": oks}, ensure_ascii=False))
  else:
    for o in oks:
      print("  ok    " + o)
    for w in warns:
      print("  warn  " + w)
    for f in fails:
      print("  FAIL  " + f)
    print("VERDICT: " + ("PASS" if not fails else "FAIL"))
  return 0 if not fails else 1


if __name__ == "__main__":
  sys.exit(main(sys.argv[1:]))