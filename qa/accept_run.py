#!/usr/bin/env python3
"""Stage 2 eval-run acceptance helper (QA; STAGE2_QA_CHECKLIST §24.4 v1.3, §24.9).

Reads a downloaded artifacts bundle (manifest.json + <task>/trajectory.json + logs
artifact extracted alongside, i.e. ple/runs/<run>/attempt1/jobs/dev/<task>__xxx/agent/
lex-ple-harness.txt + verifier/grade.json) and prints a per-task verdict:

  VALID-FULL   §24.4 v1.4 full chain: ledger source=llm, DA ok (gate path only — a
               `(convergence mode; log only, no patch)` line does NOT count), memo block
               inserted, >=1 audit round; 429 <= 5% of requests; aux retries=0; and an
               hc verdict (v1.3: `v4 hc: PASS`, or `v4 hc: convergence mode - N defect(s)
               logged (no bounce)`, or `v4 hc: rounds used up with N residual defect(s)`,
               or v1.4 (d) `v4 hc: M3 warning only (K item(s)); not bouncing, the verifier
               takes over`; the gate must have run: `v4 hc M6 contract:` + `v4 hc M4
               register:` lines).
  VALID-C      converged: ledger source=llm + hc verdict + `v4 hc: convergence ON (...)`,
               but missing DA ok / memo inserted / audit round (score counts for G1-G4,
               must NOT be cited as "M2 audit / full v4 chain works"; if the hc verdict
               is a logged-defects form, report "hc: N defect(s) at cutoff", never "hc PASS").
  INVALID      anything else (429 > 5%, aux retry, ledger fallback/empty, no hc verdict
               or verdict without M6/M4 gate evidence, audit call failed / no parsable
               reply / reply not a JSON object, ...).

  --nonv4 (v1.4.2, 12-20 19:10Z, ablation-OFF arm only): the OFF arm runs with
  LEDGER_ENABLED=0 / AUDIT_ROUNDS=0 / HARDCHECK_ENABLED=0 / VERIFY_ROUNDS=0, so no
  `v4 ` line exists by design.  Hygiene only: `done after N request(s)` present,
  429 <= 5%, aux retries == 0, AND zero `v4 ` signal lines (a log that HAS v4 lines
  is an ON-arm bundle -> INVALID: use the default mode).  Clean -> VALID-PLAIN
  (v3.8 baseline reading; never cite as v4 chain).

Usage:
  python3 qa/accept_run.py <bundle_dir> [--expect-tasks N]
      [--model google-cloud/gemini-4-neon] [--head SHA] [--repo GIT_REPO] [--json]
      [--nonv4]   # ablation-OFF arm only

Exit: 0 = every manifest task VALID-FULL/VALID-C, no stale task, count == expect (if given),
      harness tree re-digest == manifest.harness.tree, optional --repo/--head tree match;
      1 = otherwise; 2 = usage / unreadable manifest.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import subprocess
import sys

ARTIFACT_TOP_RE = re.compile(r"(dev[-_]?)?artifacts?", re.I)
RE_429 = re.compile(r"Error code: 429")
RE_REQ = re.compile(r"done after (\d+) request\(s\)")
RE_AUX = re.compile(
    r"v4 aux: model=(\S+) finish=(\S*) len=(\d+) completion=(\d+) reasoning=(\d+) "
    r"effort=(\S+) retries=(\d+)")
RE_LEDGER = re.compile(r"v4 ledger: n=(\d+) source=(\w+)")
RE_LEDGER_LINE = re.compile(r"v4 ledger: .*")
RE_MEMO = re.compile(r"v4 memo block: (inserted|re-inserted)")
RE_AUDIT_ROUND = re.compile(r"v4 audit round (\d+): (PASS|FAIL)")
RE_CONV = re.compile(r"v4 hc: convergence ON \((.*)\)")
RE_HCPASS = re.compile(r"v4 hc: PASS")
RE_HCFAIL = re.compile(r"v4 hc: FAIL")
# §24.4 v1.3 (2026-12-19 17:05Z): two more terminal hc verdict lines accepted
# as "the hc gate ran on the final deliverables and left a definite verdict":
#   (b) convergence mode, defects only logged, never bounced (wrap-up gate /
#       convergence-log-only pass):  `v4 hc: convergence mode - N defect(s) logged (no bounce): codes`
#   (c) non-convergence bounce rounds used up: `v4 hc: rounds used up with N residual defect(s): codes`
RE_HC_CONV_LOGGED = re.compile(
    r"v4 hc: convergence mode - (\d+) defect\(s\) logged \(no bounce\): (.*)")
RE_HC_EXHAUSTED = re.compile(
    r"v4 hc: rounds used up with (\d+) residual defect\(s\): (.*)")
# §24.4 v1.4 (2026-12-20 04:0xZ): fourth terminal hc form, from serve.py hc_gate:
#   `if not defects: if m3_warn: log("v4 hc: M3 warning only (K item(s)); not bouncing,
#    the verifier takes over"); save_hc_state(); return "pass"`
# It is the same return value as the PASS branch: zero defects, only state-only M3
# warnings (kept in hardchecks.json).  Accepted like PASS; report "hc: 0 defect(s)
# at cutoff; M3 warning-only (K)" -- never "hc PASS" without the warning.
RE_HC_WARN_ONLY = re.compile(
    r"v4 hc: M3 warning only \((\d+) item\(s\)\); not bouncing, the verifier takes over")
RE_HC_M6 = "v4 hc M6 contract:"
RE_HC_M4 = "v4 hc M4 register:"
RE_LEDGER_BAD = ("ledger_fallback", "ledger: empty", "v4 layer inert")


def tree_from_manifest_files(files: dict) -> str:
  """sha256 over '<mode> <blob sha> <path>\\n', sorted by path bytes (kit harness_tree)."""
  d = hashlib.sha256()
  for p in sorted(files, key=lambda x: x.encode()):
    parts = str(files[p]).split()
    if len(parts) != 2:
      continue
    mode, sha = parts
    d.update(f"{mode} {sha} {p}\n".encode())
  return d.hexdigest()


def git_tree(repo: str, sha: str) -> str | None:
  try:
    out = subprocess.run(["git", "-C", repo, "ls-tree", "-r", "-z", sha],
                         capture_output=True, check=True, timeout=60).stdout
  except (OSError, subprocess.SubprocessError):
    return None
  rows = []
  for rec in out.split(b"\x00"):
    if not rec:
      continue
    meta, _, path = rec.partition(b"\t")
    parts = meta.decode().split()
    if len(parts) != 3 or parts[1] != "blob":
      continue
    p = path.decode("utf-8", "surrogateescape")
    if p == ".env" or p.startswith(".git/"):
      continue
    seg = p.strip("/").split("/")
    if ARTIFACT_TOP_RE.fullmatch(seg[0]):
      continue
    if len(seg) >= 3 and seg[0] == "runs" and seg[2] == "artifacts":
      continue
    rows.append((path, parts[0], parts[2]))
  d = hashlib.sha256()
  for path, mode, blob in sorted(rows, key=lambda r: r[0]):
    d.update(f"{mode} {blob} ".encode() + path + b"\n")
  return d.hexdigest()


def classify(log_text: str) -> tuple[str, dict, list[str]]:
  """Per-task §24.4 v1.2 verdict from the agent log text."""
  lines = log_text.splitlines()
  reasons: list[str] = []
  info: dict = {}
  info["n429"] = sum(1 for ln in lines if RE_429.search(ln))
  m = None
  for ln in lines:
    m = RE_REQ.search(ln) or m
  info["requests"] = int(m.group(1)) if m else None
  aux = [RE_AUX.search(ln) for ln in lines]
  aux = [a for a in aux if a]
  info["aux_n"] = len(aux)
  info["aux_retries"] = [int(a.group(7)) for a in aux]
  info["aux_reasoning"] = [int(a.group(5)) for a in aux]
  info["aux_effort"] = [a.group(6) for a in aux]
  info["aux_finish"] = [a.group(2) for a in aux]

  info["ledger"] = None
  for ln in lines:
    mm = RE_LEDGER.search(ln)
    if mm:
      info["ledger"] = (int(mm.group(1)), mm.group(2))
  info["ledger_bad_line"] = next((ln.strip()[:160] for ln in lines
                                  if any(b in ln for b in RE_LEDGER_BAD)), None)
  # PR #30 (Phase A, 2026-12-19): under convergence v4_gate logs a read-only DA
  # verdict `v4 direct answers: ok|FAIL ... (convergence mode; log only, no patch)`.
  # That line is NOT a gate-path DA ok (no patch / no memo insert / no audit) and
  # must not count toward VALID-FULL; only the gate-path line does.
  _DA_LOGONLY = "(convergence mode; log only, no patch)"
  info["da_ok"] = sum(1 for ln in lines if "v4 direct answers: ok" in ln and _DA_LOGONLY not in ln)
  info["da_fail"] = sum(1 for ln in lines if "v4 direct answers: FAIL" in ln and _DA_LOGONLY not in ln)
  info["da_ok_logonly"] = sum(1 for ln in lines if "v4 direct answers: ok" in ln and _DA_LOGONLY in ln)
  info["da_fail_logonly"] = sum(1 for ln in lines if "v4 direct answers: FAIL" in ln and _DA_LOGONLY in ln)
  info["budget_deferred"] = sum(1 for ln in lines if "v4 hc: budget convergence deferred" in ln)
  info["memo"] = next((mm.group(1) for ln in lines if (mm := RE_MEMO.search(ln))), None)
  info["audit_rounds"] = [(int(mm.group(1)), mm.group(2)) for ln in lines
                          if (mm := RE_AUDIT_ROUND.search(ln))]
  info["audit_skip_parse"] = sum(1 for ln in lines if "skipped (no parsable reply)" in ln)
  info["audit_call_failed"] = sum(1 for ln in lines if "v4 audit: call failed" in ln)
  info["audit_not_json"] = sum(1 for ln in lines if "reply was not a JSON object" in ln)
  info["audit_skipped_conv"] = sum(1 for ln in lines if "skipped (convergence mode)" in ln)
  info["audit_skipped_time"] = sum(1 for ln in lines if "skipped (little time left)" in ln)
  # run D (2026-12-19): zip-only deliverables make collect_audit_text empty -> gate
  # logs `v4 audit: skipped (no text deliverable)`; count it so the run-D wind task
  # is not mistaken for a silent skip.
  info["audit_skipped_notext"] = sum(1 for ln in lines if "skipped (no text deliverable)" in ln)
  info["convergence"] = next((mm.group(1) for ln in lines if (mm := RE_CONV.search(ln))), None)
  info["hc_pass"] = bool(any(RE_HCPASS.search(ln) for ln in lines))
  info["hc_fail"] = bool(any(RE_HCFAIL.search(ln) for ln in lines))
  # --- §24.4 v1.3 hc verdict forms ---
  info["hc_conv_logged"] = [(int(mm.group(1)), mm.group(2)[:200]) for ln in lines
                            if (mm := RE_HC_CONV_LOGGED.search(ln))]
  info["hc_exhausted"] = [(int(mm.group(1)), mm.group(2)[:200]) for ln in lines
                          if (mm := RE_HC_EXHAUSTED.search(ln))]
  info["hc_warn_only"] = [int(mm.group(1)) for ln in lines
                          if (mm := RE_HC_WARN_ONLY.search(ln))]
  info["audit_no_grounded"] = sum(1 for ln in lines if "v4 audit: no grounded requirements; skipped" in ln)
  info["audit_reqs_dropped"] = sum(int(mm.group(1)) for ln in lines
                                   if (mm := re.search(r"auditor_requirements_dropped: (\d+)", ln)))
  info["hc_m6"] = sum(1 for ln in lines if RE_HC_M6 in ln)
  info["hc_m4"] = sum(1 for ln in lines if RE_HC_M4 in ln)
  info["hc_gate_ran"] = bool(info["hc_m6"] and info["hc_m4"])
  info["hc_skipped_time"] = sum(1 for ln in lines if "v4 hc: skipped (little time left)" in ln)
  if info["hc_pass"] and not info["hc_fail"]:
    info["hc_verdict"] = "PASS"
  elif info["hc_warn_only"] and not info["hc_fail"]:
    info["hc_verdict"] = "WARN_ONLY"
  elif info["hc_conv_logged"] and info["convergence"]:
    info["hc_verdict"] = "CONV_LOGGED"
  elif info["hc_exhausted"] and not info["convergence"]:
    info["hc_verdict"] = "EXHAUSTED"
  else:
    info["hc_verdict"] = None

  # --- §24.4 v1.2 ---
  if info["requests"]:
    frac = info["n429"] / info["requests"]
    info["429_frac"] = round(frac, 4)
    if frac > 0.05:
      reasons.append(f"429 {info['n429']}/{info['requests']}={frac:.1%} > 5%")
  else:
    info["429_frac"] = None
    reasons.append("no 'done after N request(s)' line (requests unknown)")
  if any(r > 0 for r in info["aux_retries"]):
    reasons.append(f"aux retries>0: {info['aux_retries']}")
  if info["ledger_bad_line"]:
    reasons.append(f"ledger bad: {info['ledger_bad_line']}")
  if not info["ledger"] or info["ledger"][1] != "llm" or info["ledger"][0] < 1:
    reasons.append(f"ledger not source=llm n>=1 (got {info['ledger']})")
  # --- §24.4 v1.3: hc verdict forms (PASS / convergence-logged / rounds-exhausted)
  if info["hc_fail"]:
    reasons.append("v4 hc: FAIL line present")
  if not info["hc_verdict"]:
    reasons.append("v4 hc verdict missing (need 'v4 hc: PASS', 'v4 hc: convergence mode - N defect(s) logged (no bounce)', 'v4 hc: rounds used up with N residual defect(s)', or v1.4 'v4 hc: M3 warning only (K item(s)); not bouncing, the verifier takes over')")
  elif not info["hc_gate_ran"]:
    reasons.append("v4 hc verdict without gate evidence (no `v4 hc M6 contract:` / `v4 hc M4 register:` lines)")
  if info["audit_skip_parse"] or info["audit_call_failed"] or info["audit_not_json"]:
    reasons.append("audit failed to parse/call")

  full = (bool(info["da_ok"]) and info["memo"] is not None and len(info["audit_rounds"]) >= 1)
  info["full_chain"] = full
  if reasons:
    return "INVALID", info, reasons
  if full:
    return "VALID-FULL", info, reasons
  if info["convergence"]:
    return "VALID-C", info, reasons
  return "INVALID", info, ["missing DA ok / memo inserted / audit round and no convergence line"]


RE_V4_ANY = re.compile(r"v4 (?:ledger:|direct answers:|audit round \d+:|audit:|memo block:|hc[ :]|hc M\d|aux:)")


def classify_plain(log_text: str) -> tuple[str, dict, list[str]]:
  """Ablation-OFF arm (v4 layers disabled in submission.yaml): no v4 signals exist by
  design.  Hygiene checks only: requests line present, 429 <= 5%, aux retries == 0,
  and NO v4 signal lines (a log with v4 lines is an ON-arm bundle -> INVALID)."""
  lines = log_text.splitlines()
  reasons: list[str] = []
  info: dict = {"plain_harness": True}
  v4_lines = [i + 1 for i, ln in enumerate(lines) if RE_V4_ANY.search(ln)]
  info["v4_lines"] = len(v4_lines)
  if v4_lines:
    reasons.append(f"v4 signal lines present ({len(v4_lines)}, first L{v4_lines[0]}) — --nonv4 is for the ablation-OFF arm only")
  info["n429"] = sum(1 for ln in lines if RE_429.search(ln))
  m = None
  for ln in lines:
    m = RE_REQ.search(ln) or m
  info["requests"] = int(m.group(1)) if m else None
  aux = [a for a in (RE_AUX.search(ln) for ln in lines) if a]
  info["aux_n"] = len(aux)
  info["aux_retries"] = [int(a.group(7)) for a in aux]
  info["aux_reasoning"] = [int(a.group(5)) for a in aux]
  info["aux_effort"] = [a.group(6) for a in aux]
  if info["requests"]:
    frac = info["n429"] / info["requests"]
    info["429_frac"] = round(frac, 4)
    if frac > 0.05:
      reasons.append(f"429 {info['n429']}/{info['requests']}={frac:.1%} > 5%")
  else:
    info["429_frac"] = None
    reasons.append("no 'done after N request(s)' line (requests unknown)")
  if any(r > 0 for r in info["aux_retries"]):
    reasons.append(f"aux retries>0: {info['aux_retries']}")
  info["full_chain"] = False
  if reasons:
    return "INVALID", info, reasons
  return "VALID-PLAIN", info, reasons


def main(argv: list[str]) -> int:
  ap = argparse.ArgumentParser(description="Stage 2 eval-run acceptance helper")
  ap.add_argument("bundle_dir")
  ap.add_argument("--expect-tasks", type=int, default=0)
  ap.add_argument("--model", default="google-cloud/gemini-4-neon")
  ap.add_argument("--head", default="")
  ap.add_argument("--repo", default="")
  ap.add_argument("--json", action="store_true")
  ap.add_argument("--nonv4", action="store_true",
                  help="ablation-OFF arm bundle: v4 signals are absent by design; judge by plain hygiene (requests/429/aux, zero v4 lines) only")
  a = ap.parse_args(argv[1:])

  b = os.path.abspath(a.bundle_dir)
  mpath = os.path.join(b, "manifest.json")
  if not os.path.isfile(mpath):
    print(f"no manifest.json under {b}", file=sys.stderr)
    return 2
  man = json.load(open(mpath, encoding="utf-8"))
  h = man.get("harness") or {}
  out: dict = {"bundle": b, "manifest": {
      "created": man.get("created"), "model_api": h.get("model_api"),
      "commit": h.get("commit"), "dirty": h.get("dirty"), "tree": h.get("tree"),
      "n_manifest_files": len(h.get("files") or {})}, "problems": [], "tasks": {}}
  probs = out["problems"]
  files = h.get("files") or {}
  re_digest = tree_from_manifest_files(files) if files else None
  out["manifest"]["tree_from_files"] = re_digest
  if re_digest and re_digest != h.get("tree"):
    probs.append("manifest.harness.tree != sha256(manifest.harness.files)")
  if h.get("model_api") != a.model:
    probs.append(f"model_api {h.get('model_api')} != {a.model}")
  if h.get("dirty") is not False:
    probs.append(f"dirty={h.get('dirty')} (want False)")
  if a.repo and h.get("commit"):
    gt = git_tree(a.repo, h["commit"])
    out["manifest"]["tree_from_git"] = gt
    if gt != h.get("tree"):
      probs.append(f"git tree {str(gt)[:16]} != manifest.tree {str(h.get('tree'))[:16]}")
  if a.head and h.get("commit") and not str(h["commit"]).startswith(a.head):
    probs.append(f"commit {h.get('commit')[:12]} != expected head {a.head}")

  tasks = man.get("tasks") or {}
  if a.expect_tasks and len(tasks) != a.expect_tasks:
    probs.append(f"manifest tasks {len(tasks)} != expect {a.expect_tasks}")

  # locate logs: **/agent/lex-ple-harness.txt  (job dir = <task>__<suffix>)
  log_paths = []
  for root, _dirs, names in os.walk(b):
    if "lex-ple-harness.txt" in names and os.path.basename(root) == "agent":
      log_paths.append(os.path.join(root, "lex-ple-harness.txt"))

  def find_job(tid: str):
    # exact `<task>__<suffix>` first (the common case), then the kit's
    # truncated slug (job dirs cap the task id at 30 chars, e.g.
    # `pre-application-capacity-respons__QJ2XqJ4` for
    # `pre-application-capacity-response`; run 50578222679).
    for exact in (True, False):
      for lp in log_paths:
        job = os.path.dirname(os.path.dirname(lp))  # <task>__xxx
        base = os.path.basename(job)
        if "__" not in base:
          continue
        slug = base.split("__", 1)[0]
        if (slug == tid) if exact else (len(slug) >= 12 and (tid.startswith(slug) or slug.startswith(tid))):
          return lp, job
    return None, None

  for tid in sorted(tasks):
    t = tasks[tid] or {}
    row: dict = {"reward": float(t.get("reward") or 0.0), "tree": t.get("tree"),
                 "run": t.get("run"), "trial": t.get("trial")}
    if t.get("tree") and h.get("tree") and t["tree"] != h["tree"]:
      row["stale"] = True
      probs.append(f"{tid}: manifest tree != harness.tree (stale entry from run {t.get('run')})")
    lp, job = find_job(tid)
    if not lp:
      row["verdict"] = "NO-LOG"
      probs.append(f"{tid}: agent log not found")
      out["tasks"][tid] = row
      continue
    log = open(lp, encoding="utf-8", errors="replace").read()
    verdict, info, reasons = (classify_plain(log) if a.nonv4 else classify(log))
    row["verdict"] = verdict
    row["reasons"] = reasons
    row["log"] = info
    row["n429"] = info["n429"]
    row["requests"] = info["requests"]
    row["429_frac"] = info["429_frac"]
    # grade
    gpath = os.path.join(job, "verifier", "grade.json")
    if os.path.isfile(gpath):
      try:
        g = json.load(open(gpath, encoding="utf-8"))
        grades = g.get("grades") or []
        row["grade"] = {"score": g.get("score"),
                        "weighted": g.get("weighted_points"),
                        "possible": g.get("possible_weighted_points"),
                        "judge_model": g.get("judge_model"),
                        "n_grades": len(grades),
                        "n_passed": sum(1 for x in grades if x.get("passed"))}
      except Exception as exc:  # noqa: BLE001
        row["grade"] = {"error": str(exc)}
    # cost from artifacts/<tid>/trajectory.json final_metrics
    tp = os.path.join(b, tid, "trajectory.json")
    if os.path.isfile(tp):
      try:
        fm = (json.load(open(tp, encoding="utf-8")) or {}).get("final_metrics") or {}
        p, o = int(fm.get("total_prompt_tokens") or 0), int(fm.get("total_completion_tokens") or 0)
        row["tokens"] = {"prompt": p, "cached": int(fm.get("total_cached_tokens") or 0),
                         "completion": o, "steps": int(fm.get("total_steps") or 0)}
        row["cost_usd"] = round(p * 3.0 / 1e6 + o * 15.0 / 1e6, 2)
      except Exception as exc:  # noqa: BLE001
        row["tokens"] = {"error": str(exc)}
    if verdict == "INVALID":
      probs.append(f"{tid}: INVALID — {'; '.join(reasons)}")
    out["tasks"][tid] = row

  # results.json (optional)
  for root, _dirs, names in os.walk(b):
    if "results.json" in names:
      try:
        rj = json.load(open(os.path.join(root, "results.json"), encoding="utf-8"))
        out["results"] = {k: rj.get(k) for k in ("score", "complete", "unmeasured",
                                                  "judge_model", "tasks_revision", "date")}
      except Exception:  # noqa: BLE001
        pass
      break

  ok = not probs
  out["verdict"] = "PASS" if ok else "FAIL"
  if a.json:
    print(json.dumps(out, ensure_ascii=False, indent=1))
  else:
    mm = out["manifest"]
    print(f"== accept_run: {b}")
    print(f"   created={mm['created']} model_api={mm['model_api']} commit={str(mm['commit'])[:12]}"
          f" dirty={mm['dirty']} tree={str(mm['tree'])[:16]} files={mm['n_manifest_files']}")
    print(f"   tree(re-digest from manifest.files)={str(mm.get('tree_from_files'))[:16]}"
          + (f" | tree(git ls-tree {str(mm['commit'])[:12]})={str(mm.get('tree_from_git'))[:16]}"
             if mm.get("tree_from_git") else ""))
    if out.get("results"):
      print(f"   results.json: {out['results']}")
    for tid, r in out["tasks"].items():
      lg = r.get("log") or {}
      print(f"\n   {tid}: reward={r['reward']:.6f} verdict={r['verdict']}"
            + (" STALE" if r.get("stale") else ""))
      if lg:
        print(f"     429 {r.get('n429')}/{r.get('requests')}={r.get('429_frac')} | aux n={lg.get('aux_n')}"
              f" retries={lg.get('aux_retries')} reasoning={lg.get('aux_reasoning')} effort={lg.get('aux_effort')}")
        print(f"     ledger={lg.get('ledger')} da_ok(gate)={lg.get('da_ok')} da_fail(gate)={lg.get('da_fail')}"
              f" | convergence-log-only: ok={lg.get('da_ok_logonly')} fail={lg.get('da_fail_logonly')}"
              f" | budget_deferred={lg.get('budget_deferred')}"
              f" memo={lg.get('memo')} audit_rounds={lg.get('audit_rounds')}")
        print(f"     convergence={lg.get('convergence')} hc_pass={lg.get('hc_pass')} hc_fail={lg.get('hc_fail')}"
              f" hc_verdict={lg.get('hc_verdict')} hc_conv_logged={lg.get('hc_conv_logged')}"
              f" hc_exhausted={lg.get('hc_exhausted')} hc_warn_only={lg.get('hc_warn_only')}"
              f" hc_gate_ran={lg.get('hc_gate_ran')}"
              f" audit_skip_conv={lg.get('audit_skipped_conv')} audit_skip_time={lg.get('audit_skipped_time')}"
              f" audit_skip_notext={lg.get('audit_skipped_notext')}"
              f" audit_no_grounded={lg.get('audit_no_grounded')} audit_reqs_dropped={lg.get('audit_reqs_dropped')}")
      if r.get("grade"):
        print(f"     grade={r['grade']}")
      if r.get("tokens") and "prompt" in r["tokens"]:
        tk = r["tokens"]
        print(f"     steps={tk['steps']} prompt={tk['prompt']:,} cached={tk['cached']:,}"
              f" completion={tk['completion']:,} cost=${r.get('cost_usd')}")
      if r.get("reasons"):
        print(f"     reasons: {r['reasons']}")
    print(f"\n== verdict: {out['verdict']}")
    for p in probs:
      print(f"   ! {p}")
  return 0 if ok else 1


if __name__ == "__main__":
  sys.exit(main(sys.argv))