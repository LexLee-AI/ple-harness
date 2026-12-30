# -*- coding: utf-8 -*-
"""CFEC P2-01: Contract-First Evidence Compiler foundation.

This module is deliberately model-independent and task-name-independent.  It
compiles a task instruction (plus the existing deterministic contract parser's
output) into a structured DeliverableSpec, writes a minimal legal skeleton
early, and re-validates the *final* deliverables from a fresh snapshot.

No network calls, no model calls, no environment secrets, no task-name or
question-id branches and no fixed answer values live in this module.
"""
from __future__ import annotations

import csv
import hashlib
import html
import io
import json
import os
import posixpath
import re
import zipfile
from typing import Any, Callable

CFEC_SPEC_SCHEMA = "cfec-deliverable-spec/1"
CFEC_REVAL_SCHEMA = "cfec-revalidation/1"

_TEXT_EXTS = {".md", ".txt"}
_DOC_EXTS = {".docx"}
_TABLE_EXTS = {".xlsx", ".xlsm", ".csv"}
_JSON_EXTS = {".json"}
_DRAWING_EXTS = {".dxf"}
_IFC_EXTS = {".ifc"}
_PDF_EXTS = {".pdf"}
_SCRIPT_EXTS = {".py"}
_ALL_EXTS = (_TEXT_EXTS | _DOC_EXTS | _TABLE_EXTS | _JSON_EXTS
             | _DRAWING_EXTS | _IFC_EXTS | _PDF_EXTS | _SCRIPT_EXTS
             | {".zip"})

_SECTION_RE = re.compile(
    r"\b(?:section|heading)\s+(?:titled|called|named|entitled|labeled|labelled)?\s*"
    r"[`\"\u201c\u2018']([^`\"\u201d\u2019'\n]{2,100})[`\"\u201d\u2019']",
    re.I,
)
_FIELD_RE = re.compile(
    r"\b(?:field|key|property|column)\s+(?:named|called|titled|labelled|labeled)?\s*"
    r"[`\"\u201c]([A-Za-z_][A-Za-z0-9_.\-]{0,60})[`\"\u201d]",
    re.I,
)
_SCHEMA_RE = re.compile(r"\bIFC\s?(2X3|4|4X1|4X3|4D1|4D2|5)\b", re.I)
_REQ_MODAL_RE = re.compile(
    r"\b(must|shall|should|required|exactly|at\s+least|at\s+most|no\s+more\s+than|"
    r"include|includes|including|contain|contains|provide|provides|state|states|"
    r"report|reports|use|uses|ensure|submit|save|write|create|deliver|locate|"
    r"specify|list|show|give|present|package|zip|name|titled)\b",
    re.I,
)
_HEADING_RE = re.compile(r"^\s{0,3}(#{1,6})\s+(.*?)\s*$")
_BULLET_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)]|[a-zA-Z][.)])\s+(.*)$")
# Signals that an instruction asks for a file/archive deliverable.  Used only
# to separate a genuine direct-answer task (`no_contract`) from a failed
# extraction (`failed`); ambiguous instructions fail closed as `failed`.
_DELIVERABLE_EXT_RE = re.compile(
    r"(?i)(?<![A-Za-z0-9])[\w./\-]+\.(?:docx|xlsx|xlsm|csv|json|ifc|dxf|pdf|txt|md|zip|py|html?|xml|ya?ml)\b"
)
_DELIVERABLE_WORD_RE = re.compile(
    r"(?i)\b(?:deliverable|deliverables|output\s+file|output\s+path|submission|"
    r"save\s+(?:to|as|the|it)|export|archive|zip|workbook|spreadsheet|"
    r"(?:write|create|generate|produce|make)\s+(?:a|an|the)?\s*(?:file|report|memo|document|workbook|spreadsheet|script)|"
    r"write\s+the\s+(?:results?|output|report|memo)\s+to)\b"
)
_DELIVERABLE_ZH_RE = re.compile(r"(交付物?|文件|保存|生成|输出|压缩包|归档|提交|工作簿|表格|报告)")


def _has_deliverable_signal(text: str, base: dict[str, Any],
                            deliverable_paths: list[str] | None) -> bool:
    """Return True when the instruction/base contract shows a deliverable ask."""
    if deliverable_paths:
        return True
    if base.get("files") or base.get("archive"):
        return True
    t = text or ""
    return bool(_DELIVERABLE_EXT_RE.search(t) or _DELIVERABLE_WORD_RE.search(t)
                or _DELIVERABLE_ZH_RE.search(t))


def _sha256_text(text: str) -> str:
    return hashlib.sha256((text or "").encode("utf-8", "replace")).hexdigest()


def _line_starts(text: str) -> list[int]:
    starts = [0]
    for m in re.finditer(r"\n", text):
        starts.append(m.end())
    return starts


def _locator(text: str, pos: int) -> str:
    if pos < 0:
        return "instruction"
    starts = _line_starts(text)
    lo, hi = 0, len(starts)
    while lo + 1 < hi:
        mid = (lo + hi) // 2
        if starts[mid] <= pos:
            lo = mid
        else:
            hi = mid
    return "instruction:L%d" % (lo + 1)


def _excerpt(text: str, pos: int, n: int = 220) -> str:
    if pos < 0:
        return ""
    a = max(0, pos)
    b = min(len(text), pos + n)
    return re.sub(r"\s+", " ", text[a:b]).strip()


def _find_quote(text: str, needle: str) -> tuple[str, str]:
    if not needle:
        return "", "instruction"
    m = re.search(re.escape(needle), text, re.I)
    if not m:
        return needle[:220], "instruction"
    return _excerpt(text, m.start(), min(220, len(needle) + 60)), _locator(text, m.start())


def _norm(s: Any) -> str:
    return re.sub(r"\s+", " ", str(s or "")).strip()


def _base(name: str) -> str:
    return posixpath.basename(str(name or "").replace("\\", "/"))


def _ext(name: str) -> str:
    return posixpath.splitext(str(name or ""))[1].lower()


def _slug(s: str) -> str:
    x = re.sub(r"[^A-Za-z0-9]+", "_", str(s or "")).strip("_").lower()
    return x or "item"


def _path_candidates(name: str, instruction: str, deliverable_paths: list[str] | None,
                     workdir: str = "") -> list[str]:
    out: list[str] = []
    base = _base(name)
    for p in deliverable_paths or []:
        p = str(p or "").strip()
        if not p:
            continue
        if _base(p).lower() == base.lower() and p not in out:
            out.append(p)
    # Explicit path token in the instruction, e.g. `output/model.ifc`,
    # `/filesystem/report.docx`, or bare `report.docx`.
    rx = re.compile(r"(?<![\w./-])((?:/|[A-Za-z0-9_.-]+/)*"
                    + re.escape(base) + r")(?![\w])", re.I)
    for m in rx.finditer(instruction or ""):
        tok = m.group(1).strip("`\"'.,;:()")
        if tok not in out:
            out.append(tok)
    # Prefer an explicit path that contains a directory segment.
    out.sort(key=lambda x: (0 if "/" in x else 1, 0 if x.startswith("/") else 1,
                            0 if x.startswith("output/") else 1, len(x), x))
    return out


def _resolve_spec_path(name: str, instruction: str, deliverable_paths: list[str] | None,
                       archive: str | None, workdir: str) -> tuple[str, str]:
    """Returns (path, resolution_note).

    `path` is repo/workdir-relative when possible, otherwise the exact
    instruction-named absolute path.  For an archive member the path is the
    loose output path while `container` carries the archive name separately.
    """
    base = _base(name)
    cands = _path_candidates(base, instruction, deliverable_paths, workdir)
    wd = (workdir or "").rstrip("/")
    for p in cands:
        if p.lower() == base.lower():
            continue
        if "://" in p or p.startswith("www."):
            continue
        if os.path.isabs(p):
            if wd and (p == wd or p.startswith(wd + "/")):
                return p[len(wd) + 1:].lstrip("/"), "from_workdir_path"
            return p, "absolute_path"
        return p.lstrip("./"), "instruction_path"
    if archive:
        return "output/" + base, "archive_member"
    return "output/" + base, "default_output_dir"


def _clean_anchor(s: str) -> str:
    s = re.sub(r"`|\*\*|__", "", str(s or ""))
    s = re.sub(r"\s+", " ", s).strip().strip(":;,. ")
    return s[:120]


