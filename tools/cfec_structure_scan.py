#!/usr/bin/env python3
"""Structure guard for the P2-01 CFEC code (model-independent, no task hacks).

Scans `cfec.py` and the CFEC-wired regions of `serve.py` for:
  * task names from the local criteria breakdown (hard-coded task switching),
  * grader/judge/reward secrets or hidden API keys,
  * network/API client imports or external endpoint URLs,
  * task-id/task-name conditionals or fixed answer/output tables.

Prints a JSON report and exits non-zero on any hit.
"""
import argparse
import csv
import json
import os
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_FILES = [str(ROOT / "cfec.py"), str(ROOT / "cfec_evidence.py"),
                 str(ROOT / "cfec_budget.py")]
DEFAULT_SERVE = str(ROOT / "serve.py")
TASK_CSV = ROOT / "analysis" / "criteria_breakdown.csv"

SECRET_PATTERNS = [
    (r"\bJUDGE_[A-Z0-9_]*\b", "judge_env"),
    (r"\bGRADER_[A-Z0-9_]*\b", "grader_env"),
    (r"\bREWARD_[A-Z0-9_]*\b", "reward_env"),
    (r"\b[A-Z0-9_]*(?:API_KEY|SECRET_KEY|ACCESS_TOKEN|AUTH_TOKEN)\b", "secret_env"),
    (r"\b(?:OPENAI|ANTHROPIC|GEMINI|GOOGLE|AZURE|DEEPSEEK|MOONSHOT|SILICONFLOW)_[A-Z0-9_]*\b", "provider_env"),
    (r"(?<![A-Za-z0-9])sk-[A-Za-z0-9_\-]{16,}", "api_key_literal"),
]
# P2-06: documented host-grader *failure codes* (not secrets or env vars).
# `cfec.grader_provenance` emits these literals in its report; only these
# exact strings are exempt so a renamed/undeclared grader env var is still
# caught by the `grader_env` rule.
GRADER_CODE_ALLOWLIST = {
    "GRADER_SCRIPT_EXEC_FAILED",
    "GRADER_MODEL_IFC_MISSING",
    "GRADER_MODEL_IFC_INVALID",
}
NETWORK_PATTERNS = [
    (r"^\s*(?:import|from)\s+(?:requests|httpx|aiohttp|urllib\.request|http\.client|socket|openai|anthropic)\b", "network_import"),
    (r"https?://", "external_url"),
    (r"\b(?:curl|wget)\s+https?://", "network_cli"),
    (r"\bsubprocess\.(?:run|Popen|call|check_output)\b", "subprocess"),
    (r"\bos\.system\s*\(", "os_system"),
]
HARDCODE_PATTERNS = [
    (r"\b(?:task_id|task_name|task_slug)\s*(?:==|!=|\.startswith|\.endswith| in )", "task_identity_branch"),
    (r"\bif\s+[^\n]*(?:task|instruction)\s*(?:==|!=|\.startswith|\.endswith| in )\s*['\"]", "task_instruction_branch"),
    (r"\b(?:FIXED_OUTPUT|ANSWER_TABLE|HARDCODED_ANSWERS|TASK_OUTPUT_TABLE)\b", "fixed_output_table"),
    (r"\b(?:les-mesh-resolution|solar-witness-test-package|rocket-payload-capacity|MASKED_TASK)\b", "known_task_literal"),
]


def load_task_names(csv_path=TASK_CSV):
    names = set()
    try:
        with open(csv_path, newline="", encoding="utf-8", errors="ignore") as fh:
            rd = csv.DictReader(fh)
            for row in rd:
                t = (row.get("task") or "").strip()
                if len(t) >= 6:
                    names.add(t)
    except OSError:
        pass
    return sorted(names)


def _line_of(text, pos):
    return text.count("\n", 0, pos) + 1


