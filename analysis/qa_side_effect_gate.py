#!/usr/bin/env python3
"""M7 app side-effect gate: executable reference implementation (QA analysis).

This file is a *reference prototype* for auditing tasks whose prompt asks for
side effects in connected apps (OpenProject case tracking, Nextcloud document
store, ...).  It is deliberately standalone (stdlib only) and lives under
``analysis/``; it is NOT wired into ``serve.py`` by this branch.

What it checks
--------------
1. The prompt asks for one or more app side effects (work item, journal note,
   case closure, document-store filing).
2. At audit time it reads the real app-state snapshot, not the model's own
   report:
     * OpenProject: PG COPY blocks in ``.apps_data/openproject/openproject_dump.sql``
     * Nextcloud: ``.apps_data/nextcloud_browser/files`` (+ optional sqlite db)
3. It compares against a baseline snapshot taken before the agent started.
4. It flags final-message claims that contradict app state, including the
   classic mistake of calling a local ``/filesystem/...`` copy "filed in the
   document store".

Usage
-----
    # once, before the agent starts:
    python3 analysis/qa_side_effect_gate.py --data-dir <snapshot> \
        --write-baseline /tmp/app_baseline.json

    # at audit / finish:
    python3 analysis/qa_side_effect_gate.py \
        --data-dir <snapshot> --baseline /tmp/app_baseline.json \
        --prompt-file /tmp/prompt.txt --final-text-file /tmp/final.md \
        --workdir /filesystem --folder-chain DER_Program/Commissioning/Municipal \
        --trajectory /tmp/trajectory.json

Exit code 0 = pass, 1 = gate fail, 2 = usage/config error.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sqlite3
import sys
import zipfile
from pathlib import Path
from typing import Any

# ---------------------------------------------------------------------------
# Intent detection (prompt -> required side-effect kinds)
# ---------------------------------------------------------------------------

INTENT_PATTERNS: list[tuple[str, re.Pattern[str], str]] = [
    (
        "create_scheduling_items",
        re.compile(
            r"\b(?:log|create|open|add|enter|record)\b[^.;]{0,140}"
            r"\b(?:scheduling items?|work packages?|tasks?|tickets?)\b"
            r"[^.;]{0,120}\b(?:case tracking|case|project)\b",
            re.I,
        ),
        "log/create scheduling item(s) in case tracking",
    ),
    (
        "record_journal_note",
        re.compile(
            r"\b(?:record|log|note|enter)\b[^.;]{0,120}"
            r"\b(?:determination|finding|decision|result)\b"
            r"[^.;]{0,80}\b(?:on|against|in|to)\b[^.;]{0,40}\bcase\b",
            re.I,
        ),
        "record determination/note on the case",
    ),
    (
        "close_case",
        re.compile(r"\bclose\b[^.;]{0,40}\bcase\b", re.I),
        "close the case",
    ),
    (
        "file_document_store",
        re.compile(
            r"\b(?:file|filed|place|placed|save|saved|upload|uploaded|store|stored)\b"
            r"[^.;]{0,180}\b(?:document store|folder|nextcloud|share|drive)\b",
            re.I,
        ),
        "file deliverable in the document store folder",
    ),
]

# Claim phrases a final message may use to assert a side effect happened.
CLAIM_PATTERNS: dict[str, re.Pattern[str]] = {
    "create_scheduling_items": re.compile(
        r"\b(?:scheduling items?|work packages?)\b[^.\n]{0,60}"
        r"\b(?:logged|created|opened|entered|added|recorded)\b"
        r"|\b(?:logged|created|opened|entered|added|recorded)\b[^.\n]{0,60}"
        r"\b(?:scheduling items?|work packages?)\b",
        re.I,
    ),
    "record_journal_note": re.compile(
        r"\b(?:recorded|logged|entered)\b[^.\n]{0,80}"
        r"\b(?:determination|note|entry|entries)\b[^.\n]{0,30}\bcase\b"
        r"|\b(?:determination|note|entry|entries)\b[^.\n]{0,60}"
        r"\b(?:recorded|logged|entered)\b[^.\n]{0,30}\bcase\b"
        r"|\bcase tracking record entries?\b",
        re.I,
    ),
    "close_case": re.compile(r"\bcase\b[^.\n]{0,30}\b(?:closed|is closed|closed out)\b", re.I),
    "file_document_store": re.compile(
        r"\b(?:filed|stored|uploaded|placed)\b[^.\n]{0,120}"
        r"\b(?:document store|commissioning folder|folder)\b",
        re.I,
    ),
}


def detect_intents(prompt: str) -> list[dict[str, Any]]:
    """Return required app side-effect intents with the exact prompt quote."""
    found: list[dict[str, Any]] = []
    for kind, pat, label in INTENT_PATTERNS:
        m = pat.search(prompt)
        if not m:
            continue
        # keep sentence-ish quote, trimmed
        a = max(0, m.start())
        b = min(len(prompt), m.end())
        while a > 0 and prompt[a - 1] not in ".!?\n" and m.start() - a < 120:
            a -= 1
        while b < len(prompt) and prompt[b] not in ".!?\n" and b - m.end() < 120:
            b += 1
        found.append(
            {
                "kind": kind,
                "label": label,
                "quote": prompt[a:b].strip(),
            }
        )
    return found


# ---------------------------------------------------------------------------
# OpenProject PG dump parsing (same COPY-block convention as the verifiers)
# ---------------------------------------------------------------------------

def copy_block(text: str, table: str) -> list[dict[str, str | None]] | None:
    head = f"COPY public.{table} ("
    i = text.find(head)
    if i < 0:
        return None
    j = text.index(")", i)
    cols = [c.strip().strip('"') for c in text[i + len(head):j].split(",")]
    k = text.index("\n", j) + 1
    if text.startswith("\\.", k):
        return []  # empty table: header newline followed directly by \.
    end = text.index("\n\\.", k)
    lines: list[str] = []
    for line in text[k:end].split("\n"):
        # a multi-line journal note continues the previous record
        if lines and line.count("\t") < len(cols) - 1:
            lines[-1] = lines[-1] + "\n" + line
        else:
            lines.append(line)
    rows: list[dict[str, str | None]] = []
    for line in lines:
        vals: list[str | None] = []
        for v in line.split("\t"):
            if v == "\\N":
                vals.append(None)
            else:
                vals.append(
                    v.replace("\\n", "\n")
                    .replace("\\t", "\t")
                    .replace("\\r", "\r")
                    .replace("\\\\", "\\")
                )
        rows.append(dict(zip(cols, vals)))
    return rows


def locate_data_dir(root: Path) -> Path:
    """Find the directory that contains openproject/ and nextcloud_browser/."""
    candidates = [
        root,
        root / ".apps_data",
        root / "app" / "tools" / ".apps_data",
        root / "files" / "app" / "tools" / ".apps_data",
    ]
    for c in candidates:
        if (c / "openproject" / "openproject_dump.sql").exists():
            return c
    raise FileNotFoundError(
        "cannot locate .apps_data with openproject/openproject_dump.sql under %s" % root
    )


def load_openproject(data_dir: Path) -> dict[str, list[dict[str, str | None]]]:
    dump = data_dir / "openproject" / "openproject_dump.sql"
    text = dump.read_text(encoding="utf-8", errors="replace")
    out: dict[str, list[dict[str, str | None]]] = {}
    for table in ("work_packages", "statuses", "journals", "relations"):
        rows = copy_block(text, table)
        if rows is None:
            raise ValueError(f"no COPY block for {table} in {dump}")
        out[table] = rows
    return out


def nextcloud_files(data_dir: Path) -> list[str]:
    """Relative paths under the Nextcloud files tree (after ``files/``)."""
    base = data_dir / "nextcloud_browser" / "files"
    if not base.exists():
        return []
    result = []
    for p in sorted(base.rglob("*")):
        if p.is_file():
            result.append(str(p.relative_to(base)))
    return result


# ---------------------------------------------------------------------------
# Baseline snapshot
# ---------------------------------------------------------------------------

def snapshot_state(data_dir: Path) -> dict[str, Any]:
    op = load_openproject(data_dir)
    wps = op["work_packages"]
    journals = op["journals"]
    return {
        "openproject": {
            "work_package_ids": sorted(str(r.get("id")) for r in wps),
            "journal_ids": sorted(str(r.get("id")) for r in journals),
            "work_packages": [
                {
                    "id": str(r.get("id")),
                    "subject": r.get("subject") or "",
                    "status_id": str(r.get("status_id") or ""),
                }
                for r in wps
            ],
            "statuses": [
                {"id": str(r.get("id")), "name": r.get("name") or ""}
                for r in op["statuses"]
            ],
        },
        "nextcloud": {"files": nextcloud_files(data_dir)},
    }


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

STOPWORDS = {
    "the", "a", "an", "to", "of", "for", "and", "or", "in", "on", "at", "by",
    "with", "as", "is", "are", "be", "that", "this", "it", "its", "each",
    "from", "into", "once", "has", "have", "had", "will", "shall", "must",
    "return", "your", "work", "one", "way", "other", "made", "who", "what",
    "which", "then", "than", "not", "no", "but", "if", "so", "up", "out",
}


def tokens(text: str) -> set[str]:
    raw = re.findall(r"[a-z0-9]+", (text or "").lower())
    return {t for t in raw if len(t) >= 3 and t not in STOPWORDS}


def resolve_case(
    prompt: str,
    current_wps: list[dict[str, str | None]],
    baseline_wps: list[dict[str, Any]],
) -> dict[str, str | None] | None:
    """Pick the case work package whose subject best matches the prompt."""
    pt = tokens(prompt)
    pool: list[dict[str, Any]] = list(baseline_wps) or [
        {"id": r.get("id"), "subject": r.get("subject") or "", "status_id": r.get("status_id")}
        for r in current_wps
    ]
    scored = []
    for r in pool:
        st = tokens(r.get("subject") or "")
        scored.append((len(pt & st), str(r.get("id")), r))
    scored.sort(key=lambda x: (-x[0], x[1]))
    if not scored or scored[0][0] < 2:
        return None
    best_id = scored[0][1]
    for r in current_wps:
        if str(r.get("id")) == best_id:
            return r
    return None


def is_docx_bytes(body: bytes) -> bool:
    try:
        with zipfile.ZipFile(__import__("io").BytesIO(body)) as z:
            return "word/document.xml" in z.namelist()
    except Exception:
        return False


def find_delivered(workdir: Path, name: str) -> tuple[Path | None, list[Path]]:
    """First valid delivered copy (output/ preferred), plus all same-name paths."""
    found: list[Path] = []
    if workdir.exists():
        for p in sorted(workdir.rglob(name)):
            if p.is_file():
                found.append(p)

    def rank(p: Path) -> tuple[int, str]:
        parts = p.relative_to(workdir).parts if workdir in p.parents else p.parts
        s = "/".join(parts)
        if s.startswith("output/"):
            return (0, s)
        if len(parts) == 1:
            return (1, s)
        return (2, s)

    ordered = sorted(found, key=rank)
    for p in ordered:
        try:
            if is_docx_bytes(p.read_bytes()):
                return p, found
        except Exception:
            continue
    return None, found


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def trajectory_stats(path: Path | None) -> dict[str, Any]:
    """Best-effort count of app-mutating tool calls from an ATIF trajectory."""
    out = {"present": False, "tool_calls": {}, "app_mutating_calls": 0, "http_tools_call": 0}
    if not path or not path.exists():
        return out
    out["present"] = True
    raw = path.read_text(encoding="utf-8", errors="replace")
    counts: dict[str, int] = {}
    for m in re.finditer(r"'function_name':\s*'([^']+)'|\"function_name\":\s*\"([^\"]+)\"", raw):
        name = m.group(1) or m.group(2)
        counts[name] = counts.get(name, 0) + 1
    out["tool_calls"] = counts
    # HTTP JSON-RPC tools/call (the raw MCP bridge); methods live in the
    # arguments of steps, so search only the trajectory text for quoted method
    out["http_tools_call"] = len(
        re.findall(r'["\']method["\']\s*:\s*["\']tools/call["\']', raw)
    )
    app = 0
    for name, n in counts.items():
        low = name.lower()
        if name in {"http", "read_file", "write_file", "exec", "bash", "mcp_find"}:
            continue
        if low.startswith("mcp_call") or "__" in name or "openproject" in low or "nextcloud" in low:
            app += n
    # mcp_call count separately (it is the catalog dispatcher, may mutate)
    out["app_mutating_calls"] = app + counts.get("mcp_call", 0)
    return out


# ---------------------------------------------------------------------------
# Gate
# ---------------------------------------------------------------------------

def evaluate(
    prompt: str,
    final_text: str,
    data_dir: Path,
    baseline: dict[str, Any],
    workdir: Path,
    folder_chain: str,
    case_id: str | None = None,
    trajectory: Path | None = None,
    package_name: str = "Municipal_Witness_Test_Package.docx",
) -> dict[str, Any]:
    intents = detect_intents(prompt)
    op = load_openproject(data_dir)
    wps = op["work_packages"]
    status_by_id = {str(r.get("id")): (r.get("name") or "") for r in op["statuses"]}

    base_wp_ids = set(baseline.get("openproject", {}).get("work_package_ids", []))
    base_journal_ids = set(baseline.get("openproject", {}).get("journal_ids", []))
    base_wps = baseline.get("openproject", {}).get("work_packages", [])
    base_nc = set(baseline.get("nextcloud", {}).get("files", []))

    target = None
    if case_id:
        target = next((r for r in wps if str(r.get("id")) == case_id), None)
    if target is None:
        target = resolve_case(prompt, wps, base_wps)
    target_id = str(target.get("id")) if target else None
    target_status_id = str(target.get("status_id")) if target else None
    target_status_name = status_by_id.get(target_status_id or "", "")

    defects: list[dict[str, str]] = []
    checks: list[dict[str, Any]] = []

    def add_defect(code: str, detail: str) -> None:
        defects.append({"code": code, "detail": detail})

    intent_kinds = {i["kind"] for i in intents}

    # 1) case closed --------------------------------------------------------
    if "close_case" in intent_kinds:
        closed = bool(target) and target_status_name.strip().lower() == "closed"
        checks.append(
            {
                "kind": "close_case",
                "ok": closed,
                "detail": f"case={target_id} status={target_status_name or target_status_id!r}",
            }
        )
        if not closed:
            add_defect(
                "case_not_closed",
                f"case {target_id} is still {target_status_name!r} (status_id={target_status_id}); "
                "expected Closed",
            )

    # 2) scheduling items ---------------------------------------------------
    new_wps = [r for r in wps if str(r.get("id")) not in base_wp_ids]
    tied_new = []
    for r in new_wps:
        tied = str(r.get("parent_id") or "") == str(target_id)
        if not tied:
            for rel in op["relations"]:
                a, b = str(rel.get("from_id") or ""), str(rel.get("to_id") or "")
                if (a == str(target_id) and b == str(r.get("id"))) or (
                    b == str(target_id) and a == str(r.get("id"))
                ):
                    tied = True
                    break
        if tied:
            tied_new.append(r)
    if "create_scheduling_items" in intent_kinds:
        ok = len(tied_new) >= 1
        checks.append(
            {
                "kind": "create_scheduling_items",
                "ok": ok,
                "detail": f"new_work_packages={len(new_wps)} tied_to_case_{target_id}={len(tied_new)}",
            }
        )
        if not ok:
            add_defect(
                "no_scheduling_items",
                f"no new work package tied to case {target_id} "
                f"(new work_packages in DB: {len(new_wps)})",
            )

    # 3) journal note -------------------------------------------------------
    new_journals = [r for r in op["journals"] if str(r.get("id")) not in base_journal_ids]
    case_notes = [
        r
        for r in new_journals
        if str(r.get("journable_type")).lower() == "workpackage"
        and str(r.get("journable_id")) == str(target_id)
        and (r.get("notes") or "").strip()
    ]
    if "record_journal_note" in intent_kinds:
        ok = len(case_notes) >= 1
        checks.append(
            {
                "kind": "record_journal_note",
                "ok": ok,
                "detail": f"new journal notes on case {target_id}={len(case_notes)}",
            }
        )
        if not ok:
            add_defect(
                "no_journal_note",
                f"no new non-empty journal note on work package {target_id}",
            )

    # 4) document-store filing ---------------------------------------------
    nc_files = nextcloud_files(data_dir)
    new_nc = [f for f in nc_files if f not in base_nc]
    chain = folder_chain.strip("/")
    exact_rel = f"{chain}/{package_name}"
    delivered, same_name = find_delivered(workdir, package_name)
    filed_exact = exact_rel if exact_rel in nc_files else None
    filed_any = [f for f in nc_files if f.rsplit("/", 1)[-1] == package_name]

    file_check: dict[str, Any] = {
        "kind": "file_document_store",
        "expected_store_path": exact_rel,
        "filed_exact": filed_exact,
        "filed_anywhere_in_store": filed_any,
        "new_store_files": new_nc,
        "delivered_path": str(delivered) if delivered else None,
        "local_same_name_paths": [str(p) for p in same_name],
    }
    if delivered:
        file_check["delivered_bytes"] = delivered.stat().st_size
        file_check["delivered_sha256"] = sha256(delivered)
    if "file_document_store" in intent_kinds:
        ok = False
        if filed_exact and delivered:
            filed_path = data_dir / "nextcloud_browser" / "files" / filed_exact
            try:
                ok = (
                    filed_path.exists()
                    and filed_path.read_bytes() == delivered.read_bytes()
                    and is_docx_bytes(filed_path.read_bytes())
                )
                file_check["filed_matches_delivered_bytes"] = ok
                if not ok:
                    add_defect(
                        "filed_bytes_mismatch",
                        f"{filed_exact} exists but bytes differ from delivered {delivered}",
                    )
            except Exception as exc:  # noqa: BLE001
                file_check["filed_read_error"] = repr(exc)
        if not filed_exact:
            add_defect(
                "document_store_not_filed",
                f"no {package_name} under files/{chain} in the document store; "
                f"local same-name copies: {[str(p) for p in same_name] or 'none'}",
            )
        file_check["ok"] = ok
        file_check["detail"] = (
            f"filed_in_store={filed_exact!r} delivered={delivered} "
            f"store_files={filed_any or []}"
        )
        checks.append(file_check)

    # 5) final-message claims vs state -------------------------------------
    for kind, pat in CLAIM_PATTERNS.items():
        if kind not in intent_kinds:
            continue
        m = pat.search(final_text or "")
        if not m:
            continue
        matched = {
            "close_case": checks and next((c for c in checks if c["kind"] == "close_case"), {}).get("ok"),
            "create_scheduling_items": next((c for c in checks if c["kind"] == "create_scheduling_items"), {}).get("ok"),
            "record_journal_note": next((c for c in checks if c["kind"] == "record_journal_note"), {}).get("ok"),
            "file_document_store": file_check.get("ok"),
        }[kind]
        if matched is False:
            add_defect(
                "claim_unbacked:" + kind,
                "final text claims completion (%r) but app state fails the check"
                % (m.group(0)[:120],),
            )

    # 6) filesystem path falsely described as document store ----------------
    if re.search(r"document store[^.\n]{0,80}/filesystem/", final_text or "", re.I) or re.search(
        r"/filesystem/[^.\n]{0,120}\bdocument store\b", final_text or "", re.I
    ):
        add_defect(
            "filesystem_is_not_store",
            "final text describes a /filesystem/... path as the document store",
        )

    traj = trajectory_stats(trajectory)
    if intents and traj["present"] and traj["app_mutating_calls"] == 0 and traj["http_tools_call"] == 0:
        checks.append(
            {
                "kind": "trajectory_mutation_evidence",
                "ok": False,
                "detail": "zero app-mutating tool calls (only filesystem/http handshake tools)",
            }
        )

    return {
        "passed": not defects,
        "intents": intents,
        "target_case": {
            "id": target_id,
            "subject": (target or {}).get("subject"),
            "status_id": target_status_id,
            "status_name": target_status_name,
        },
        "checks": checks,
        "trajectory": traj,
        "defects": defects,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="M7 app side-effect gate (reference)")
    ap.add_argument("--data-dir", required=True, help="snapshot root containing .apps_data/")
    ap.add_argument("--workdir", default="/filesystem", help="delivered filesystem tree")
    ap.add_argument("--prompt-file", help="task prompt text")
    ap.add_argument("--final-text-file", help="final message text")
    ap.add_argument("--baseline", help="baseline JSON written before the agent started")
    ap.add_argument("--write-baseline", help="write baseline JSON from current snapshot and exit")
    ap.add_argument("--folder-chain", default="DER_Program/Commissioning/Municipal")
    ap.add_argument("--package-name", default="Municipal_Witness_Test_Package.docx")
    ap.add_argument("--case-id", default=None)
    ap.add_argument("--trajectory", default=None)
    ap.add_argument("--json", action="store_true", help="print full JSON result")
    args = ap.parse_args(argv)

    data_dir = locate_data_dir(Path(args.data_dir))
    if args.write_baseline:
        snap = snapshot_state(data_dir)
        Path(args.write_baseline).write_text(
            json.dumps(snap, ensure_ascii=False, indent=2), encoding="utf-8"
        )
        print(f"wrote baseline {args.write_baseline} ({len(snap['openproject']['work_package_ids'])} work_packages)")
        return 0

    if not args.prompt_file or not args.final_text_file or not args.baseline:
        ap.error("--prompt-file, --final-text-file and --baseline are required unless --write-baseline")

    prompt = Path(args.prompt_file).read_text(encoding="utf-8", errors="replace")
    final_text = Path(args.final_text_file).read_text(encoding="utf-8", errors="replace")
    baseline = json.loads(Path(args.baseline).read_text(encoding="utf-8"))
    result = evaluate(
        prompt=prompt,
        final_text=final_text,
        data_dir=data_dir,
        baseline=baseline,
        workdir=Path(args.workdir),
        folder_chain=args.folder_chain,
        case_id=args.case_id,
        trajectory=Path(args.trajectory) if args.trajectory else None,
        package_name=args.package_name,
    )
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"gate: {'PASS' if result['passed'] else 'FAIL'}")
        print("intents:", ", ".join(i["kind"] for i in result["intents"]) or "none")
        tc = result["target_case"]
        print(f"target case: {tc['id']} status={tc['status_name']!r} subject={tc['subject']!r}")
        for c in result["checks"]:
            print(f"  check {c['kind']}: {'OK' if c.get('ok') else 'FAIL'} — {c.get('detail', '')}")
        for d in result["defects"]:
            print(f"  defect {d['code']}: {d['detail']}")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())