def _extract_file_sections(instruction: str, filename: str) -> list[tuple[str, str]]:
    """Deterministic section/heading requirements tied to one file.

    Two conservative sources: (a) explicit prose "section/heading titled
    `X`"; (b) Markdown sub-headings nested under a heading whose text names
    this file (and before the next same-or-higher heading).  Global headings
    elsewhere in the instruction are never attached to a file.
    """
    text = instruction or ""
    out: list[tuple[str, str]] = []
    seen: set[str] = set()

    def add(raw: str, pos: int = -1) -> None:
        sec = _clean_anchor(raw)
        if len(sec) < 2 or len(sec) > 100:
            return
        k = _norm(sec).lower()
        if k in seen:
            return
        seen.add(k)
        out.append((sec, _excerpt(text, pos, 180) if pos >= 0 else sec))

    for m in _SECTION_RE.finditer(text):
        add(m.group(1), m.start())
    if filename:
        name_re = re.compile(re.escape(_base(filename)), re.I)
        lines = text.splitlines(True)
        offsets = []
        pos = 0
        for ln in lines:
            offsets.append(pos)
            pos += len(ln)
        for i, ln in enumerate(lines):
            hm = _HEADING_RE.match(ln)
            if not hm or not name_re.search(hm.group(2)):
                continue
            base_level = len(hm.group(1))
            j = i + 1
            while j < len(lines):
                sj = _HEADING_RE.match(lines[j])
                if sj:
                    lv = len(sj.group(1))
                    if lv <= base_level:
                        break
                    title = _clean_anchor(sj.group(2))
                    if title and not name_re.search(title):
                        add(title, offsets[j] + sj.start(2))
                j += 1
    return out[:40]


def _file_context(instruction: str, filename: str) -> list[tuple[int, int]]:
    """Character spans of lines/paragraphs that mention this file."""
    text = instruction or ""
    spans: list[tuple[int, int]] = []
    if not filename:
        return spans
    rx = re.compile(re.escape(_base(filename)), re.I)
    for line in text.splitlines(True):
        pass
    pos = 0
    lines = text.splitlines(True)
    for i, ln in enumerate(lines):
        if rx.search(ln):
            a = pos
            # include the following non-heading continuation lines until the
            # next file bullet/heading or blank line (bounded).
            j = i + 1
            b = pos + len(ln)
            while j < len(lines) and j < i + 6:
                nxt = lines[j]
                if not nxt.strip() or _HEADING_RE.match(nxt) or _BULLET_RE.match(nxt):
                    break
                b += len(nxt)
                j += 1
            spans.append((a, b))
        pos += len(ln)
    return spans


def _extract_file_fields(instruction: str, filename: str) -> list[tuple[str, str]]:
    text = instruction or ""
    out: list[tuple[str, str]] = []
    seen: set[str] = set()
    spans = _file_context(text, filename)
    if not spans:
        # A single JSON deliverable may state its fields in prose nearby;
        # keep generic quoted fields only when this file is named at all.
        spans = [(0, len(text))] if filename and filename.lower() in text.lower() else []
    for a, b in spans:
        seg = text[a:b]
        for m in _FIELD_RE.finditer(seg):
            fld = m.group(1).strip()
            if not fld or fld.lower() in seen:
                continue
            seen.add(fld.lower())
            out.append((fld, _excerpt(seg, m.start(), 160)))
    return out[:80]


def _fallback_sheets(instruction: str, filename: str) -> list[dict[str, Any]]:
    """Deterministic sheet/column extraction for prose sheet specs the base
    parser did not see (e.g. `Sheet X, columns a, b, c`)."""
    text = instruction or ""
    spans = _file_context(text, filename)
    if not spans:
        if filename and filename.lower() in text.lower():
            spans = [(0, len(text))]
        else:
            return []
    out: list[dict[str, Any]] = []
    seen: set[str] = set()

    def add(name: str, cols: list[str]) -> None:
        name = _clean_anchor(name)
        if not name or len(name) > 40:
            return
        cols = [part.strip() for c in cols for part in str(c).split(",")
                if part.strip() and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_ ]*", part.strip())]
        k = name.lower()
        if k in seen or not cols:
            return
        seen.add(k)
        out.append({"name": name, "key": _slug(name), "columns": cols,
                    "row_rule": "", "names_only": False})

    for a, b in spans:
        seg = text[a:b]
        # `Sheet X, columns `a, b, c``
        for m in re.finditer(r"Sheet\s+`([^`]{1,40})`[^.\n]{0,100}?columns?\s+"
                             r"((?:`[^`]{1,80}`)(?:\s*,\s*(?:and\s+)?`[^`]{1,80}`)*)",
                             seg, re.I):
            cols = re.findall(r"`([^`]+)`", m.group(2))
            add(m.group(1), cols)
        # Sheet X followed by a fenced column header line
        for m in re.finditer(r"Sheet\s+`([^`]{1,40})`[^`]{0,80}?```[^\n`]*?\s*([^`\n]{1,400}?)\s*```",
                             seg, re.S):
            cols = [c.strip() for c in m.group(2).split(",") if c.strip()]
            add(m.group(1), cols)
        # names-only list `Sheets `A`, `B`, ...``
        for m in re.finditer(r"\bSheets?\s+((?:`[A-Za-z][\w \-]{0,39}`(?:,\s*|\s+and\s+|\s+)?){2,})", seg):
            for nm in re.findall(r"`([A-Za-z][\w \-]{0,39})`", m.group(1)):
                if nm.lower() not in seen:
                    seen.add(nm.lower())
                    out.append({"name": nm.strip(), "key": _slug(nm), "columns": [],
                                "row_rule": "", "names_only": True})
    # dedupe preserving richer column entry
    by: dict[str, dict[str, Any]] = {}
    for s in out:
        k = s["name"].lower()
        if k not in by or (not by[k]["columns"] and s["columns"]):
            by[k] = s
    return list(by.values())[:40]


def _extract_requirements(instruction: str) -> list[dict[str, str]]:
    """Enumerates explicit requirement-like sentences with source locators.

    Deterministic and conservative: bullet/numbered items and modal sentences.
    Deduplicated by normalized text.  Never silently skips: every retained
    requirement keeps its quote + line locator; a hard cap is reflected in the
    compiler status (`errors`/`truncated`) rather than dropped silently.
    """
    text = instruction or ""
    items: list[dict[str, str]] = []
    seen: set[str] = set()

    def add(quote: str, pos: int) -> None:
        q = _norm(quote).strip(" -*\t")
        if len(q) < 12:
            return
        if q.startswith("#"):
            return
        key = q.lower()
        if key in seen:
            return
        seen.add(key)
        items.append({
            "quote": q[:600],
            "locator": _locator(text, pos),
        })

    pos = 0
    for line in text.splitlines(True):
        raw = line.rstrip("\n")
        m = _BULLET_RE.match(raw)
        body = m.group(1) if m else raw
        if m:
            # Bullets in deliverable/detail sections are obligations unless
            # they are purely file-name lines.
            if len(_norm(body)) >= 12:
                add(body, pos + (m.start(1) if m else 0))
        else:
            # Modal sentences split by sentence punctuation (keeps decimals).
            for sm in re.finditer(r"[^.!?\n]+(?:[.!?](?!\d)|$)", raw):
                sent = sm.group(0)
                if _REQ_MODAL_RE.search(sent) and len(_norm(sent)) >= 18:
                    add(sent, pos + sm.start())
        pos += len(line)
    return items


def _copy_sheets(sheets: Any) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for s in sheets or []:
        if not isinstance(s, dict):
            continue
        cols = [str(c).strip() for c in (s.get("columns") or [])
                if str(c).strip()]
        out.append({
            "name": str(s.get("name") or s.get("key") or "").strip(),
            "key": str(s.get("key") or "").strip(),
            "columns": cols,
            "row_rule": str(s.get("row_rule") or "").strip(),
            "names_only": bool(s.get("names_only")),
        })
    return out


_UNIT_TOKEN_RE = re.compile(
    r"^(?:[kMGTmµunpfp]?(?:m|g|s|N|Pa|J|W|V|A|K|mol|cd|Hz|rad|sr|m2|m3|mm|cm|km|kg|kN|kPa|MPa|GPa|"
    r"kW|kWh|MJ|kJ|°C|°F|°|%|USD|ft|in|lb|psi|mph|rpm)(?:[/^][A-Za-z0-9²³]+)?|N/?m|kN/?m|kg/?m3|"
    r"m/?s|m/?s2|mm/?s|deg|degrees?)$", re.I)