def scan_text(text, task_names=None, label="<text>"):
    """Return hit dicts for one source string."""
    hits = []
    task_names = task_names or []
    candidates = [
        (SECRET_PATTERNS, "secret_or_env"),
        (NETWORK_PATTERNS, "network_or_api"),
        (HARDCODE_PATTERNS, "hardcoded_task_or_output"),
    ]
    ns_whitelist = (
        "http://schemas.openxmlformats.org/",
        "http://www.w3.org/",
        "http://purl.org/",
        "http://ns.adobe.com/",
        "http://www.w3.org/2001/XMLSchema-instance",
    )
    for pats, group in candidates:
        for pat, rule in pats:
            for m in re.finditer(pat, text, re.I if group == "secret_or_env" else 0):
                if rule == "grader_env" and m.group(0).upper() in GRADER_CODE_ALLOWLIST:
                    continue
                if rule == "external_url":
                    tail = text[m.start():m.start() + 120].lower()
                    if any(tail.startswith(w) for w in ns_whitelist):
                        continue
                ln = _line_of(text, m.start())
                excerpt = text.splitlines()[ln - 1].strip()[:160]
                hits.append({"file": label, "line": ln, "group": group,
                             "rule": rule, "excerpt": excerpt})
    lower = text.lower()
    for name in task_names:
        if len(name) < 6:
            continue
        idx = lower.find(name.lower())
        if idx >= 0:
            ln = _line_of(text, idx)
            excerpt = text.splitlines()[ln - 1].strip()[:160]
            hits.append({"file": label, "line": ln, "group": "hardcoded_task_or_output",
                         "rule": "task_name_literal", "excerpt": excerpt})
    return hits


def extract_cfec_regions(serve_path):
    """Scope scan to the CFEC constants/import and `cfec_*` methods."""
    p = Path(serve_path)
    if not p.exists():
        return ""
    lines = p.read_text(encoding="utf-8", errors="ignore").splitlines()
    out = []
    for i, ln in enumerate(lines):
        if re.search(r"\bCFEC\b|\bcfec\b|BIT_CFEC", ln):
            out.append(ln)
    # capture full bodies of methods whose def mentions cfec
    i = 0
    while i < len(lines):
        if re.match(r"^\s*(?:async\s+)?def\s+cfec_", lines[i]):
            j = i + 1
            while j < len(lines) and not re.match(r"^\s*(?:async\s+)?def\s+", lines[j]):
                j += 1
            out.extend(lines[i:j])
            i = j
        else:
            i += 1
    return "\n".join(out)


def scan_files(files=None, serve_path=DEFAULT_SERVE, task_names=None):
    files = list(files or DEFAULT_FILES)
    task_names = load_task_names() if task_names is None else list(task_names)
    hits = []
    scanned = []
    for f in files:
        p = Path(f)
        if not p.exists():
            hits.append({"file": str(p), "line": 0, "group": "scan",
                         "rule": "missing_file", "excerpt": ""})
            continue
        txt = p.read_text(encoding="utf-8", errors="ignore")
        scanned.append({"file": str(p), "lines": len(txt.splitlines())})
        hits.extend(scan_text(txt, task_names, str(p)))
    if serve_path:
        region = extract_cfec_regions(serve_path)
        if region:
            scanned.append({"file": str(serve_path) + "#cfec-region",
                            "lines": len(region.splitlines())})
            hits.extend(scan_text(region, task_names, str(serve_path)))
    # de-duplicate (file, line, rule)
    seen = set()
    uniq = []
    for h in hits:
        k = (h["file"], h["line"], h["rule"])
        if k not in seen:
            seen.add(k)
            uniq.append(h)
    return {
        "schema_version": "cfec-structure-scan/1",
        "ok": not uniq,
        "hits": uniq,
        "scanned": scanned,
        "task_names_checked": len(task_names),
        "checks": ["task_names", "secrets", "network_api", "hardcoded_task_or_output"],
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--file", action="append", dest="files")
    ap.add_argument("--serve", default=DEFAULT_SERVE)
    ap.add_argument("--task-csv", default=str(TASK_CSV))
    args = ap.parse_args(argv)
    names = load_task_names(args.task_csv)
    rep = scan_files(args.files or DEFAULT_FILES, args.serve, names)
    print(json.dumps(rep, ensure_ascii=False, indent=2))
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