def _extract_units_precision(instruction: str, filename: str) -> tuple[list[str], str, str, str]:
    """Deterministically capture unit/precision requirements for one file.

    Returns (units, precision, quote, locator).  Empty means the instruction
    stated no file-scoped unit/precision rule."""
    text = instruction or ""
    spans = _file_context(text, filename) or [(0, len(text))]
    units: list[str] = []
    precision = ""
    quote = ""
    locator = ""
    unit_rx = re.compile(
        r"(?:units?|values?|numbers?|quantities|lengths?|diameters?|results?)\b[^.\n]{0,32}?"
        r"\b(?:in|as|:)\s+(?:`([^`]{1,16})`|([A-Za-z°µ%][A-Za-z0-9°µ%²³/^.\-]{0,15}))", re.I)
    prec_rx = re.compile(
        r"(?:precision|round(?:ed)?(?:\s+to)?|to\s+the\s+nearest|decimal\s+places?|significant\s+figures?)"
        r"[^.\n]{0,24}?(\d+)", re.I)
    def scan(spans_to_use: list[tuple[int, int]]) -> None:
        nonlocal precision, quote, locator
        for a, b in spans_to_use:
            seg = text[a:b]
            for m in unit_rx.finditer(seg):
                tok = (m.group(1) or m.group(2) or "").strip()
                if tok and _UNIT_TOKEN_RE.match(tok) and tok not in units:
                    units.append(tok)
                    if not quote:
                        quote = _excerpt(seg, m.start(), 160)
                        locator = _locator(text, a + m.start())
            if not precision:
                mp = prec_rx.search(seg)
                if mp:
                    precision = _norm(mp.group(0))[:80]
                    if not quote:
                        quote = _excerpt(seg, mp.start(), 160)
                        locator = _locator(text, a + mp.start())

    scan(spans)
    if not units and not precision and spans != [(0, len(text))]:
        scan([(0, len(text))])
    return units[:16], precision, quote, locator


def _compiled_deliverable(i: int, f: dict[str, Any], instruction: str,
                          archive: str | None, deliverable_paths: list[str] | None,
                          workdir: str) -> dict[str, Any]:
    name = _base(f.get("name") or "")
    ext = (f.get("ext") or _ext(name)).lower()
    path, how = _resolve_spec_path(name, instruction, deliverable_paths, archive, workdir)
    fmt = ext.lstrip(".") or str(f.get("role") or "file")
    schema = ""
    if ext in _IFC_EXTS:
        ms = _SCHEMA_RE.search(instruction or "")
        if ms:
            schema = "IFC" + ms.group(1).upper()
    sections = _extract_file_sections(instruction, name) if ext in (_TEXT_EXTS | _DOC_EXTS) else []
    fields = _extract_file_fields(instruction, name) if ext in _JSON_EXTS else []
    sheets = _copy_sheets(f.get("sheets") or [])
    if not sheets and ext in (".xlsx", ".xlsm", ".csv") and f.get("role") in ("workbook", "register", "file"):
        sheets = _fallback_sheets(instruction, name)
    units, precision, unit_quote, unit_loc = _extract_units_precision(instruction, name)
    return {
        "id": "D%d" % (i + 1),
        "name": name,
        "path": path,
        "path_resolution": how,
        "container": archive if archive and name.lower() != str(archive).lower() else None,
        "format": fmt,
        "role": str(f.get("role") or ""),
        "ext": ext,
        "schema_version": schema,
        "sheets": sheets,
        "sheet_count": f.get("sheet_count"),
        "required_sections": [s for s, _ in sections],
        "required_fields": [x for x, _ in fields],
        "units": units,
        "precision": precision,
        "unit_quote": unit_quote,
        "unit_locator": unit_loc,
        "runtime_sec": f.get("runtime_sec"),
        "argv_output": f.get("argv_output"),
        "default_output": f.get("default_output"),
        "deps": list(f.get("deps") or []),
        "source_quote": _excerpt(instruction, max(0, (instruction or "").lower().find(name.lower())), 180) if name else "",
    }


def _add_obligation(obs: list[dict[str, Any]], seen: set[str], *, kind: str,
                    target: str, params: dict[str, Any], quote: str,
                    locator: str, checkable: bool = True,
                    validator: str = "") -> None:
    key = json.dumps([kind, target, params, quote[:160]], sort_keys=True,
                     ensure_ascii=False)
    if key in seen:
        return
    seen.add(key)
    obs.append({
        "id": "O%03d" % (len(obs) + 1),
        "kind": kind,
        "target": target,
        "params": params,
        "source_quote": _norm(quote)[:600],
        "source_locator": locator or "instruction",
        "checkable": bool(checkable),
        "validator": validator or kind,
    })


def compile_deliverable_spec(instruction: str, *, base_contract: dict[str, Any] | None = None,
                             deliverable_paths: list[str] | None = None,
                             workdir: str = "") -> dict[str, Any]:
    """Compiles instruction + existing parse_contract_spec output into a spec.

    A direct-answer instruction with no deliverable signal is an explicit
    `status="no_contract"` skip.  An instruction that asks for a deliverable
    but yields no parsed file/archive, or has bad entries, is an explicit
    `status="failed"` result with error codes -- never a silent empty pass.
    """
    text = instruction or ""
    errors: list[dict[str, str]] = []
    base = dict(base_contract or {})
    archive_raw = base.get("archive")
    archive = _base(archive_raw) if archive_raw else None
    files_raw = [f for f in (base.get("files") or []) if isinstance(f, dict)]

    # Path of archive itself (an explicit `output/submission.zip`).
    arch_path = ""
    arch_path_res = ""
    if archive:
        arch_path, arch_path_res = _resolve_spec_path(archive, text, deliverable_paths,
                                                       None, workdir)
    deliverables: list[dict[str, Any]] = []
    for i, f in enumerate(files_raw):
        if not _base(f.get("name") or ""):
            errors.append({"code": "E_BAD_FILE_ENTRY", "detail": str(f)[:160]})
            continue
        deliverables.append(_compiled_deliverable(
            i, f, text, archive, deliverable_paths, workdir))

    no_contract = False
    if not deliverables and not archive:
        if _has_deliverable_signal(text, base, deliverable_paths):
            errors.append({
                "code": "E_EMPTY_CONTRACT",
                "detail": "deliverable requirement found but no deliverable file or archive parsed from instruction",
            })
        else:
            no_contract = True

    obligations: list[dict[str, Any]] = []
    seen_obs: set[str] = set()

    # Archive / path obligations.
    if archive:
        aq, al = _find_quote(text, archive)
        _add_obligation(obligations, seen_obs, kind="file_exists",
                        target="archive", params={"name": archive,
                                                  "path": arch_path},
                        quote=aq, locator=al, validator="artifact.exists")
        _add_obligation(obligations, seen_obs, kind="archive_valid",
                        target="archive", params={"name": archive},
                        quote=aq, locator=al, validator="archive.reopen")
        if deliverables:
            _add_obligation(obligations, seen_obs, kind="archive_contains",
                            target="archive",
                            params={"members": [d["name"] for d in deliverables]},
                            quote=aq, locator=al, validator="archive.members")

    for d in deliverables:
        name = d["name"]
        q, loc = _find_quote(text, name)
        _add_obligation(obligations, seen_obs, kind="file_exists",
                        target=d["id"], params={"name": name,
                                                "container": d["container"]},
                        quote=q, locator=loc, validator="artifact.exists")
        _add_obligation(obligations, seen_obs, kind="format_valid",
                        target=d["id"], params={"format": d["format"],
                                                "ext": d["ext"],
                                                "role": d["role"]},
                        quote=q, locator=loc, validator="format.reopen")
        if d["schema_version"]:
            sq, sl = _find_quote(text, d["schema_version"])
            _add_obligation(obligations, seen_obs, kind="schema_version",
                            target=d["id"],
                            params={"schema": d["schema_version"]},
                            quote=sq, locator=sl, validator="ifc.schema")
        for sh in d["sheets"]:
            sname = sh.get("name") or ""
            if not sname:
                continue
            sq, sl = _find_quote(text, sname)
            _add_obligation(obligations, seen_obs, kind="required_sheet",
                            target=d["id"],
                            params={"sheet": sname, "key": sh.get("key") or ""},
                            quote=sq, locator=sl, validator="table.sheet")
            cols = sh.get("columns") or []
            if cols:
                cq, cl = _find_quote(text, cols[0])
                _add_obligation(obligations, seen_obs, kind="required_columns",
                                target=d["id"],
                                params={"sheet": sname, "columns": cols},
                                quote=cq, locator=cl, validator="table.columns")
                for c in cols:
                    cq, cl = _find_quote(text, c)
                    _add_obligation(obligations, seen_obs, kind="required_column",
                                    target=d["id"],
                                    params={"sheet": sname, "column": c},
                                    quote=cq, locator=cl,
                                    validator="table.column")
        for sec in d["required_sections"]:
            sq, sl = _find_quote(text, sec)
            _add_obligation(obligations, seen_obs, kind="required_section",
                            target=d["id"], params={"section": sec},
                            quote=sq, locator=sl, validator="text.section")
        for fld in d["required_fields"]:
            fq, fl = _find_quote(text, fld)
            _add_obligation(obligations, seen_obs, kind="required_field",
                            target=d["id"], params={"field": fld},
                            quote=fq, locator=fl, validator="json.field")
        if d.get("units") or d.get("precision"):
            _add_obligation(obligations, seen_obs, kind="unit_precision",
                            target=d["id"],
                            params={"units": d.get("units") or [],
                                    "precision": d.get("precision") or ""},
                            quote=d.get("unit_quote") or "unit/precision requirement",
                            locator=d.get("unit_locator") or "instruction",
                            checkable=False, validator="deferred")
        if d["runtime_sec"]:
            rq, rl = _find_quote(text, str(d["runtime_sec"]))
            _add_obligation(obligations, seen_obs, kind="runtime_limit",
                            target=d["id"], params={"seconds": int(d["runtime_sec"])},
                            quote=rq, locator=rl, checkable=False,
                            validator="script.runtime")
        if d.get("argv_output"):
            _add_obligation(obligations, seen_obs, kind="cli_output",
                            target=d["id"], params={"argv1": True},
                            quote=q, locator=loc, checkable=False,
                            validator="script.argv")
        if d["deps"]:
            dq, dl = _find_quote(text, d["deps"][0])
            _add_obligation(obligations, seen_obs, kind="declared_dependencies",
                            target=d["id"], params={"deps": d["deps"]},
                            quote=dq, locator=dl, checkable=False,
                            validator="script.deps")

    # Explicit requirement sentences become grounded obligations.  Structured
    # ones may be covered by validator matches above; the rest stay deferred
    # to the existing rubric/verifier layer but are never silently dropped.
    reqs = _extract_requirements(text)
    for r in reqs:
        _add_obligation(obligations, seen_obs, kind="explicit_requirement",
                        target="instruction", params={"quote": r["quote"]},
                        quote=r["quote"], locator=r["locator"],
                        checkable=False, validator="deferred")

    # Validator plan derived from formats/obligations (no task names).
    validators: list[dict[str, Any]] = []
    if archive:
        validators.append({"name": "archive.reopen", "target": "archive"})
        validators.append({"name": "archive.members", "target": "archive"})
    for d in deliverables:
        ext = d["ext"]
        if ext in _TEXT_EXTS:
            validators.append({"name": "text.section", "target": d["id"]})
        elif ext in _DOC_EXTS:
            validators.append({"name": "docx.reopen", "target": d["id"]})
            validators.append({"name": "text.section", "target": d["id"]})
        elif ext in (".xlsx", ".xlsm"):
            validators.append({"name": "table.reopen", "target": d["id"]})
            validators.append({"name": "table.sheet", "target": d["id"]})
            validators.append({"name": "table.columns", "target": d["id"]})
        elif ext == ".csv":
            validators.append({"name": "table.reopen", "target": d["id"]})
            validators.append({"name": "table.columns", "target": d["id"]})
        elif ext in _JSON_EXTS:
            validators.append({"name": "json.parse", "target": d["id"]})
            validators.append({"name": "json.field", "target": d["id"]})
        elif ext in _IFC_EXTS:
            validators.append({"name": "ifc.header", "target": d["id"]})
            validators.append({"name": "ifc.schema", "target": d["id"]})
            validators.append({"name": "ifc.body", "target": d["id"]})
        elif ext in _DRAWING_EXTS:
            validators.append({"name": "dxf.structure", "target": d["id"]})
        elif ext in _PDF_EXTS:
            validators.append({"name": "pdf.magic", "target": d["id"]})
        elif ext in _SCRIPT_EXTS:
            validators.append({"name": "script.nonempty", "target": d["id"]})
        elif ext == ".zip":
            validators.append({"name": "archive.reopen", "target": d["id"]})

    checkable_n = sum(1 for o in obligations if o["checkable"])
    if any(e["code"] in ("E_EMPTY_CONTRACT", "E_BAD_FILE_ENTRY") for e in errors):
        status = "failed"
    elif no_contract:
        status = "no_contract"
    else:
        status = "compiled"
    spec = {
        "schema_version": CFEC_SPEC_SCHEMA,
        "compiler": "cfec-deterministic-v1",
        "status": status,
        "instruction_sha256": _sha256_text(text),
        "instruction_chars": len(text),
        "archive": archive,
        "archive_path": arch_path,
        "archive_path_resolution": arch_path_res,
        "deliverables": deliverables,
        "obligations": obligations,
        "validators": validators,
        "errors": errors,
        "stats": {
            "deliverables": len(deliverables),
            "obligations": len(obligations),
            "checkable_obligations": checkable_n,
            "deferred_obligations": len(obligations) - checkable_n,
            "explicit_requirements": len(reqs),
            "validators": len(validators),
            "errors": len(errors),
        },
        "notes": {
            "deterministic": True,
            "model_used_for_compile": False,
            "task_name_branches": 0,
            "empty_extraction_is_explicit_failure": status == "failed",
            "no_contract_is_explicit_skip": status == "no_contract",
        },
    }
    return spec


# ---------------------------------------------------------------------------
# Minimal legal skeleton writer (harness-side early preflight)
# ---------------------------------------------------------------------------

def _minimal_docx_bytes(title: str, sections: list[str]) -> bytes:
    def esc(s: str) -> str:
        return html.escape(str(s or ""), quote=True)

    paras = ["<w:p><w:r><w:t>%s</w:t></w:r></w:p>" % esc(title)]
    for sec in sections:
        paras.append(
            '<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr>'
            '<w:r><w:t>%s</w:t></w:r></w:p>' % esc(sec))
    paras.append(
        "<w:p><w:r><w:t>Draft skeleton created by the contract compiler. "
        "Populate with source-grounded content.</w:t></w:r></w:p>")
    document = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        '<w:body>%s<w:sectPr/></w:body></w:document>' % "".join(paras))
    styles = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        '<w:style w:type="paragraph" w:styleId="Heading1"><w:name w:val="heading 1"/>'
        '</w:style></w:styles>')
    content_types = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        '<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
        '<Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>'
        '</Types>')
    rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>'
        '</Relationships>')
    doc_rels = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
        '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
        '</Relationships>')
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", content_types)
        z.writestr("_rels/.rels", rels)
        z.writestr("word/document.xml", document)
        z.writestr("word/styles.xml", styles)
        z.writestr("word/_rels/document.xml.rels", doc_rels)
    return buf.getvalue()


def _minimal_xlsx_bytes(sheets: list[dict[str, Any]]) -> bytes:
    import openpyxl  # available in CI's test venv and the task image
    wb = openpyxl.Workbook()
    first = True
    todo = sheets or [{"name": "Sheet1", "columns": []}]
    for sh in todo:
        name = str(sh.get("name") or "Sheet1")[:31] or "Sheet1"
        if first:
            ws = wb.active
            ws.title = name
            first = False
        else:
            ws = wb.create_sheet(title=name)
        cols = [str(c) for c in (sh.get("columns") or [])]
        if cols:
            ws.append(cols)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def _minimal_ifc_bytes(schema: str) -> bytes:
    schema = (schema or "IFC4").upper()
    if schema not in ("IFC4", "IFC2X3", "IFC4X3"):
        schema = "IFC4"
    try:
        import ifcopenshell
        import ifcopenshell.api
        import ifcopenshell.guid
        ifc = ifcopenshell.file(schema=schema.lower())
        proj = ifcopenshell.api.run("root.create_entity", ifc, ifc_class="IfcProject",
                                    name="Project")
        ifcopenshell.api.run("unit.assign_unit", ifc)
        ifcopenshell.api.run("context.add_context", ifc, context_type="Model")
        site = ifcopenshell.api.run("root.create_entity", ifc, ifc_class="IfcSite",
                                    name="Site")
        bld = ifcopenshell.api.run("root.create_entity", ifc, ifc_class="IfcBuilding",
                                   name="Building")
        storey = ifcopenshell.api.run("root.create_entity", ifc, ifc_class="IfcBuildingStorey",
                                      name="Storey")
        for child in (site, bld, storey):
            ifcopenshell.api.run("aggregate.assign_object", ifc,
                                 products=[child], relating_object=proj
                                 if child is site else site if child is bld else bld)
        data = ifc.to_string().encode("utf-8")
        return data
    except Exception:
        # Pure-STEP minimal fallback: valid ISO-10303-21 envelope + minimal
        # schema/product entities (worker/compile step will replace it).
        return (
            "ISO-10303-21;\nHEADER;\nFILE_DESCRIPTION(('Minimal skeleton'),'2;1');\n"
            "FILE_NAME('model.ifc','',(''),(''),'','','');\n"
            "FILE_SCHEMA(('%s'));\nENDSEC;\nDATA;\n"
            "#1=IFCPROJECT('0000000000000000000001',$,'Project',$,$,$,$,$,$);\n"
            "#2=IFCSITE('0000000000000000000002',$,'Site',$,$,$,$,$,.ELEMENT.,$,$,$,$,$);\n"
            "#3=IFCBUILDING('0000000000000000000003',$,'Building',$,$,$,$,$,.ELEMENT.,$,$,$);\n"
            "#4=IFCBUILDINGSTOREY('0000000000000000000004',$,'Storey',$,$,$,$,$,.ELEMENT.,0.);\n"
            "#5=IFCRELAGGREGATES('0000000000000000000005',$,$,$,#1,(#2));\n"
            "#6=IFCRELAGGREGATES('0000000000000000000006',$,$,$,#2,(#3));\n"
            "#7=IFCRELAGGREGATES('0000000000000000000007',$,$,$,#3,(#4));\n"
            "ENDSEC;\nEND-ISO-10303-21;\n" % schema
        )


def _minimal_dxf_bytes(title: str) -> bytes:
    text = (
        "0\nSECTION\n2\nHEADER\n9\n$ACADVER\n1\nAC1015\n0\nENDSEC\n"
        "0\nSECTION\n2\nENTITIES\n"
        "0\nTEXT\n8\n0\n10\n0.0\n20\n0.0\n40\n2.5\n1\n%s\n"
        "0\nENDSEC\n0\nEOF\n" % str(title or "skeleton").replace("\n", " ")[:80]
    )
    data = text.encode("ascii", "replace")
    if len(data) < 220:
        data += (b"999\n" + b"minimal legal skeleton " * 8 + b"\n")
    return data


def _skeleton_content(d: dict[str, Any]) -> tuple[bytes | None, str | None]:
    name = d.get("name") or "deliverable"
    stem = posixpath.splitext(name)[0] or "deliverable"
    ext = d.get("ext") or _ext(name)
    sections = list(d.get("required_sections") or [])
    try:
        if ext in _TEXT_EXTS:
            body = "# %s\n\n" % stem
            for sec in sections:
                body += "## %s\n\nDraft skeleton placeholder.\n\n" % sec
            if not sections:
                body += "## Overview\n\nDraft skeleton placeholder.\n"
            return body.encode("utf-8"), None
        if ext in _DOC_EXTS:
            return _minimal_docx_bytes(stem, sections), None
        if ext in (".xlsx", ".xlsm"):
            return _minimal_xlsx_bytes(list(d.get("sheets") or [])), None
        if ext == ".csv":
            cols = []
            for sh in d.get("sheets") or []:
                if sh.get("columns"):
                    cols = list(sh["columns"])
                    break
            if not cols:
                cols = list(d.get("required_fields") or [])
            if not cols:
                cols = ["item", "value", "unit", "source"]
            buf = io.StringIO()
            csv.writer(buf, lineterminator="\n").writerow(cols)
            return buf.getvalue().encode("utf-8"), None
        if ext in _JSON_EXTS:
            obj: dict[str, Any] = {}
            for fld in d.get("required_fields") or []:
                obj[str(fld)] = None
            return (json.dumps(obj, ensure_ascii=False, indent=2) + "\n").encode("utf-8"), None
        if ext in _IFC_EXTS:
            return _minimal_ifc_bytes(d.get("schema_version") or "IFC4"), None
        if ext in _DRAWING_EXTS:
            return _minimal_dxf_bytes(stem), None
        if ext in _PDF_EXTS:
            return (b"%PDF-1.4\n1 0 obj<</Type/Catalog>>endobj\ntrailer<</Root 1 0 R>>\n%%EOF\n"), None
        if ext in _SCRIPT_EXTS:
            body = (
                "#!/usr/bin/env python3\n"
                '"""Minimal legal skeleton for %s."""\n\n'
                "def main():\n"
                "    # Replace with source-grounded computation; keep this entry point valid.\n"
                "    return 0\n\n"
                'if __name__ == "__main__":\n'
                "    raise SystemExit(main())\n" % stem
            )
            return body.encode("utf-8"), None
        if ext == ".zip":
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
                z.writestr("README.txt", "Draft archive skeleton; populate members.\n")
            return buf.getvalue(), None
        # Unknown extension: do not invent content.
        return None, "E_UNSUPPORTED_SKELETON_FORMAT"
    except Exception as exc:  # pragma: no cover - reported as explicit error
        return None, "E_SKELETON_BUILD: %s: %s" % (type(exc).__name__, str(exc)[:120])


def _target_fs_path(path: str, workdir: str) -> str:
    wd = os.path.abspath(workdir or ".")
    p = str(path or "").replace("\\", "/")
    if os.path.isabs(p):
        ap = os.path.abspath(p)
        if ap == wd or ap.startswith(wd + os.sep) or os.path.isdir(os.path.dirname(ap)):
            return ap
        return os.path.join(wd, "output", os.path.basename(ap))
    norm = os.path.normpath(p)
    if norm.startswith(".."):
        return os.path.join(wd, "output", os.path.basename(norm))
    return os.path.join(wd, norm)


def _write_new_file(path: str, data: bytes) -> str:
    """Write only when missing/empty.  Returns created|skipped_existing|error."""
    if os.path.exists(path) and os.path.getsize(path) > 0:
        return "skipped_existing"
    try:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        tmp = path + ".cfec_tmp"
        with open(tmp, "wb") as f:
            f.write(data)
        os.replace(tmp, path)
        return "created"
    except Exception:
        return "error"


def write_minimal_skeletons(spec: dict[str, Any], workdir: str) -> dict[str, Any]:
    """Early preflight: create a minimal legal artifact at the exact path.

    Never overwrites an existing non-empty deliverable.  For archive contracts
    both loose member skeletons and an archive skeleton are placed; if an
    archive file already exists validly it is left untouched.
    """
    result: dict[str, Any] = {
        "enabled": True, "created": [], "skipped_existing": [],
        "errors": [], "archives": [], "paths": {},
    }
    if not spec or spec.get("status") != "compiled":
        result["enabled"] = False
        result["errors"].append("E_SPEC_NOT_COMPILED")
        return result
    wd = workdir or "."
    archive = spec.get("archive")
    arch_path = spec.get("archive_path") or ""
    arch_fs = _target_fs_path(arch_path, wd) if archive else ""
    members: list[tuple[str, bytes]] = []
    for d in spec.get("deliverables") or []:
        name = d.get("name") or ""
        if not name or name.lower() == str(archive or "").lower():
            continue
        data, err = _skeleton_content(d)
        if err:
            result["errors"].append("%s: %s" % (name, err))
            continue
        assert data is not None
        fs_path = _target_fs_path(d.get("path") or name, wd)
        st = _write_new_file(fs_path, data)
        result["paths"][name] = fs_path
        if st == "created":
            result["created"].append(os.path.relpath(fs_path, wd) if fs_path.startswith(os.path.abspath(wd)) else fs_path)
        elif st == "skipped_existing":
            result["skipped_existing"].append(os.path.relpath(fs_path, wd) if fs_path.startswith(os.path.abspath(wd)) else fs_path)
        else:
            result["errors"].append("E_WRITE_FAILED: %s" % fs_path)
        if d.get("container"):
            members.append((name, data))
    if archive:
        if os.path.exists(arch_fs) and os.path.getsize(arch_fs) > 0:
            result["skipped_existing"].append(os.path.relpath(arch_fs, wd) if arch_fs.startswith(os.path.abspath(wd)) else arch_fs)
        else:
            try:
                os.makedirs(os.path.dirname(arch_fs) or ".", exist_ok=True)
                tmp = arch_fs + ".cfec_tmp"
                with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as z:
                    if members:
                        for name, data in members:
                            z.writestr(name, data)
                    else:
                        z.writestr("README.txt", "Draft archive skeleton.\n")
                os.replace(tmp, arch_fs)
                result["created"].append(os.path.relpath(arch_fs, wd) if arch_fs.startswith(os.path.abspath(wd)) else arch_fs)
                result["archives"].append(archive)
            except Exception as exc:
                result["errors"].append("E_ARCHIVE_WRITE: %s" % str(exc)[:120])
    result["ok"] = not result["errors"]
    return result


# ---------------------------------------------------------------------------
# Final artifact revalidation (fresh snapshot; reads final files)
# ---------------------------------------------------------------------------

def _snap_rec(snap: dict[str, Any], name: str) -> dict[str, Any] | None:
    files = (snap or {}).get("files") or {}
    base = _base(name).lower()
    rec = files.get(base)
    return rec if isinstance(rec, dict) else None


def _find_artifact_bytes(name: str, d: dict[str, Any] | None, snap: dict[str, Any],
                         workdir: str) -> bytes | None:
    base = _base(name)
    candidates: list[str] = []
    if d and d.get("path"):
        candidates.append(_target_fs_path(d["path"], workdir or "."))
    if workdir:
        candidates += [os.path.join(workdir, base),
                       os.path.join(workdir, "output", base),
                       os.path.join(workdir, "deliverables", base),
                       os.path.join(workdir, "outputs", base)]
    rec = _snap_rec(snap, base) or {}
    frm = str(rec.get("from") or "")
    if frm.startswith("loose:"):
        candidates.insert(0, frm.split("loose:", 1)[1])
    for p in candidates:
        try:
            if os.path.isfile(p) and os.path.getsize(p) > 0:
                return open(p, "rb").read()
        except OSError:
            continue
    # member of final archive
    if d and d.get("container"):
        arch = (snap.get("files") or {}).get(str(d["container"]).lower()) or {}
        af = str(arch.get("from") or "")
        ap = af.split("loose:", 1)[1] if af.startswith("loose:") else None
        if ap and os.path.isfile(ap):
            try:
                with zipfile.ZipFile(ap) as z:
                    for m in z.namelist():
                        if _base(m).lower() == base.lower():
                            return z.read(m)
            except Exception:
                pass
    return None


def _docx_text(data: bytes | None) -> str:
    if not data:
        return ""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            xml = z.read("word/document.xml").decode("utf-8", "replace")
        xml = re.sub(r"</w:p>", "\n", xml)
        xml = re.sub(r"<w:tab[^>]*/>", "\t", xml)
        xml = re.sub(r"<[^>]+>", "", xml)
        return html.unescape(xml)
    except Exception:
        return ""


def _text_for_deliverable(d: dict[str, Any], snap: dict[str, Any], workdir: str) -> str:
    data = _find_artifact_bytes(d.get("name") or "", d, snap, workdir)
    if d.get("ext") in _DOC_EXTS:
        return _docx_text(data)
    if data:
        return data.decode("utf-8", "replace")
    rec = _snap_rec(snap, d.get("name") or "") or {}
    return str(rec.get("head") or "")


def _recursive_has_key(obj: Any, key: str) -> bool:
    if isinstance(obj, dict):
        if key in obj:
            return True
        return any(_recursive_has_key(v, key) for v in obj.values())
    if isinstance(obj, list):
        return any(_recursive_has_key(v, key) for v in obj)
    return False


def _json_doc_for(d: dict[str, Any], snap: dict[str, Any], workdir: str) -> Any:
    rec = _snap_rec(snap, d.get("name") or "") or {}
    if rec.get("json_doc") is not None:
        return rec.get("json_doc")
    data = _find_artifact_bytes(d.get("name") or "", d, snap, workdir)
    if not data:
        return None
    try:
        return json.loads(data.decode("utf-8", "replace"))
    except Exception:
        return None


def _norm_key(s: Any) -> str:
    return re.sub(r"[^a-z0-9]+", "", str(s or "").lower())


def _sheets_from_record_or_file(d: dict[str, Any], snap: dict[str, Any],
                                workdir: str) -> list[dict[str, Any]]:
    rec = _snap_rec(snap, d.get("name") or "") or {}
    sheets = rec.get("sheets")
    if isinstance(sheets, list) and sheets:
        return sheets
    name = d.get("name") or ""
    if d.get("ext") in (".xlsx", ".xlsm"):
        data = _find_artifact_bytes(name, d, snap, workdir)
        if data:
            try:
                import openpyxl
                wb = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
                out = []
                for ws in wb.worksheets:
                    rows = list(ws.iter_rows(min_row=1, max_row=1, values_only=True))
                    hdr = [str(x) for x in (rows[0] if rows else []) if x is not None]
                    out.append({"name": ws.title, "key": _norm_key(ws.title),
                                "headers": hdr, "n_rows": max(0, ws.max_row - 1)})
                return out
            except Exception:
                return []
    if d.get("ext") == ".csv":
        data = _find_artifact_bytes(name, d, snap, workdir)
        if data:
            try:
                rows = list(csv.reader(io.StringIO(data.decode("utf-8", "replace"))))
                hdr = [str(x).strip() for x in (rows[0] if rows else []) if str(x).strip()]
                return [{"name": "csv", "key": "csv", "headers": hdr,
                         "n_rows": max(0, len(rows) - 1)}]
            except Exception:
                return []
    return []


def _sheet_match(sheets: list[dict[str, Any]], sname: str, skey: str = "") -> dict[str, Any] | None:
    nk = _norm_key(sname)
    kk = _norm_key(skey)
    for s in sheets:
        if _norm_key(s.get("name")) == nk or (kk and _norm_key(s.get("key")) == kk):
            return s
    return None


def revalidate_deliverable_spec(spec: dict[str, Any], snap: dict[str, Any], *,
                                workdir: str = "",
                                validate_contract_fn: Callable[[dict[str, Any], dict[str, Any]], list[str]] | None = None,
                                base_contract: dict[str, Any] | None = None) -> dict[str, Any]:
    """Re-reads final artifacts and returns per-obligation findings.

    `snap` must be a fresh probe of the final files (the caller obtains it
    from the existing probe script after the last worker tool call).  The
    revalidator never trusts the model's summary or an old snapshot.
    """
    snap = snap or {}
    defects: list[str] = []
    obligation_results: list[dict[str, Any]] = []
    deliverables = {d["id"]: d for d in (spec or {}).get("deliverables") or []}
    arch = (spec or {}).get("archive")
    archive_rec = _snap_rec(snap, arch) if arch else None

    def add_defect(code: str, detail: str) -> None:
        s = "%s: %s" % (code, detail)
        if s not in defects:
            defects.append(s)

    # 1) delegate filename/sheet/column/base-format presence checks to the
    # existing M6 validator when provided (reuse, no duplicate code paths).
    if validate_contract_fn and base_contract:
        try:
            for d in validate_contract_fn(base_contract, snap) or []:
                if isinstance(d, str) and d not in defects:
                    defects.append(d)
        except Exception as exc:
            add_defect("CFEC_BASE_VALIDATOR_ERROR", str(exc)[:140])

    # 2) obligation-by-obligation checks on the fresh snapshot/files.
    for ob in (spec or {}).get("obligations") or []:
        kind = ob.get("kind")
        target = ob.get("target")
        params = ob.get("params") or {}
        status = "pass"
        detail = ""
        code = ""
        checkable = bool(ob.get("checkable"))
        if kind == "explicit_requirement" or not checkable:
            status = "deferred"
            detail = "explicit requirement recorded; not machine-checkable in P2-01"
        elif kind == "file_exists":
            nm = params.get("name") or ""
            rec = _snap_rec(snap, nm)
            if target == "archive":
                if not rec:
                    code, detail = "CFEC_MISSING_ARCHIVE", "missing archive `%s`" % nm
                elif rec.get("zip_ok") is False or rec.get("error"):
                    code, detail = "CFEC_BAD_ARCHIVE", "bad archive `%s`: %s" % (nm, str(rec.get("error"))[:100])
                elif int(rec.get("size") or 0) <= 0:
                    code, detail = "CFEC_EMPTY_ARTIFACT", "empty archive `%s`" % nm
            else:
                if not rec:
                    code, detail = "CFEC_MISSING_FILE", "missing `%s`" % nm
                elif int(rec.get("size") or 0) <= 0:
                    code, detail = "CFEC_EMPTY_ARTIFACT", "empty `%s`" % nm
                elif rec.get("error"):
                    code, detail = "CFEC_BAD_FORMAT", "unreadable `%s`: %s" % (nm, str(rec.get("error"))[:100])
        elif kind == "archive_valid":
            nm = params.get("name") or ""
            rec = _snap_rec(snap, nm)
            if not rec or rec.get("zip_ok") is False or rec.get("error"):
                code, detail = "CFEC_BAD_ARCHIVE", "archive `%s` cannot be reopened" % nm
        elif kind == "archive_contains":
            nm = arch or ""
            if not archive_rec or archive_rec.get("zip_ok") is False:
                code, detail = "CFEC_BAD_ARCHIVE", "archive `%s` cannot be reopened" % nm
            else:
                # Probe keys cover loose files; for archive-only members read
                # the final archive's namelist directly.
                names_in_zip: list[str] = []
                ab = _find_artifact_bytes(
                    nm, {"name": nm, "path": spec.get("archive_path")}, snap, workdir)
                if ab:
                    try:
                        with zipfile.ZipFile(io.BytesIO(ab)) as zf:
                            names_in_zip = zf.namelist()
                    except Exception:
                        names_in_zip = []
                expected = [str(m) for m in (params.get("members") or [])]
                zip_bases = {_base(x).lower() for x in names_in_zip}
                missing = []
                for m in expected:
                    mb = _base(m).lower()
                    if names_in_zip:
                        ok_member = mb in zip_bases
                    else:
                        ok_member = bool(_snap_rec(snap, m))
                    if not ok_member:
                        missing.append(m)
                if missing:
                    code, detail = "CFEC_ARCHIVE_MEMBER", "archive `%s` misses %s" % (nm, ", ".join(missing[:8]))
                if names_in_zip and not code:
                    # P2-06: WIND-style archives are read at the ZIP root by the
                    # grader.  Require exact root names: no nested paths, no
                    # directory entries, no case variants, no unknown extras.
                    dirs = [x for x in names_in_zip if x.endswith("/")]
                    nested = [x for x in names_in_zip
                              if not x.endswith("/") and ("/" in x or "\\" in x)]
                    root = [x for x in names_in_zip
                            if not x.endswith("/") and "/" not in x and "\\" not in x]
                    exp_l = {m.lower(): m for m in expected}
                    case_bad = [x for x in root if x.lower() in exp_l and exp_l[x.lower()] != x]
                    extra = [x for x in root if x.lower() not in exp_l]
                    dup = sorted({x for x in root if root.count(x) > 1})
                    if dirs or nested or case_bad or dup:
                        bits = []
                        if dirs:
                            bits.append("directory entries: %s" % ", ".join(dirs[:4]))
                        if nested:
                            bits.append("nested members: %s" % ", ".join(nested[:4]))
                        if case_bad:
                            bits.append("case mismatch: %s" % ", ".join(case_bad[:4]))
                        if dup:
                            bits.append("duplicate members: %s" % ", ".join(dup[:4]))
                        code, detail = "CFEC_ARCHIVE_ROOT_MISMATCH", (
                            "archive `%s` root must be exactly the declared members (%s)" % (
                                nm, ", ".join(expected[:8])))
                        detail += "; " + "; ".join(bits)
                        if extra:
                            # P2-06: joint injections (nested copy + stray root
                            # file) must surface both codes, not only the
                            # higher-priority one.
                            detail += ("; CFEC_ARCHIVE_EXTRA_MEMBER: undeclared "
                                       "root member(s): %s" % ", ".join(extra[:8]))
                    elif extra:
                        code, detail = "CFEC_ARCHIVE_EXTRA_MEMBER", (
                            "archive `%s` has undeclared root member(s): %s" % (
                                nm, ", ".join(extra[:8])))
        elif kind == "format_valid":
            d = deliverables.get(target) or {}
            nm = d.get("name") or ""
            rec = _snap_rec(snap, nm)
            ext = (params.get("ext") or d.get("ext") or "").lower()
            if not rec:
                code, detail = "CFEC_MISSING_FILE", "missing `%s`" % nm
            elif rec.get("error"):
                code, detail = "CFEC_BAD_FORMAT", "`%s`: %s" % (nm, str(rec.get("error"))[:100])
            elif ext in _DOC_EXTS and rec.get("docx_ok") is False:
                code, detail = "CFEC_BAD_DOCX", "`%s` is not a reopenable docx: %s" % (
                    nm, str(rec.get("docx_err") or "E_OOXML")[:140])
            elif ext in (".xlsx", ".xlsm") and not isinstance(rec.get("sheets"), list):
                code, detail = "CFEC_BAD_XLSX", "`%s` has no readable sheets" % nm
            elif ext in _JSON_EXTS and rec.get("json_ok") is False:
                code, detail = "CFEC_BAD_JSON", "`%s` is not valid JSON" % nm
            elif ext in _DRAWING_EXTS and rec.get("dxf_ok") is False:
                code, detail = "CFEC_BAD_DXF", "`%s` is not parseable DXF" % nm
            elif ext in _PDF_EXTS and not str(rec.get("magic") or "").startswith("%PDF"):
                code, detail = "CFEC_BAD_PDF", "`%s` lacks PDF magic" % nm
            elif ext in _PDF_EXTS and rec.get("pdf_text_ok") is False:
                code, detail = "CFEC_BAD_PDF", "`%s`: %s" % (
                    nm, str(rec.get("pdf_err") or "E_PDF_NO_TEXT_LAYER")[:120])
            elif ext in _IFC_EXTS and not (rec.get("ifc_header_ok") and rec.get("ifc_step_body")):
                code, detail = "CFEC_BAD_IFC", "`%s` lacks ISO-10303-21 body" % nm
            elif ext in _SCRIPT_EXTS and rec.get("py_syntax_error"):
                sy = rec.get("py_syntax_error") or {}
                code, detail = "CFEC_BAD_SCRIPT", "`%s` syntax error at line %s: %s" % (
                    nm, sy.get("line"), str(sy.get("error") or "")[:120])
            elif ext in _SCRIPT_EXTS and int(rec.get("size") or 0) < 120:
                code, detail = "CFEC_TOO_SMALL", "`%s` script too small" % nm
        elif kind == "schema_version":
            d = deliverables.get(target) or {}
            nm = d.get("name") or ""
            want = str(params.get("schema") or "").upper()
            rec = _snap_rec(snap, nm) or {}
            got = str(rec.get("ifc_schema") or "").upper()
            if want and got and want not in got:
                code, detail = "CFEC_SCHEMA_MISMATCH", "`%s` schema %s != required %s" % (nm, got, want)
            elif want and not got and d.get("ext") in _IFC_EXTS:
                code, detail = "CFEC_SCHEMA_MISMATCH", "`%s` schema missing (want %s)" % (nm, want)
        elif kind in ("required_sheet", "required_columns", "required_column"):
            d = deliverables.get(target) or {}
            nm = d.get("name") or ""
            sheets = _sheets_from_record_or_file(d, snap, workdir)
            sname = str(params.get("sheet") or "")
            skey = str(params.get("key") or "")
            sh = _sheet_match(sheets, sname, skey if kind == "required_sheet" else "")
            if sh is None and d.get("ext") == ".csv" and len(sheets) == 1:
                sh = sheets[0]
            if sh is None:
                code, detail = "CFEC_MISSING_SHEET", "`%s` misses sheet `%s`" % (nm, sname)
            elif kind == "required_columns":
                hdr = {_norm_key(x) for x in (sh.get("headers") or [])}
                miss = [c for c in (params.get("columns") or []) if _norm_key(c) not in hdr]
                if miss:
                    code, detail = "CFEC_MISSING_COLUMN", "`%s`/%s misses %s" % (nm, sname, ", ".join(miss[:8]))
            elif kind == "required_column":
                hdr = {_norm_key(x) for x in (sh.get("headers") or [])}
                col = str(params.get("column") or "")
                if _norm_key(col) not in hdr:
                    code, detail = "CFEC_MISSING_COLUMN", "`%s`/%s misses %s" % (nm, sname, col)
                elif int(sh.get("n_rows") or 0) <= 0 and kind == "required_column":
                    # Header-only skeleton is schema-legal; this is a coverage
                    # note, not a format failure (worker covers data later).
                    status = "pass"
        elif kind == "required_section":
            d = deliverables.get(target) or {}
            sec = str(params.get("section") or "")
            txt = _text_for_deliverable(d, snap, workdir)
            if _norm(sec).lower() not in _norm(txt).lower():
                code, detail = "CFEC_MISSING_SECTION", "`%s` misses section `%s`" % (d.get("name"), sec)
        elif kind == "required_field":
            d = deliverables.get(target) or {}
            doc = _json_doc_for(d, snap, workdir)
            fld = str(params.get("field") or "")
            if doc is None:
                code, detail = "CFEC_BAD_JSON", "`%s` unreadable JSON" % d.get("name")
            elif not _recursive_has_key(doc, fld):
                code, detail = "CFEC_MISSING_FIELD", "`%s` misses field `%s`" % (d.get("name"), fld)
        if status == "pass" and code:
            status = "fail"
            add_defect(code, detail)
        obligation_results.append({
            "id": ob.get("id"), "kind": kind, "target": target,
            "status": status, "detail": detail if status != "pass" else "",
        })

    # 3) artifact hashes from the final files (when workdir is available).
    artifact_hashes: dict[str, str] = {}
    for d in deliverables.values():
        data = _find_artifact_bytes(d.get("name") or "", d, snap, workdir)
        if data is not None:
            artifact_hashes[d.get("name") or d["id"]] = hashlib.sha256(data).hexdigest()
    if arch:
        data = _find_artifact_bytes(arch, {"name": arch, "path": spec.get("archive_path"),
                                           "container": None}, snap, workdir)
        if data is not None:
            artifact_hashes[arch] = hashlib.sha256(data).hexdigest()

    checked = [r for r in obligation_results if r["status"] in ("pass", "fail")]
    failed = [r for r in obligation_results if r["status"] == "fail"]
    deferred = [r for r in obligation_results if r["status"] == "deferred"]
    ok = not defects and not failed
    return {
        "schema_version": CFEC_REVAL_SCHEMA,
        "ok": bool(ok),
        "defects": defects,
        "obligation_results": obligation_results,
        "checked_obligations": len(checked),
        "failed_obligations": len(failed),
        "deferred_obligations": len(deferred),
        "artifact_hashes": artifact_hashes,
        "final_artifact_sha256": next(iter(artifact_hashes.values()), ""),
        "fresh_snapshot_used": True,
        "model_used_for_revalidation": False,
    }


def worker_prompt(spec: dict[str, Any], preflight: dict[str, Any] | None = None) -> str:
    """Compact harness-injected CFEC contract prompt (deterministic, model-agnostic)."""
    pre = preflight or {}
    lines = [
        "[harness CFEC contract] A deterministic DeliverableSpec was compiled from the instruction.",
    ]
    if spec.get("status") == "no_contract":
        lines.append(
            "Contract compile status=no_contract (no executable file/archive deliverable requirement found; "
            "answer the task directly; CFEC deliverable gate skipped)."
        )
        return "\n".join(lines)
    if spec.get("status") != "compiled":
        errs = "; ".join("%s: %s" % (e.get("code"), e.get("detail"))
                         for e in spec.get("errors") or [])
        lines.append("Contract compile status=%s errors=%s" % (spec.get("status"), errs[:600]))
        if spec.get("status") == "failed":
            lines.append(
                "The deliverable contract could not be compiled; final CFEC validation will treat this as a "
                "compile failure and report concrete defects (not a zero-defect pass)."
            )
        return "\n".join(lines)
    if spec.get("archive"):
        lines.append("Archive target: `%s`" % (spec.get("archive_path") or spec.get("archive")))
    for d in spec.get("deliverables") or []:
        extra = []
        if d.get("sheets"):
            extra.append("sheets=" + ",".join(str(s.get("name")) for s in d["sheets"][:12]))
        if d.get("required_sections"):
            extra.append("sections=" + ",".join(d["required_sections"][:12]))
        if d.get("schema_version"):
            extra.append("schema=" + d["schema_version"])
        lines.append("- %s `%s` format=%s%s" % (
            d.get("id"), d.get("path") or d.get("name"), d.get("format"),
            (" (" + "; ".join(extra) + ")") if extra else ""))
    created = pre.get("created") or []
    if created:
        lines.append("Minimal legal skeleton already written at: " + ", ".join("`%s`" % x for x in created[:12]))
    elif pre.get("skipped_existing"):
        lines.append("Existing deliverable(s) kept (skeleton preflight did not overwrite): "
                     + ", ".join("`%s`" % x for x in pre["skipped_existing"][:12]))
    if pre.get("errors"):
        lines.append("Skeleton preflight errors: " + "; ".join(str(x) for x in pre["errors"][:6]))
    lines.append(
        "Use the skeleton path and preserve the required format/schema. Every required section, "
        "sheet/column, field and explicit obligation must be present. Keep content grounded in "
        "the task inputs; final artifacts are reopened and re-validated from the files themselves."
    )
    return "\n".join(lines)[:6000]


def revalidation_prompt(result: dict[str, Any], max_defects: int = 12) -> str:
    """Worker feedback listing concrete final-artifact defects."""
    defects = list((result or {}).get("defects") or [])
    body = "\n".join("%d. %s" % (i, d) for i, d in enumerate(defects[:max_defects], 1))
    if not body:
        body = "1. Revalidation failed without a specific defect; reopen the deliverable files and verify them."
    return (
        "[harness CFEC final revalidation] The final deliverables were reopened from disk and "
        "failed deterministic validation:\n" + body + "\n"
        "Fix the files at their exact paths, preserve valid containers/schema, then answer again. "
        "Do not replace binary deliverables with plain text or summaries."
    )


# ---------------------------------------------------------------------------
# P2-06: host grader provenance (script -> IFC product binding)
# ---------------------------------------------------------------------------
def ifc_run_provenance(ir: dict[str, Any] | None) -> dict[str, Any]:
    """Normalize hc_ifc_run's script/product provenance and failure codes.

    Returns a record with script path/sha256, command, exit code, output IFC
    sha256/size and baseline_ok, plus host-exec failure codes.  It never invents a
    hash: missing fields stay empty and are reported as missing.
    """
    ir = ir if isinstance(ir, dict) else {}
    rc = ir.get("rc")
    try:
        rc_i = int(rc) if rc is not None else None
    except Exception:
        rc_i = None
    error = str(ir.get("error") or "")
    script_sha = str(ir.get("script_sha256") or "")
    out_sha = str(ir.get("output_sha256") or "")
    out_size = int(ir.get("output_size") or ir.get("size") or 0)
    ifs_avail = bool(ir.get("ifs_available"))
    ifs_issues = int(ir.get("ifs_issues") or 0)
    baseline_ok = bool(ir.get("baseline_ok")) if "baseline_ok" in ir else bool(
        rc_i == 0 and not error and out_sha and ifs_avail and ifs_issues == 0)
    codes: list[str] = []
    if rc_i != 0 or error:
        codes.append("GRADER_SCRIPT_EXEC_FAILED")
    if not out_sha or out_size <= 0:
        codes.append("GRADER_MODEL_IFC_MISSING")
    elif not baseline_ok:
        codes.append("GRADER_MODEL_IFC_INVALID")
    # P2-07 (QA B3-1): bind the temp execution product to the *final delivered*
    # output/model.ifc.  The temp hash must never stand in for the delivered
    # hash: when both exist they must be byte-identical, and a mismatch is a
    # grader failure.  `match=None` means the contract has no IFC file at the
    # final path (e.g. solution.py-only delivery), which is not a mismatch.
    temp_sha = out_sha
    temp_path = str(ir.get("model_path") or ir.get("output_path") or "")
    final_path = str(ir.get("final_output_path") or "")
    final_sha = str(ir.get("final_output_sha256") or "")
    final_err = str(ir.get("final_output_error") or "")
    final_present = bool(final_sha) or bool(final_err and final_path)
    match = None
    if final_sha and temp_sha:
        match = temp_sha == final_sha
        if not match:
            codes.append("GRADER_MODEL_IFC_INVALID")
    # P2-08 (QA B3-R1): the final file exists but could not be read/hashed.
    # That is fail-closed: an unreadable delivered IFC can never be a pass.
    if final_err:
        codes.append("GRADER_MODEL_IFC_INVALID")
    return {
        "schema_version": "cfec-grader-provenance/1",
        "grader": "hc_ifc_run",
        "script_path": str(ir.get("script_path") or ir.get("script") or ""),
        "script_sha256": script_sha,
        "command": str(ir.get("command") or ""),
        "exit_code": rc_i,
        "error": error[:200],
        "temp_output_path": temp_path,
        "temp_output_sha256": temp_sha,
        "output_path": temp_path,
        "output_sha256": temp_sha,
        "output_size": out_size,
        "final_present": final_present,
        "final_output_path": final_path,
        "final_output_sha256": final_sha,
        "final_output_size": int(ir.get("final_output_size") or 0),
        "final_output_error": final_err[:200],
        "match": match,
        "ifs_available": ifs_avail,
        "ifs_issues": ifs_issues,
        "baseline_ok": baseline_ok,
        "failure_codes": codes,
        "ok": not codes,
        "model_used": False,
    }
