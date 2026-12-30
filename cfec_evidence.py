# -*- coding: utf-8 -*-
"""CFEC P2-02: deterministic EvidenceIR (contract-first evidence layer).

The EvidenceIR turns the task inputs into a machine-readable register of facts
(numbers with units, dates, identifiers, table rows, IFC entities) that carry a
stable `source_locator` back to the exact file / page / line / sheet-cell /
paragraph / entity.  It is deterministic, model-independent and task-name
independent: no network, no model calls, no secrets, no fixed answers and no
branch on a task name or question id.

Three consumers use it:
  * the worker prompt gets a compact digest of the evidence register (so it can
    cite instead of retyping guides),
  * the compiler/builders can emit deliverables from records by code,
  * the final revalidation can trace every hard number in the delivered file
    back to a source record (`audit_final`).

Conflicts (same key, different value) and gaps (unparsable format, missing
quote) are explicit.  An empty or partial extraction is never a silent pass.
"""
from __future__ import annotations

import base64
import csv
import hashlib
import io
import json
import os
import posixpath
import re
import tempfile
import zipfile
import zlib
from typing import Any, Iterable
from xml.etree import ElementTree as ET

CFEC_EVIDENCE_SCHEMA = "evidence-ir/1"
CFEC_EVIDENCE_AUDIT_SCHEMA = "cfec-evidence-audit/2"

# ---------------------------------------------------------------------------
# deterministic limits (bound work, never depend on wall-clock or env order)
# ---------------------------------------------------------------------------
MAX_FILES = 240
MAX_FILE_BYTES = 8 * 1024 * 1024
MAX_TOTAL_BYTES = 64 * 1024 * 1024
MAX_TEXT_CHARS = 400_000
MAX_RECORDS = 6000
MAX_CONFLICTS = 60
MAX_GAPS = 60
MAX_TRACE_DEFECTS = 12

_TEXT_EXTS = {".txt", ".md", ".rst", ".log", ".yml", ".yaml", ".xml", ".html", ".htm"}
_TABLE_EXTS = {".csv", ".tsv", ".xlsx", ".xlsm"}
_DOC_EXTS = {".docx"}
_DRAWING_EXTS = {".dxf"}
_IFC_EXTS = {".ifc", ".ifczip", ".stp", ".step"}
_PDF_EXTS = {".pdf"}
_JSON_EXTS = {".json"}
_SKIP_DIRS = {".git", "__pycache__", "node_modules", "output", "templates", "template",
              ".cache", ".venv", "venv", "site-packages"}
# state files this harness writes into the workdir must never be evidence
_SKIP_BASENAMES = {"deliverable_spec.json", "cfec_revalidation.json",
                   "cfec_evidence_ir.json", "cfec_budget.json",
                   "cfec_metrics.json", "probe.json", "state.json"}

# ---------------------------------------------------------------------------
# units: token -> (dimension, factor to SI, SI symbol).  A record keeps both the
# as-written unit and the normalised SI value so conflicts are dimension-aware.
# ---------------------------------------------------------------------------
_UNITS: dict[str, tuple[str, float, str]] = {}


def _u(names: Iterable[str], dim: str, factor: float, si: str) -> None:
    for n in names:
        _UNITS[n.lower()] = (dim, factor, si)


_u(("mm", "millimetre", "millimeter", "millimetres", "millimeters", "毫米"), "length", 1e-3, "m")
_u(("cm", "centimetre", "centimeter", "厘米"), "length", 1e-2, "m")
_u(("m", "metre", "meter", "metres", "meters", "米"), "length", 1.0, "m")
_u(("km", "kilometre", "kilometer", "公里", "千米"), "length", 1e3, "m")
_u(("in", "inch", "inches", "英寸"), "length", 0.0254, "m")
_u(("ft", "foot", "feet", "英尺"), "length", 0.3048, "m")
_u(("mm2", "mm²", "sqmm", "平方毫米"), "area", 1e-6, "m2")
_u(("cm2", "cm²", "平方厘米"), "area", 1e-4, "m2")
_u(("m2", "m²", "sqm", "平方米", "平米"), "area", 1.0, "m2")
_u(("mm3", "mm³", "立方毫米"), "volume", 1e-9, "m3")
_u(("cm3", "cm³", "立方厘米"), "volume", 1e-6, "m3")
_u(("m3", "m³", "立方米", "方"), "volume", 1.0, "m3")
_u(("l", "litre", "liter", "升"), "volume", 1e-3, "m3")
_u(("kg", "kilogram", "kilograms", "千克", "公斤"), "mass", 1.0, "kg")
_u(("g", "gram", "grams", "克"), "mass", 1e-3, "kg")
_u(("t", "tonne", "tonnes", "ton", "tons", "吨"), "mass", 1e3, "kg")
_u(("n", "newton", "newtons", "牛顿"), "force", 1.0, "N")
_u(("kn", "kilonewton", "kilonewtons", "千牛"), "force", 1e3, "N")
_u(("mn", "meganewton", "兆牛"), "force", 1e6, "N")
_u(("kn/m", "kn/m'", "千牛每米"), "lineforce", 1e3, "N/m")
_u(("kn/m2", "kn/m²", "千牛每平方米"), "pressure", 1e3, "Pa")
_u(("n/m2", "n/m²"), "pressure", 1.0, "Pa")
_u(("pa", "pascal", "帕", "帕斯卡"), "pressure", 1.0, "Pa")
_u(("kpa", "kilopascal", "千帕"), "pressure", 1e3, "Pa")
_u(("mpa", "megapascal", "兆帕"), "pressure", 1e6, "Pa")
_u(("gpa", "gigapascal", "吉帕"), "pressure", 1e9, "Pa")
_u(("psi",), "pressure", 6894.757293168, "Pa")
_u(("kg/m3", "kg/m³"), "density", 1.0, "kg/m3")
_u(("kg/m2", "kg/m²"), "area_density", 1.0, "kg/m2")
_u(("n*m", "n·m", "kn*m", "kn·m", "knm"), "moment", 1.0, "N*m")
_u(("w", "watt", "watts", "瓦"), "power", 1.0, "W")
_u(("kw", "kilowatt", "千瓦"), "power", 1e3, "W")
_u(("mw", "megawatt", "兆瓦"), "power", 1e6, "W")
_u(("kwh", "千瓦时", "度"), "energy", 3.6e6, "J")
_u(("j", "joule", "焦耳"), "energy", 1.0, "J")
_u(("kj", "kilojoule", "千焦"), "energy", 1e3, "J")
_u(("v", "volt", "volts", "伏"), "voltage", 1.0, "V")
_u(("kv", "kilovolt", "千伏"), "voltage", 1e3, "V")
_u(("a", "amp", "ampere", "amperes", "安", "安培"), "current", 1.0, "A")
_u(("ma", "milliamp", "毫安"), "current", 1e-3, "A")
_u(("s", "sec", "secs", "second", "seconds", "秒"), "time", 1.0, "s")
_u(("min", "mins", "minute", "minutes", "分钟", "分"), "time", 60.0, "s")
_u(("h", "hr", "hrs", "hour", "hours", "小时"), "time", 3600.0, "s")
_u(("d", "day", "days", "天", "日"), "time", 86400.0, "s")
_u(("%", "percent", "pct", "百分比", "百分"), "ratio", 1e-2, "1")
_u(("ppm",), "ratio", 1e-6, "1")
_u(("°c", "℃", "degc", "摄氏度"), "temperature", 1.0, "degC")
_u(("°f", "degf", "华氏度"), "temperature_f", 1.0, "degF")
_u(("m/s", "米每秒"), "velocity", 1.0, "m/s")
_u(("l/s", "升每秒"), "flow", 1e-3, "m3/s")
_u(("m3/s", "m³/s"), "flow", 1.0, "m3/s")
_u(("m3/h", "m³/h"), "flow", 1.0 / 3600.0, "m3/s")
_u(("db", "分贝"), "level", 1.0, "dB")
_u(("hz", "赫兹"), "frequency", 1.0, "Hz")

# longest first so `kn/m2` wins over `kn` and `m2` over `m`
_UNIT_ALT = "|".join(re.escape(u) for u in sorted(_UNITS, key=len, reverse=True))
_NUM = r"[-+]?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?:[eE][-+]?\d+)?|[-+]?\.\d+"
_VALUE_RE = re.compile(
    r"(?<![A-Za-z0-9_.])(" + _NUM + r")\s*(" + _UNIT_ALT + r")(?![A-Za-z0-9_])",
    re.I)
# a header cell such as `Thickness (mm)` or `厚度（mm）`
_HEADER_UNIT_RE = re.compile(r"^\s*(.*?)\s*[\(\[]\s*(" + _UNIT_ALT + r")\s*[\)\]]\s*$", re.I)
_DATE_RES = [
    re.compile(r"(?<!\d)(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})(?!\d)"),
    re.compile(r"(?<!\d)(\d{1,2})\s+(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+(\d{4})(?!\d)", re.I),
    re.compile(r"(?<!\d)(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+(\d{1,2}),?\s+(\d{4})(?!\d)", re.I),
    re.compile(r"(?<!\d)(\d{4})\s*年\s*(\d{1,2})\s*月\s*(\d{1,2})\s*日"),
]
_MONTHS = {m: i + 1 for i, m in enumerate(
    ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"))}
_ID_RE = re.compile(r"\b([A-Z]{1,4}[-_ ]?\d{2,6}(?:[-_][A-Z0-9]{1,4})?)\b")
_STOP = {"the", "a", "an", "of", "for", "to", "in", "on", "at", "and", "or", "is", "are",
         "was", "were", "be", "by", "with", "as", "per", "from", "this", "that", "its",
         "required", "total", "value", "values"}


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8", "replace")).hexdigest()


def _norm_key(s: Any) -> str:
    """Normalise a label into a stable comparison key."""
    t = str(s or "").strip().lower()
    t = t.replace("_", " ").replace("-", " ").replace("–", " ").replace("—", " ")
    t = re.sub(r"[\[\]\(\)\{\}:;,.\"'`*#§]+", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    toks = [w for w in t.split(" ") if w not in _STOP]
    return " ".join(toks)[:80]


def _num(s: str) -> float | None:
    try:
        return float(str(s).replace(",", ""))
    except (TypeError, ValueError):
        return None


def _short(s: Any, n: int = 180) -> str:
    t = re.sub(r"\s+", " ", str(s or "")).strip()
    return t[:n]


def _ext(name: str) -> str:
    return posixpath.splitext(str(name or "").lower())[1]


# ---------------------------------------------------------------------------
# 1. format adapters.  Each returns
#    {"ok", "format", "text", "units":[{"locator","text"}], "extractor",
#     "fidelity", "error"}
#    `units` are addressable blocks: (locator, text) in document order.
# ---------------------------------------------------------------------------
def _blocks_to_text(blocks: list[dict[str, str]]) -> str:
    return "\n".join(b["text"] for b in blocks if b.get("text"))


def read_text_source(data: bytes, *, ext: str, name: str) -> dict[str, Any]:
    for enc in ("utf-8", "utf-8-sig", "gb18030", "latin1"):
        try:
            text = data.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        return {"ok": False, "format": ext.lstrip("."), "error": "E_DECODE",
                "extractor": "text", "fidelity": "exact", "units": [], "text": ""}
    if ext in (".html", ".htm"):
        text = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", text)
        text = re.sub(r"(?s)<[^>]+>", "\n", text)
    text = text[:MAX_TEXT_CHARS]
    blocks = [{"locator": "L%d" % (i + 1), "text": ln}
              for i, ln in enumerate(text.splitlines()) if ln.strip()]
    return {"ok": True, "format": ext.lstrip("."), "text": text, "units": blocks,
            "extractor": "text-lines-v1", "fidelity": "exact"}


def _read_csv(data: bytes, *, ext: str, name: str) -> dict[str, Any]:
    raw = read_text_source(data, ext=".txt", name=name)
    if not raw.get("ok"):
        return raw
    text = raw["text"]
    sample = text[:8192]
    delim = ","
    try:
        delim = csv.Sniffer().sniff(sample, delimiters=",;\t|").delimiter
    except Exception:
        counts = {d: sample.count(d) for d in (",", ";", "\t", "|")}
        delim = max(counts, key=counts.get)
    rows: list[list[str]] = []
    try:
        for row in csv.reader(io.StringIO(text), delimiter=delim):
            rows.append(row)
    except Exception as exc:
        return {"ok": False, "format": "csv", "error": "E_CSV:%s" % str(exc)[:80],
                "extractor": "csv-v1", "fidelity": "exact", "units": [], "text": text}
    blocks = []
    for i, row in enumerate(rows, 1):
        blocks.append({"locator": "R%d" % i, "text": " | ".join(str(c) for c in row),
                       "row": i, "cells": row})
    return {"ok": True, "format": "csv",
            "text": "\n".join(b["text"] for b in blocks),
            "units": blocks, "rows": rows, "delimiter": delim,
            "extractor": "csv-v1", "fidelity": "exact"}


def _read_json(data: bytes, *, ext: str, name: str) -> dict[str, Any]:
    raw = read_text_source(data, ext=".txt", name=name)
    try:
        doc = json.loads(raw["text"])
    except Exception as exc:
        return {"ok": False, "format": "json", "error": "E_JSON:%s" % str(exc)[:80],
                "extractor": "json-v1", "fidelity": "exact", "units": [], "text": raw.get("text", "")}
    flat: list[dict[str, Any]] = []

    def walk(node: Any, path: str) -> None:
        if isinstance(node, dict):
            for k in node:
                walk(node[k], "%s.%s" % (path, k))
        elif isinstance(node, list):
            for i, v in enumerate(node):
                walk(v, "%s[%d]" % (path, i))
        else:
            flat.append({"path": path.lstrip("."), "value": node})

    walk(doc, "$")
    blocks = [{"locator": "J:%s" % f["path"], "text": "%s = %s" % (f["path"], f["value"]),
               "path": f["path"], "value": f["value"]} for f in flat]
    text = "\n".join(b["text"] for b in blocks)[:MAX_TEXT_CHARS]
    return {"ok": True, "format": "json", "text": text, "units": blocks, "flat": flat,
            "extractor": "json-v1", "fidelity": "exact"}


def _local(tag: Any) -> str:
    t = str(tag or "")
    return t.rsplit("}", 1)[-1]


def _iter_local(root: ET.Element, name: str):
    for el in root.iter():
        if _local(el.tag) == name:
            yield el


def _first_local(root: ET.Element, name: str) -> ET.Element | None:
    for el in _iter_local(root, name):
        return el
    return None


def _xlsx_by_openpyxl(data: bytes) -> dict[str, Any] | None:
    try:
        import openpyxl  # type: ignore
    except Exception:
        return None
    try:
        wb = openpyxl.load_workbook(io.BytesIO(data), data_only=True, read_only=True)
    except Exception:
        return None
    blocks: list[dict[str, Any]] = []
    try:
        for ws in wb.worksheets:
            for row in ws.iter_rows():
                for c in row:
                    if c.value is None:
                        continue
                    blocks.append({"locator": "%s!%s" % (ws.title, c.coordinate),
                                   "text": str(c.value), "sheet": ws.title,
                                   "cell": c.coordinate, "value": c.value})
    finally:
        try:
            wb.close()
        except Exception:
            pass
    return {"ok": True, "format": "xlsx", "text": "\n".join(b["text"] for b in blocks)[:MAX_TEXT_CHARS],
            "units": blocks, "extractor": "openpyxl-v1", "fidelity": "exact"}


def _xlsx_by_zipxml(data: bytes) -> dict[str, Any]:
    """Dependency-free xlsx reader (sheet XML + sharedStrings)."""
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except Exception as exc:
        return {"ok": False, "format": "xlsx", "error": "E_ZIP:%s" % str(exc)[:80],
                "extractor": "zipxml-v1", "fidelity": "exact", "units": [], "text": ""}
    with zf:
        names = set(zf.namelist())
        shared: list[str] = []
        if "xl/sharedStrings.xml" in names:
            try:
                root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
                for si in _iter_local(root, "si"):
                    shared.append("".join(t.text or "" for t in _iter_local(si, "t")))
            except Exception:
                shared = []
        # sheet name -> target part, in workbook order
        sheets: list[tuple[str, str]] = []
        try:
            wb = ET.fromstring(zf.read("xl/workbook.xml"))
            rels: dict[str, str] = {}
            if "xl/_rels/workbook.xml.rels" in names:
                rt = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
                for r in rt:
                    rels[r.get("Id") or ""] = r.get("Target") or ""
            for sh in _iter_local(wb, "sheet"):
                rid = ""
                for k, v in sh.attrib.items():
                    if k.endswith("}id"):
                        rid = v
                tgt = rels.get(rid, "")
                tgt = tgt.lstrip("/")
                if not tgt.startswith("xl/"):
                    tgt = "xl/" + tgt
                sheets.append((sh.get("name") or "Sheet%d" % (len(sheets) + 1), tgt))
        except Exception:
            sheets = []
        if not sheets:
            sheets = [("Sheet%d" % i, n) for i, n in enumerate(
                sorted(x for x in names if re.match(r"xl/worksheets/sheet\d+\.xml$", x)), 1)]
        blocks: list[dict[str, Any]] = []
        for sname, part in sheets:
            if part not in names:
                continue
            try:
                root = ET.fromstring(zf.read(part))
            except Exception:
                continue
            for c in _iter_local(root, "c"):
                ref = c.get("r") or ""
                t = c.get("t") or ""
                v = _first_local(c, "v")
                val: Any = None
                if t == "s" and v is not None:
                    try:
                        val = shared[int(v.text or "0")]
                    except Exception:
                        val = None
                elif t == "inlineStr":
                    val = "".join(x.text or "" for x in _iter_local(c, "t"))
                elif v is not None:
                    val = v.text
                    f = _num(val or "")
                    if f is not None:
                        val = f
                if val is None or val == "":
                    continue
                blocks.append({"locator": "%s!%s" % (sname, ref), "text": str(val),
                               "sheet": sname, "cell": ref, "value": val})
    return {"ok": True, "format": "xlsx", "text": "\n".join(b["text"] for b in blocks)[:MAX_TEXT_CHARS],
            "units": blocks, "extractor": "zipxml-v1", "fidelity": "exact"}


def _read_xlsx(data: bytes, *, ext: str, name: str, prefer_stdlib: bool = False) -> dict[str, Any]:
    got = None if prefer_stdlib else _xlsx_by_openpyxl(data)
    if got is None:
        got = _xlsx_by_zipxml(data)
    return got


_W = "{http://schemas.openxmlformats.org/wordprocessingml/2006/main}"


def _read_docx(data: bytes, *, ext: str, name: str) -> dict[str, Any]:
    """Dependency-free docx reader: paragraphs and table cells in document order."""
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except Exception as exc:
        return {"ok": False, "format": "docx", "error": "E_ZIP:%s" % str(exc)[:80],
                "extractor": "docx-zipxml-v1", "fidelity": "exact", "units": [], "text": ""}
    with zf:
        try:
            root = ET.fromstring(zf.read("word/document.xml"))
        except Exception as exc:
            return {"ok": False, "format": "docx", "error": "E_XML:%s" % str(exc)[:80],
                    "extractor": "docx-zipxml-v1", "fidelity": "exact", "units": [], "text": ""}
    body = root.find(_W + "body")
    blocks: list[dict[str, Any]] = []
    p_i = 0
    t_i = 0

    def para_text(p: ET.Element) -> str:
        return "".join(t.text or "" for t in p.iter(_W + "t"))

    def walk(node: ET.Element) -> None:
        nonlocal p_i, t_i
        for child in list(node):
            tag = child.tag
            if tag == _W + "p":
                p_i += 1
                txt = para_text(child)
                if txt.strip():
                    blocks.append({"locator": "p%d" % p_i, "text": txt, "para": p_i})
            elif tag == _W + "tbl":
                t_i += 1
                for ri, tr in enumerate(child.findall(_W + "tr"), 1):
                    for ci, tc in enumerate(tr.findall(_W + "tc"), 1):
                        txt = " ".join(para_text(p) for p in tc.findall(_W + "p")).strip()
                        if txt:
                            blocks.append({"locator": "tbl%d!r%dc%d" % (t_i, ri, ci),
                                           "text": txt, "table": t_i, "row": ri, "col": ci})
            elif tag in (_W + "sdt", _W + "sdtContent"):
                walk(child)

    if body is not None:
        walk(body)
    return {"ok": True, "format": "docx", "text": "\n".join(b["text"] for b in blocks)[:MAX_TEXT_CHARS],
            "units": blocks, "extractor": "docx-zipxml-v1", "fidelity": "exact"}


def _pdf_unescape(s: str) -> str:
    out = []
    i = 0
    while i < len(s):
        ch = s[i]
        if ch == "\\" and i + 1 < len(s):
            nxt = s[i + 1]
            if nxt in "()\\":
                out.append(nxt)
                i += 2
            elif nxt == "n":
                out.append("\n")
                i += 2
            elif nxt == "r":
                out.append("\r")
                i += 2
            elif nxt == "t":
                out.append("\t")
                i += 2
            elif nxt.isdigit():
                oct_digits = s[i + 1:i + 4]
                m = re.match(r"[0-7]{1,3}", oct_digits)
                if m:
                    out.append(chr(int(m.group(0), 8)))
                    i += 1 + len(m.group(0))
                else:
                    i += 1
            else:
                i += 2
        else:
            out.append(ch)
            i += 1
    return "".join(out)


def _pdf_text_from_stream(stream: str) -> str:
    """Extract text-showing operators from one decoded content stream."""
    pieces: list[str] = []
    for m in re.finditer(r"\((?:\\.|[^\\()])*\)\s*(?:Tj|TJ|')|\[(?:[^\[\]\\]|\\.)*\]\s*TJ", stream):
        chunk = m.group(0)
        texts = re.findall(r"\((?:\\.|[^\\()])*\)", chunk)
        s = "".join(_pdf_unescape(t[1:-1]) for t in texts)
        pieces.append(s)
        if chunk.rstrip().endswith("'") or re.search(r"\)\s*'", chunk):
            pieces.append("\n")
    return "".join(pieces)


def _pdf_by_pypdf(data: bytes) -> dict[str, Any] | None:
    """Page-accurate text extraction with pypdf when the library is installed."""
    try:
        from pypdf import PdfReader  # type: ignore
    except Exception:
        return None
    try:
        reader = PdfReader(io.BytesIO(data))
    except Exception:
        return None
    blocks: list[dict[str, Any]] = []
    try:
        for i, page in enumerate(reader.pages, 1):
            txt = page.extract_text() or ""
            if txt.strip():
                blocks.append({"locator": "p%d" % i, "text": txt, "page": i})
    except Exception:
        return None
    if not blocks:
        return {"ok": False, "format": "pdf", "error": "E_PDF_NO_TEXT_LAYER",
                "extractor": "pypdf-v1", "fidelity": "structured",
                "units": [], "text": ""}
    return {"ok": True, "format": "pdf",
            "text": "\n".join(b["text"] for b in blocks)[:MAX_TEXT_CHARS],
            "units": blocks, "extractor": "pypdf-v1", "fidelity": "structured"}


def _read_pdf(data: bytes) -> dict[str, Any]:
    """PDF text layer: pypdf (page locators) when available, else FlateDecode."""
    if b"/Encrypt" in data[:200000]:
        return {"ok": False, "format": "pdf", "error": "E_PDF_ENCRYPTED",
                "extractor": "pdf-flate-v1", "fidelity": "approx", "units": [], "text": ""}
    rich = _pdf_by_pypdf(data)
    if rich is not None:
        return rich
    blocks: list[dict[str, Any]] = []
    for si, m in enumerate(re.finditer(rb"stream\r?\n(.*?)\r?\nendstream", data, re.S), 1):
        raw = m.group(1)
        try:
            dec = zlib.decompress(raw)
        except Exception:
            continue
        try:
            stream = dec.decode("latin1")
        except Exception:
            continue
        txt = _pdf_text_from_stream(stream)
        if txt.strip():
            blocks.append({"locator": "s%d" % si, "text": txt, "stream": si})
    text = "\n".join(b["text"] for b in blocks)[:MAX_TEXT_CHARS]
    return {"ok": bool(blocks), "format": "pdf", "text": text, "units": blocks,
            "extractor": "pdf-flate-v1", "fidelity": "approx",
            "error": "" if blocks else "E_PDF_NO_TEXT_LAYER"}


def _dxf_pairs(text: str) -> list[tuple[int, str]]:
    lines = text.splitlines()
    out: list[tuple[int, str]] = []
    for i in range(0, len(lines) - 1, 2):
        code = lines[i].strip()
        if not code or not re.fullmatch(r"-?\d+", code):
            continue
        out.append((int(code), lines[i + 1].rstrip()))
    return out


def _read_dxf(data: bytes, *, ext: str, name: str) -> dict[str, Any]:
    raw = read_text_source(data, ext=".txt", name=name)
    if not raw.get("ok"):
        return raw
    text = raw["text"]
    pairs = _dxf_pairs(text)
    blocks: list[dict[str, Any]] = []
    in_entities = False
    cur: dict[int, list[str]] = {}
    def flush() -> None:
        nonlocal cur
        if not cur:
            return
        kind = (cur.get(0) or [""])[0].strip().upper()
        if kind in ("TEXT", "MTEXT", "DIMENSION", "LINE", "CIRCLE", "LWPOLYLINE", "INSERT", "ARC"):
            body = []
            if kind in ("TEXT", "MTEXT"):
                body = cur.get(1) or []
            elif kind in ("DIMENSION",):
                body = cur.get(1) or []
                if not body:
                    body = cur.get(42) or []
            elif kind == "INSERT":
                body = cur.get(2) or []
            loc = "ent%d" % (len(blocks) + 1)
            txt = " ".join(body).strip() or kind
            blocks.append({"locator": loc, "text": "%s %s" % (kind, txt), "entity": kind,
                           "layer": (cur.get(8) or [""])[0]})
        cur = {}
    for code, val in pairs:
        if code == 0:
            flush()
            if val.strip().upper() == "ENDSEC":
                in_entities = False
                continue
            if in_entities:
                cur = {0: [val]}
            continue
        if code == 2 and val.strip().upper() == "ENTITIES":
            in_entities = True
            continue
        if in_entities and cur is not None:
            cur.setdefault(code, []).append(val.strip())
    flush()
    return {"ok": True, "format": "dxf", "text": "\n".join(b["text"] for b in blocks)[:MAX_TEXT_CHARS],
            "units": blocks, "extractor": "dxf-groupcode-v1", "fidelity": "exact"}


# --- IFC / STEP ------------------------------------------------------------
_IFC_ENTITY_RE = re.compile(r"#(\d+)\s*=\s*([A-Za-z][A-Za-z0-9_]*)\s*\(", re.M)


_STEP_STMT_RE = re.compile(r"#(\d+)\s*=\s*([A-Za-z][A-Za-z0-9_]*)\s*\(")


def split_step_entities(text: str) -> list[dict[str, Any]]:
    """Split an ISO-10303-21 DATA section into statements (quote/paren aware)."""
    ents: list[dict[str, Any]] = []
    i = 0
    n = len(text)
    while i < n:
        m = _STEP_STMT_RE.search(text, i)
        if not m:
            break
        j = m.end() - 1  # at '('
        depth = 0
        in_str = False
        k = j
        while k < n:
            ch = text[k]
            if in_str:
                if ch == "'":
                    if k + 1 < n and text[k + 1] == "'":
                        k += 2
                        continue
                    in_str = False
            elif ch == "'":
                in_str = True
            elif ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    break
            k += 1
        body = text[j:k + 1] if k < n else text[j:]
        line = text.count("\n", 0, m.start()) + 1
        ents.append({"id": int(m.group(1)), "class": m.group(2).upper(),
                     "args": body, "line": line, "raw": text[m.start():k + 1]})
        i = k + 1 if k > m.start() else m.end()
    return ents


def _split_args(args: str) -> list[str]:
    """Split a STEP argument list at top level (quotes/parens aware)."""
    s = args.strip()
    if s.startswith("(") and s.endswith(")"):
        s = s[1:-1]
    out: list[str] = []
    buf: list[str] = []
    depth = 0
    in_str = False
    i = 0
    while i < len(s):
        ch = s[i]
        if in_str:
            buf.append(ch)
            if ch == "'":
                if i + 1 < len(s) and s[i + 1] == "'":
                    buf.append("'")
                    i += 2
                    continue
                in_str = False
            i += 1
            continue
        if ch == "'":
            in_str = True
            buf.append(ch)
        elif ch in "([":
            depth += 1
            buf.append(ch)
        elif ch in ")]":
            depth -= 1
            buf.append(ch)
        elif ch == "," and depth == 0:
            out.append("".join(buf).strip())
            buf = []
        else:
            buf.append(ch)
        i += 1
    if "".join(buf).strip():
        out.append("".join(buf).strip())
    return out


def _refs_in(args: str) -> list[int]:
    return [int(x) for x in re.findall(r"#(\d+)", args)]


def _read_ifc(data: bytes, *, ext: str, name: str) -> dict[str, Any]:
    text = data.decode("latin1", "replace")[:4_000_000]
    if not re.match(r"\s*ISO-10303-21\s*;", text):
        return {"ok": False, "format": "ifc", "error": "E_IFC_NO_HEADER",
                "extractor": "step-v1", "fidelity": "exact", "units": [], "text": text}
    ents = split_step_entities(text)
    blocks = []
    for e in ents:
        blocks.append({"locator": "#%d" % e["id"], "text": "#%d=%s%s" % (e["id"], e["class"], e["args"]),
                       "entity_id": e["id"], "entity": e["class"]})
    return {"ok": bool(ents), "format": "ifc", "text": "\n".join(b["text"] for b in blocks)[:MAX_TEXT_CHARS],
            "units": blocks, "entities": ents, "extractor": "step-v1", "fidelity": "exact",
            "error": "" if ents else "E_IFC_NO_ENTITIES"}


def extract_source(data: bytes, *, name: str, prefer_stdlib: bool = False) -> dict[str, Any]:
    ext = _ext(name)
    if ext in _PDF_EXTS:
        return _read_pdf(data)
    if ext in (".xlsx", ".xlsm"):
        return _read_xlsx(data, ext=ext, name=name, prefer_stdlib=prefer_stdlib)
    if ext in _DOC_EXTS:
        return _read_docx(data, ext=ext, name=name)
    if ext in _TABLE_EXTS:
        return _read_csv(data, ext=ext, name=name)
    if ext in _JSON_EXTS:
        return _read_json(data, ext=ext, name=name)
    if ext in _DRAWING_EXTS:
        return _read_dxf(data, ext=ext, name=name)
    if ext in _IFC_EXTS:
        return _read_ifc(data, ext=ext, name=name)
    if ext == ".doc":
        return {"ok": False, "format": "doc", "error": "E_LEGACY_DOC",
                "extractor": "none", "fidelity": "none", "units": [],
                "text": ""}
    if ext in _TEXT_EXTS or ext == "":
        return read_text_source(data, ext=ext or ".txt", name=name)
    return {"ok": False, "format": ext.lstrip("."), "error": "E_FORMAT_UNSUPPORTED",
            "extractor": "none", "fidelity": "none", "units": [], "text": ""}


# ---------------------------------------------------------------------------
# 2. record extraction (numbers+units, dates, identifiers, table cells)
# ---------------------------------------------------------------------------
def _label_before(text: str, pos: int, width: int = 64) -> str:
    frag = text[max(0, pos - width):pos]
    frag = frag.strip()
    if not frag:
        return ""
    toks = re.findall(r"[A-Za-z][A-Za-z0-9/'\-]*|[\u4e00-\u9fff]{2,}", frag)
    toks = [t for t in toks if t.lower() not in _STOP]
    return " ".join(toks[-4:])


def _unit_info(unit: str) -> dict[str, Any]:
    u = unit.strip().lower()
    dim, factor, si = _UNITS.get(u, ("", 1.0, u))
    return {"unit": unit.strip(), "dimension": dim, "factor": factor, "unit_si": si}


def extract_records(text: str, *, sid: str, path: str, locator: str,
                    extractor: str, fidelity: str = "exact",
                    key_hint: str = "", limit: int = 400) -> list[dict[str, Any]]:
    """Numbers with units, dates and identifiers from one addressable block."""
    recs: list[dict[str, Any]] = []
    t = text or ""
    for m in _VALUE_RE.finditer(t):
        num = _num(m.group(1))
        if num is None:
            continue
        info = _unit_info(m.group(2))
        key = _norm_key(key_hint) if key_hint else _norm_key(_label_before(t, m.start()))
        recs.append({
            "sid": sid, "path": path, "locator": locator,
            "kind": "quantity" if info["dimension"] else "number",
            "key": key, "value": num, "unit": info["unit"],
            "dimension": info["dimension"], "unit_si": info["unit_si"],
            "si_value": num * info["factor"],
            "raw": _short(m.group(0), 60), "extractor": extractor,
            "fidelity": fidelity,
        })
        if len(recs) >= limit:
            break
    for rx in _DATE_RES:
        for m in rx.finditer(t):
            g = m.groups()
            y = mo = d = 0
            if rx is _DATE_RES[0] or rx is _DATE_RES[3]:
                y, mo, d = int(g[0]), int(g[1]), int(g[2])
            elif rx is _DATE_RES[1]:
                d, mo, y = int(g[0]), _MONTHS.get(g[1].title()[:3], 0), int(g[2])
            else:
                mo, d, y = _MONTHS.get(g[0].title()[:3], 0), int(g[1]), int(g[2])
            if not (1 <= mo <= 12 and 1 <= d <= 31 and 1900 <= y <= 2100):
                continue
            recs.append({"sid": sid, "path": path, "locator": locator, "kind": "date",
                         "key": _norm_key(_label_before(t, m.start())) or "date",
                         "value": "%04d-%02d-%02d" % (y, mo, d), "unit": "",
                         "dimension": "", "unit_si": "", "si_value": None,
                         "raw": m.group(0), "extractor": extractor, "fidelity": fidelity})
    if len(recs) < limit:
        for m in _ID_RE.finditer(t):
            tok = m.group(1)
            if re.fullmatch(r"\d+", tok) or len(tok) < 5:
                continue
            recs.append({"sid": sid, "path": path, "locator": locator, "kind": "identifier",
                         "key": _norm_key(_label_before(t, m.start())) or "identifier",
                         "value": tok, "unit": "", "dimension": "", "unit_si": "",
                         "si_value": None, "raw": tok, "extractor": extractor,
                         "fidelity": fidelity})
            if len(recs) >= limit:
                break
    return recs


def _records_from_tables(src: dict[str, Any], *, sid: str, path: str) -> list[dict[str, Any]]:
    """Header-aware records: `Thickness (mm)` header + numeric cells below."""
    rows = src.get("rows")
    recs: list[dict[str, Any]] = []
    if rows:
        if not rows:
            return recs
        header = [str(c) for c in rows[0]]
        keys: list[tuple[str, dict[str, Any]]] = []
        for h in header:
            m = _HEADER_UNIT_RE.match(h or "")
            if m:
                keys.append((_norm_key(m.group(1)) or "value", _unit_info(m.group(2))))
            else:
                keys.append((_norm_key(h), {}))
        for ri, row in enumerate(rows[1:], 2):
            for ci, cell in enumerate(row):
                if ci >= len(keys):
                    break
                key, info = keys[ci]
                num = _num(str(cell).replace("%", "")) if isinstance(cell, str) else None
                if num is None or not key:
                    continue
                if not info:
                    continue
                recs.append({"sid": sid, "path": path,
                             "locator": "%s#R%dc%d" % (path, ri, ci + 1),
                             "kind": "quantity", "key": key, "value": num,
                             "unit": info["unit"], "dimension": info["dimension"],
                             "unit_si": info["unit_si"], "si_value": num * info["factor"],
                             "raw": _short("%s %s" % (cell, info["unit"]), 60),
                             "extractor": "table-header-v1", "fidelity": "exact"})
        return recs
    # xlsx/docx blocks: a header cell such as `Width (m)` sets the unit for the
    # whole column, then every numeric cell below it becomes a record.
    blocks = src.get("units") or []
    sheet_cols: dict[tuple[str, str], tuple[str, dict[str, Any]]] = {}
    cells: list[dict[str, Any]] = []
    for b in blocks:
        cell = str(b.get("cell") or "")
        m = re.fullmatch(r"([A-Z]+)(\d+)", cell)
        if not m or "sheet" not in b:
            continue
        cells.append(b)
        hm = _HEADER_UNIT_RE.match(str(b.get("text") or ""))
        if hm:
            sheet_cols.setdefault((str(b["sheet"]), m.group(1)),
                                  (_norm_key(hm.group(1)) or "value", _unit_info(hm.group(2))))
    for b in cells:
        cm = re.fullmatch(r"([A-Z]+)(\d+)", str(b.get("cell")))
        if not cm:
            continue
        info_pair = sheet_cols.get((str(b.get("sheet")), cm.group(1)))
        if not info_pair:
            continue
        key, info = info_pair
        raw = str(b.get("text") or "")
        if _HEADER_UNIT_RE.match(raw):
            continue
        num = _num(raw.replace("%", ""))
        if num is None:
            continue
        recs.append({"sid": sid, "path": path,
                     "locator": "%s#%s" % (path, b["locator"]), "kind": "quantity",
                     "key": key, "value": num, "unit": info["unit"],
                     "dimension": info["dimension"], "unit_si": info["unit_si"],
                     "si_value": num * info["factor"], "raw": _short(raw, 60),
                     "extractor": "table-header-v1", "fidelity": "exact"})
    return recs


# ---------------------------------------------------------------------------
# 3. EvidenceIR builder
# ---------------------------------------------------------------------------
def _walk_files(workdir: str, exclude: set[str]) -> list[str]:
    out: list[str] = []
    root = os.path.realpath(workdir)
    for d, dirs, files in os.walk(root):
        dirs[:] = sorted(x for x in dirs if x not in _SKIP_DIRS and not x.startswith("."))
        for fn in sorted(files):
            full = os.path.join(d, fn)
            if full in exclude or fn in _SKIP_BASENAMES:
                continue
            if os.path.islink(full) or not os.path.isfile(full):
                continue
            out.append(full)
            if len(out) >= MAX_FILES:
                return out
    return out


def build_evidence_ir(workdir: str, *, spec: dict[str, Any] | None = None,
                      instruction: str = "", exclude_paths: Iterable[str] = (),
                      prefer_stdlib: bool = False) -> dict[str, Any]:
    """Scan task inputs under `workdir` and build the deterministic EvidenceIR."""
    spec = spec or {}
    errors: list[dict[str, str]] = []
    gaps: list[dict[str, Any]] = []
    sources: list[dict[str, Any]] = []
    records: list[dict[str, Any]] = []
    texts: list[tuple[dict[str, Any], str]] = []
    exclude: set[str] = set()
    for p in exclude_paths or ():
        if not p:
            continue
        exclude.add(os.path.realpath(str(p)))
        exclude.add(os.path.realpath(os.path.join(workdir, str(p))))
    for d in (spec.get("deliverables") or []):
        nm = d.get("path") or d.get("name")
        if nm:
            exclude.add(os.path.realpath(os.path.join(workdir, str(nm))))
    arch = spec.get("archive") or spec.get("archive_path")
    if arch:
        exclude.add(os.path.realpath(os.path.join(workdir, str(arch))))

    total = 0
    caps: dict[str, int] = {}
    files = _walk_files(workdir, exclude)
    for full in files:
        rel = os.path.relpath(full, os.path.realpath(workdir)).replace(os.sep, "/")
        ext = _ext(rel)
        try:
            size = os.path.getsize(full)
        except OSError:
            continue
        if size > MAX_FILE_BYTES:
            gaps.append({"code": "E_FILE_TOO_LARGE", "path": rel,
                         "detail": "file %d B exceeds per-file cap %d B" % (size, MAX_FILE_BYTES)})
            continue
        total += size
        if total > MAX_TOTAL_BYTES:
            gaps.append({"code": "E_TOTAL_CAP", "path": rel,
                         "detail": "total bytes cap %d reached; remaining files unscanned" % MAX_TOTAL_BYTES})
            break
        try:
            with open(full, "rb") as fh:
                data = fh.read()
        except OSError as exc:
            gaps.append({"code": "E_READ_FAILED", "path": rel, "detail": str(exc)[:120]})
            continue
        src = extract_source(data, name=rel, prefer_stdlib=prefer_stdlib)
        sid = "S%02d" % (len(sources) + 1)
        rec = {
            "sid": sid, "path": rel, "ext": ext, "size": size,
            "sha256": hashlib.sha256(data).hexdigest(),
            "format": src.get("format") or ext.lstrip("."),
            "extractor": src.get("extractor") or "none",
            "fidelity": src.get("fidelity") or "none",
            "ok": bool(src.get("ok")),
            "error": src.get("error") or "",
            "blocks": len(src.get("units") or []),
        }
        sources.append(rec)
        caps[rec["extractor"]] = caps.get(rec["extractor"], 0) + 1
        if not src.get("ok"):
            gaps.append({"code": src.get("error") or "E_EXTRACT_FAILED", "path": rel,
                         "detail": "extractor=%s fidelity=%s" % (rec["extractor"], rec["fidelity"])})
            continue
        texts.append((rec, src.get("text") or ""))
        # addressable blocks -> records
        for b in src.get("units") or []:
            if len(records) >= MAX_RECORDS:
                break
            loc = "%s#%s" % (rel, b.get("locator") or "?")
            key_hint = ""
            if b.get("cell") and b.get("sheet"):
                key_hint = ""
            records.extend(extract_records(str(b.get("text") or ""), sid=sid, path=rel,
                                           locator=loc, extractor=rec["extractor"],
                                           fidelity=rec["fidelity"], key_hint=key_hint))
        if len(records) < MAX_RECORDS:
            records.extend(_records_from_tables(src, sid=sid, path=rel))
        if len(records) >= MAX_RECORDS:
            gaps.append({"code": "E_RECORD_CAP", "path": "",
                         "detail": "record cap %d reached; later records truncated" % MAX_RECORDS})
            break

    # stable ids + de-duplication (same locator/kind/key/value/unit)
    seen: set[tuple[Any, ...]] = set()
    deduped: list[dict[str, Any]] = []
    for r in records:
        sig = (r.get("path"), r.get("locator"), r.get("kind"), r.get("key"),
               str(r.get("value")), r.get("unit"))
        if sig in seen:
            continue
        seen.add(sig)
        deduped.append(r)
    records = deduped[:MAX_RECORDS]
    for i, r in enumerate(records, 1):
        r["rid"] = "R%04d" % i

    conflicts = _detect_conflicts(records)
    coverage = _coverage(spec, texts, records, sources)
    for ob in coverage["by_obligation"]:
        if ob["status"] == "quote_missing":
            gaps.append({"code": "EVIDENCE_QUOTE_NOT_FOUND", "path": "",
                         "detail": "obligation %s quote not found in any source: %s" % (
                             ob["id"], _short(ob.get("quote"), 100))})
    if not records and sources:
        gaps.append({"code": "E_NO_NUMERIC_EVIDENCE", "path": "",
                     "detail": "no numeric/date/identifier record extracted from %d source(s)" % len(sources)})
    status = "built" if sources and records else ("empty" if not sources else "partial")
    ir = {
        "schema_version": CFEC_EVIDENCE_SCHEMA,
        "builder": "cfec-evidence-deterministic-v1",
        "status": status,
        "sources": sources,
        "records": records,
        "conflicts": conflicts[:MAX_CONFLICTS],
        "gaps": gaps[:MAX_GAPS],
        "coverage": coverage,
        "capabilities": {k: v for k, v in sorted(caps.items())},
        "stats": {
            "sources": len(sources),
            "sources_ok": sum(1 for s in sources if s["ok"]),
            "records": len(records),
            "quantities": sum(1 for r in records if r["kind"] == "quantity"),
            "dates": sum(1 for r in records if r["kind"] == "date"),
            "identifiers": sum(1 for r in records if r["kind"] == "identifier"),
            "dimensions": len({r["dimension"] for r in records if r.get("dimension")}),
            "conflicts": len(conflicts),
            "gaps": len(gaps),
            "bytes_scanned": total,
            "obligations_total": coverage["obligations_total"],
            "obligations_supported": coverage["obligations_supported"],
        },
        "errors": errors,
        "notes": {
            "deterministic": True,
            "model_used": False,
            "network_used": False,
            "task_name_branches": 0,
            "pdf_text_approx": any(s["extractor"].startswith("pdf-") for s in sources),
            "empty_extraction_is_explicit": status != "built",
        },
    }
    ir["ir_sha256"] = _ir_sha256(ir)
    return ir


def _detect_conflicts(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_key: dict[str, list[dict[str, Any]]] = {}
    for r in records:
        if r["kind"] != "quantity" or not r.get("key"):
            continue
        by_key.setdefault(r["key"], []).append(r)
    out: list[dict[str, Any]] = []
    for key, rs in sorted(by_key.items()):
        paths = {r["path"] for r in rs}
        if len(paths) < 2:
            continue
        dims = {r["dimension"] for r in rs}
        vals = [r for r in rs if r.get("si_value") is not None]
        if len(dims) > 1:
            out.append({
                "key": key, "kind": "unit_dimension_mismatch",
                "detail": "same label `%s` carries %s across %s" % (
                    key, "/".join(sorted(dims)), ", ".join(sorted(paths)[:4])),
                "values": [{"value": r["value"], "unit": r["unit"], "path": r["path"],
                            "locator": r["locator"]} for r in vals[:6]],
            })
            continue
        if len(vals) < 2:
            continue
        lo = min(v["si_value"] for v in vals)
        hi = max(v["si_value"] for v in vals)
        if hi - lo <= max(abs(hi) * 0.005, 1e-12):
            continue
        out.append({
            "key": key, "kind": "value_mismatch",
            "detail": "`%s` differs across sources: %.6g..%.6g %s (n=%d)" % (
                key, lo, hi, vals[0]["unit_si"], len(vals)),
            "values": [{"value": r["value"], "unit": r["unit"], "si_value": r["si_value"],
                        "path": r["path"], "locator": r["locator"]} for r in vals[:6]],
        })
    return out


_DELIVERABLE_CLAUSE_RE = re.compile(
    r"`|\.(?:docx|xlsx|xlsm|csv|json|ifc|dxf|pdf|zip|py|txt|md|html|yaml|yml)\b", re.I)


def _coverage(spec: dict[str, Any], texts: list[tuple[dict[str, Any], str]],
              records: list[dict[str, Any]], sources: list[dict[str, Any]]) -> dict[str, Any]:
    obs = spec.get("obligations") or []
    by: list[dict[str, Any]] = []
    supported = 0
    for ob in obs:
        quote = str(ob.get("source_quote") or "").strip()
        entry = {"id": ob.get("id"), "quote": _short(quote, 160), "status": "no_quote",
                 "support": []}
        if quote and (_DELIVERABLE_CLAUSE_RE.search(quote)
                      or "section titled" in quote.lower()):
            # A file/section clause is a format instruction, not a source fact.
            entry["status"] = "not_applicable"
        elif quote:
            needle = re.sub(r"\s+", " ", quote).lower()
            hit = None
            for src, text in texts:
                idx = re.sub(r"\s+", " ", text).lower().find(needle[:120])
                if idx >= 0:
                    hit = src
                    line = text.count("\n", 0, idx) + 1
                    entry["support"].append({"sid": src["sid"], "path": src["path"],
                                             "locator": "L%d" % line})
                    break
            if hit is None:
                # fall back to token overlap on extracted keys/values
                toks = [w for w in re.findall(r"[a-z]{4,}|[\u4e00-\u9fff]{2,}", needle)][:8]
                for r in records:
                    if toks and sum(1 for t in toks if t in (r.get("key") or "")) >= max(1, len(toks) // 2):
                        entry["support"].append({"sid": r["sid"], "path": r["path"],
                                                 "locator": r["locator"], "rid": r["rid"]})
                        hit = {"path": r["path"]}
                        break
            entry["status"] = "supported" if hit else "quote_missing"
        if entry["status"] == "supported":
            supported += 1
        by.append(entry)
    return {"obligations_total": len(obs), "obligations_supported": supported,
            "by_obligation": by}


def evidence_digest(ir: dict[str, Any], max_chars: int = 2000,
                    max_items: int = 12) -> str:
    """Compact worker-facing digest of the evidence register (deterministic)."""
    if not ir or ir.get("status") == "failed" or not ir.get("sources"):
        return ""
    st = ir.get("stats") or {}
    lines = ["[harness CFEC evidence] EvidenceIR built from task inputs: "
             "%d source(s), %d record(s) (%d quantities), %d conflict(s), %d gap(s)." % (
                 st.get("sources", 0), st.get("records", 0), st.get("quantities", 0),
                 st.get("conflicts", 0), st.get("gaps", 0))]
    srcs = ir.get("sources") or []
    if srcs:
        lines.append("Sources (cite by path#locator):")
        for s in srcs[:10]:
            lines.append("- `%s` [%s, %s, %s]" % (
                s["path"], s["format"], s["extractor"], "ok" if s["ok"] else s["error"]))
    recs = [r for r in (ir.get("records") or [])
            if r["kind"] == "quantity"][:max(1, int(max_items))]
    if recs:
        lines.append("Key quantities (as written -> SI, locator):")
        for r in recs:
            lines.append("- %s = %s %s -> %s %s @ `%s`" % (
                r.get("key") or "(unlabelled)", r["value"], r["unit"],
                ("%.6g" % r["si_value"]) if r.get("si_value") is not None else "-",
                r["unit_si"], r["locator"]))
    for c in (ir.get("conflicts") or [])[:4]:
        lines.append("CONFLICT [%s] %s" % (c["kind"], _short(c["detail"], 160)))
    for g in (ir.get("gaps") or [])[:4]:
        lines.append("GAP [%s] %s %s" % (g.get("code"), g.get("path") or "", _short(g.get("detail"), 100)))
    lines.append(
        "Rules: reuse these values with their `source_locator`; never retype a guide/table; "
        "if a needed value is absent or conflicting, state the gap instead of inventing a number.")
    return "\n".join(lines)[:max_chars]


def render_evidence_prompt(ir: dict[str, Any], max_items: int = 12,
                           max_chars: int = 4000) -> str:
    """Worker-facing digest (handoff name for `evidence_digest`)."""
    return evidence_digest(ir, max_chars=max_chars, max_items=max_items)


def lookup(ir: dict[str, Any], query: str, limit: int = 20) -> dict[str, Any]:
    """Find records by key, unit, entity id or locator substring (deterministic)."""
    q = re.sub(r"\s+", " ", str(query or "").strip().lower())
    if not q:
        return {"query": query, "records": [], "sources": []}
    hits = []
    for r in (ir or {}).get("records") or []:
        hay = " ".join(str(r.get(k) or "") for k in
                       ("key", "unit", "value", "locator", "path", "kind")).lower()
        if q in hay:
            hits.append(r)
        if len(hits) >= limit:
            break
    srcs = [s for s in (ir or {}).get("sources") or []
            if q in str(s.get("path") or "").lower()][:6]
    return {"query": query, "records": hits, "sources": srcs}


def _ir_sha256(ir: dict[str, Any]) -> str:
    body = {k: v for k, v in (ir or {}).items() if k != "ir_sha256"}
    return hashlib.sha256(json.dumps(body, sort_keys=True, ensure_ascii=False)
                          .encode("utf-8", "replace")).hexdigest()


def build_from_evidence(ir: dict[str, Any], spec: dict[str, Any] | None = None, *,
                        workdir: str = "", overwrite: bool = False) -> dict[str, Any]:
    """Emit generic, evidence-derived artifacts by code (never task answers).

    Produces an evidence register (one row per record with its locator) and, for
    IFC deliverables, a schema-clean model from IR table values when available.
    Content deliverables stay with the worker; this only removes manual retyping.
    """
    spec = spec or {}
    created: list[dict[str, Any]] = []
    errors: list[str] = []
    reg = os.path.join("evidence", "evidence_register.csv")
    try:
        rows = [[r["rid"], r["kind"], r["key"], r["value"], r["unit"],
                 r.get("si_value"), r.get("unit_si"), r["path"], r["locator"]]
                for r in (ir or {}).get("records") or []]
        res = write_csv(reg, ["rid", "kind", "key", "value", "unit", "si_value",
                              "unit_si", "source_path", "source_locator"], rows,
                        workdir=workdir, overwrite=overwrite)
        (created if res.get("ok") else errors).append(res if res.get("ok") else res.get("error"))
    except Exception as exc:  # pragma: no cover - defensive
        errors.append("E_BUILD_REGISTER: %s" % str(exc)[:160])
    for d in spec.get("deliverables") or []:
        if str(d.get("ext")) != ".ifc":
            continue
        widths = [float(r["si_value"]) for r in (ir or {}).get("records") or []
                  if r.get("kind") == "quantity" and r.get("dimension") == "length"
                  and r.get("si_value") is not None]
        elems = []
        for i in range(min(3, len(widths))):
            elems.append({"name": "Evidence element %d" % (i + 1),
                          "width_m": max(widths[i], 0.05), "height_m": 1.0,
                          "depth_m": 0.2})
        text = build_minimal_ifc(elements=elems, name="EvidenceModel")
        res = write_ifc(d.get("path") or d.get("name") or "model.ifc", text,
                        workdir=workdir, overwrite=overwrite)
        (created if res.get("ok") else errors).append(res if res.get("ok") else res.get("error"))
    return {"ok": not errors, "created": created, "errors": errors,
            "builder_used": bool(created), "model_used": False}


# ---------------------------------------------------------------------------
# 4. deterministic deliverable writers (code-generated artifacts)
# ---------------------------------------------------------------------------
def _safe_path(path: str, workdir: str) -> str:
    if not workdir:
        # No sandbox root given: the caller owns the absolute path.
        return os.path.realpath(path)
    root = os.path.realpath(workdir)
    full = os.path.realpath(os.path.join(root, path))
    if not (full == root or full.startswith(root + os.sep)):
        raise ValueError("E_PATH_ESCAPE: %s escapes workdir" % path)
    return full


def _guard_write(path: str, workdir: str, overwrite: bool) -> tuple[str | None, str | None]:
    try:
        full = _safe_path(path, workdir)
    except ValueError as exc:
        return None, str(exc)
    if os.path.exists(full) and not overwrite:
        return None, "E_EXISTS: %s already exists (overwrite=False)" % path
    parent = os.path.dirname(full)
    if parent:
        os.makedirs(parent, exist_ok=True)
    return full, None


def write_csv(path: str, headers: list[str], rows: list[list[Any]], *,
              workdir: str = "", overwrite: bool = False) -> dict[str, Any]:
    full, err = _guard_write(path, workdir, overwrite)
    if err:
        return {"ok": False, "path": path, "error": err}
    with open(full, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(headers)
        for r in rows:
            w.writerow(r)
    return {"ok": True, "path": path, "bytes": os.path.getsize(full),
            "sha256": _file_sha(full), "format": "csv"}


def write_json(path: str, obj: Any, *, workdir: str = "", overwrite: bool = False) -> dict[str, Any]:
    full, err = _guard_write(path, workdir, overwrite)
    if err:
        return {"ok": False, "path": path, "error": err}
    with open(full, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2, sort_keys=True)
        fh.write("\n")
    return {"ok": True, "path": path, "bytes": os.path.getsize(full),
            "sha256": _file_sha(full), "format": "json"}


def _file_sha(full: str) -> str:
    h = hashlib.sha256()
    with open(full, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _col(i: int) -> str:
    s = ""
    i += 1
    while i:
        i, r = divmod(i - 1, 26)
        s = chr(65 + r) + s
    return s


def _xml_escape(s: Any) -> str:
    return (str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            .replace('"', "&quot;"))


def _xlsx_bytes(sheets: list[dict[str, Any]]) -> bytes:
    """Minimal but valid xlsx (inline strings, numbers, multiple sheets)."""
    ns = 'xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"'
    rel_ns = 'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"'
    ct = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
          '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
          '<Default Extension="xml" ContentType="application/xml"/>'
          '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
          + "".join('<Override PartName="/xl/worksheets/sheet%d.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' % (i + 1)
                    for i in range(len(sheets)))
          + '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
          '</Types>')
    rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
            '</Relationships>')
    wb_sheets = "".join('<sheet name="%s" sheetId="%d" r:id="rId%d"/>' % (
        _xml_escape(sheets[i].get("name") or "Sheet%d" % (i + 1)), i + 1, i + 1)
        for i in range(len(sheets)))
    wb = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
          '<workbook %s %s><sheets>%s</sheets></workbook>' % (ns, rel_ns, wb_sheets))
    wb_rels = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
               '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
               + "".join('<Relationship Id="rId%d" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet%d.xml"/>' % (i + 1, i + 1)
                         for i in range(len(sheets)))
               + '<Relationship Id="rId%d" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>' % (len(sheets) + 1)
               + '</Relationships>')
    styles = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
              '<styleSheet %s><fonts count="1"><font><sz val="11"/><name val="Calibri"/></font></fonts>'
              '<fills count="1"><fill><patternFill patternType="none"/></fill></fills>'
              '<borders count="1"><border/></borders>'
              '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
              '<cellXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/></cellXfs>'
              '</styleSheet>' % ns)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", ct)
        zf.writestr("_rels/.rels", rels)
        zf.writestr("xl/workbook.xml", wb)
        zf.writestr("xl/_rels/workbook.xml.rels", wb_rels)
        zf.writestr("xl/styles.xml", styles)
        for i, sh in enumerate(sheets):
            rows_xml = []
            for ri, row in enumerate(sh.get("rows") or [], 1):
                cells = []
                for ci, val in enumerate(row):
                    ref = "%s%d" % (_col(ci), ri)
                    if val is None or val == "":
                        continue
                    if isinstance(val, bool):
                        cells.append('<c r="%s" t="b"><v>%d</v></c>' % (ref, 1 if val else 0))
                    elif isinstance(val, (int, float)):
                        cells.append('<c r="%s"><v>%.10g</v></c>' % (ref, float(val)))
                    else:
                        cells.append('<c r="%s" t="inlineStr"><is><t xml:space="preserve">%s</t></is></c>'
                                     % (ref, _xml_escape(val)))
                rows_xml.append('<row r="%d">%s</row>' % (ri, "".join(cells)))
            sheet_xml = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
                         '<worksheet %s><sheetData>%s</sheetData></worksheet>' % (ns, "".join(rows_xml)))
            zf.writestr("xl/worksheets/sheet%d.xml" % (i + 1), sheet_xml)
    return buf.getvalue()


def write_xlsx(path: str, sheets: list[dict[str, Any]], *, workdir: str = "",
               overwrite: bool = False) -> dict[str, Any]:
    """Write a small xlsx deterministically; verify it reopens before returning."""
    full, err = _guard_write(path, workdir, overwrite)
    if err:
        return {"ok": False, "path": path, "error": err}
    data = _xlsx_bytes(sheets)
    with open(full, "wb") as fh:
        fh.write(data)
    back = extract_source(data, name=path, prefer_stdlib=True)
    if not back.get("ok"):
        return {"ok": False, "path": path, "error": "E_REOPEN:%s" % back.get("error")}
    return {"ok": True, "path": path, "bytes": len(data), "sha256": _file_sha(full),
            "sheets": [s.get("name") for s in sheets], "format": "xlsx"}


def write_docx(path: str, title: str, sections: list[str], *, workdir: str = "",
               overwrite: bool = False) -> dict[str, Any]:
    """Write a minimal valid docx (title + one heading per section)."""
    full, err = _guard_write(path, workdir, overwrite)
    if err:
        return {"ok": False, "path": path, "error": err}
    import cfec  # local import: module sibling
    data = cfec._minimal_docx_bytes(title, sections)
    with open(full, "wb") as fh:
        fh.write(data)
    back = extract_source(data, name=path)
    if not back.get("ok"):
        return {"ok": False, "path": path, "error": "E_REOPEN:%s" % back.get("error")}
    return {"ok": True, "path": path, "bytes": len(data), "sha256": _file_sha(full),
            "format": "docx"}


_IFC_B64 = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_$"


def ifc_guid(seed: str) -> str:
    """Deterministic canonical 22-char IFC GlobalId from a stable seed.

    IFC encodes a 128-bit number in 22 base64 chars; the top 4 bits are zero,
    so the first character is always 0-3.  Encoding is done most-significant
    first, which is what ifcopenshell's base64 check enforces.
    """
    digest = hashlib.sha256(seed.encode("utf-8", "replace")).digest()[:16]
    num = int.from_bytes(digest, "big") & ((1 << 126) - 1)  # top 2 bits zero
    out = []
    for i in range(22):
        out.append(_IFC_B64[(num >> (6 * (21 - i))) & 63])
    return "".join(out)


def build_minimal_ifc(*, schema: str = "IFC4", name: str = "Model",
                      elements: list[dict[str, Any]] | None = None,
                      storey_name: str = "Level 1", length_unit: str = "METRE",
                      project_name: str = "Project") -> str:
    """Deterministic, schema-legal IFC model with proxy elements and quantities.

    Each element: {"name","width_m","height_m","depth_m","qty_name"}.
    Every entity is written in canonical order with resolvable references so
    `revalidate_ifc_text` (and ifcopenshell, when present) can reopen it.
    """
    elements = elements or []
    lines: list[str] = []
    add = lines.append
    add("ISO-10303-21;")
    add("HEADER;")
    add("FILE_DESCRIPTION(('ViewDefinition [CoordinationView]'),'2;1');")
    add("FILE_NAME('%s','2026-01-01T00:00:00',(''),(''),'cfec-evidence','cfec-evidence','');" % name.replace("'", ""))
    add("FILE_SCHEMA(('%s'));" % schema)
    add("ENDSEC;")
    add("DATA;")
    nid = {"i": 0}

    def nxt() -> int:
        nid["i"] += 1
        return nid["i"]

    def ent(cls: str, args: str) -> int:
        i = nxt()
        add("#%d=%s(%s);" % (i, cls, args))
        return i

    person = ent("IFCPERSON", "'$'" .replace("'$'", "$") + ",$,$,$,$,$,$,$")
    org = ent("IFCORGANIZATION", "$,'%s',$,$,$" % project_name.replace("'", ""))
    pando = ent("IFCPERSONANDORGANIZATION", "#%d,#%d,$" % (person, org))
    app = ent("IFCAPPLICATION", "#%d,'1.0','cfec-evidence','cfec-evidence'" % org)
    owner = ent("IFCOWNERHISTORY", "#%d,#%d,$,.ADDED.,$,$,$,0" % (pando, app))
    dim_exp = ent("IFCDIMENSIONALEXPONENTS", "0,0,0,0,0,0,0")
    unit_len = ent("IFCSIUNIT", "*,.LENGTHUNIT.,$,.%s." % length_unit)
    unit_area = ent("IFCSIUNIT", "*,.AREAUNIT.,$,.SQUARE_METRE.")
    unit_vol = ent("IFCSIUNIT", "*,.VOLUMEUNIT.,$,.CUBIC_METRE.")
    unit_assign = ent("IFCUNITASSIGNMENT", "(#%d,#%d,#%d)" % (unit_len, unit_area, unit_vol))
    origin = ent("IFCCARTESIANPOINT", "(0.,0.,0.)")
    origin2d = ent("IFCCARTESIANPOINT", "(0.,0.)")
    zdir = ent("IFCDIRECTION", "(0.,0.,1.)")
    xdir = ent("IFCDIRECTION", "(1.,0.,0.)")
    xdir2d = ent("IFCDIRECTION", "(1.,0.)")
    axis = ent("IFCAXIS2PLACEMENT3D", "#%d,#%d,#%d" % (origin, zdir, xdir))
    axis2d = ent("IFCAXIS2PLACEMENT2D", "#%d,#%d" % (origin2d, xdir2d))
    ctx = ent("IFCGEOMETRICREPRESENTATIONCONTEXT", "$,'Model',3,1.E-05,#%d,$" % axis)
    body_ctx = ent("IFCGEOMETRICREPRESENTATIONSUBCONTEXT",
                   "'Body','Model',*,*,*,*,#%d,$,.MODEL_VIEW.,$" % ctx)
    project = ent("IFCPROJECT", "'%s',#%d,'%s',$,$,$,$,(#%d),#%d" % (
        ifc_guid("project:" + project_name), owner, project_name.replace("'", ""), ctx, unit_assign))
    site_pl = ent("IFCLOCALPLACEMENT", "$,#%d" % axis)
    site = ent("IFCSITE", "'%s',#%d,'Site',$,$,#%d,$,$,.ELEMENT.,$,$,$,$,$" % (
        ifc_guid("site"), owner, site_pl))
    bldg_pl = ent("IFCLOCALPLACEMENT", "#%d,#%d" % (site_pl, axis))
    building = ent("IFCBUILDING", "'%s',#%d,'Building',$,$,#%d,$,$,.ELEMENT.,$,$,$" % (
        ifc_guid("building"), owner, bldg_pl))
    storey_pl = ent("IFCLOCALPLACEMENT", "#%d,#%d" % (bldg_pl, axis))
    storey = ent("IFCBUILDINGSTOREY", "'%s',#%d,'%s',$,$,#%d,$,$,.ELEMENT.,0." % (
        ifc_guid("storey:" + storey_name), owner, storey_name.replace("'", ""), storey_pl))
    ent("IFCRELAGGREGATES", "'%s',#%d,$,$,#%d,(#%d,#%d,#%d)" % (
        ifc_guid("rel-agg"), owner, project, site, building, storey))
    product_ids: list[int] = []
    quantity_ids: list[int] = []
    for k, el in enumerate(elements, 1):
        w = float(el.get("width_m") or 1.0)
        h = float(el.get("height_m") or 1.0)
        d = float(el.get("depth_m") or 0.2)
        nm = str(el.get("name") or "Element %d" % k).replace("'", "")
        el_pl = ent("IFCLOCALPLACEMENT", "#%d,#%d" % (storey_pl, axis))
        prof = ent("IFCRECTANGLEPROFILEDEF", ".AREA.,$,#%d,%s,%s" % (
            axis2d, _fmt(w), _fmt(h)))
        solid = ent("IFCEXTRUDEDAREASOLID", "#%d,#%d,#%d,%s" % (prof, axis, zdir, _fmt(d)))
        shape = ent("IFCSHAPEREPRESENTATION", "#%d,'Body','SweptSolid',(#%d)" % (body_ctx, solid))
        pds = ent("IFCPRODUCTDEFINITIONSHAPE", "$,$,(#%d)" % shape)
        pid = ent("IFCBUILDINGELEMENTPROXY", "'%s',#%d,'%s',$,$,#%d,#%d,$,$" % (
            ifc_guid("elem:%s:%d" % (nm, k)), owner, nm, el_pl, pds))
        product_ids.append(pid)
        qname = str(el.get("qty_name") or "Width").replace("'", "")
        qv = ent("IFCQUANTITYLENGTH", "'%s','%s',$,%s,$" % (
            qname, qname, _fmt(w)))
        qa = ent("IFCQUANTITYAREA", "'GrossArea','GrossArea',$,%s,$" % _fmt(w * h))
        qvol = ent("IFCQUANTITYVOLUME", "'GrossVolume','GrossVolume',$,%s,$" % _fmt(w * h * d))
        quantity_ids.append(qv)
        quantity_ids.append(qa)
        quantity_ids.append(qvol)
        eq = ent("IFCELEMENTQUANTITY", "'%s',#%d,'%s',$,$,(#%d,#%d,#%d)" % (
            ifc_guid("qto:%s:%d" % (nm, k)), owner,
            "Qto_%s" % nm.replace(" ", ""), qv, qa, qvol))
        ent("IFCRELDEFINESBYPROPERTIES", "'%s',#%d,$,$,(#%d),#%d" % (
            ifc_guid("rel-qto:%d" % k), owner, pid, eq))
    ent("IFCRELCONTAINEDINSPATIALSTRUCTURE", "'%s',#%d,$,$,(%s),#%d" % (
        ifc_guid("rel-contain"), owner,
        ",".join("#%d" % x for x in product_ids) if product_ids else "", storey))
    add("ENDSEC;")
    add("END-ISO-10303-21;")
    return "\n".join(l for l in lines if l)


def _fmt(x: float) -> str:
    """STEP REAL literal: always carries a decimal point (`4` -> `4.`)."""
    s = "%.6f" % float(x)
    s = s.rstrip("0")
    if s.endswith("."):
        return s
    if "." not in s:
        s += "."
    return "0." if s in ("", "-0.") else s


def write_ifc(path: str, text: str, *, workdir: str = "", overwrite: bool = False) -> dict[str, Any]:
    full, err = _guard_write(path, workdir, overwrite)
    if err:
        return {"ok": False, "path": path, "error": err}
    with open(full, "w", encoding="latin1", errors="replace") as fh:
        fh.write(text)
    res = revalidate_ifc_text(text)
    if not res["ok"]:
        return {"ok": False, "path": path, "error": "E_IFC_INVALID",
                "defects": res["defects"], "sha256": _file_sha(full)}
    return {"ok": True, "path": path, "bytes": os.path.getsize(full),
            "sha256": _file_sha(full), "format": "ifc", "stats": res["stats"]}


# ---------------------------------------------------------------------------
# 5. IFC deep revalidation (schema-lite + references + geometry + quantities)
# ---------------------------------------------------------------------------
_ROOT_CLASSES = {
    "IFCPROJECT", "IFCSITE", "IFCBUILDING", "IFCBUILDINGSTOREY", "IFCSPACE",
    "IFCBUILDINGELEMENTPROXY", "IFCWALL", "IFCWALLSTANDARDCASE", "IFCSLAB", "IFCBEAM",
    "IFCCOLUMN", "IFCDOOR", "IFCWINDOW", "IFCROOF", "IFCSTAIR", "IFCRAMP", "IFCPLATE",
    "IFCMEMBER", "IFCCOVERING", "IFCFOOTING", "IFCPILE", "IFCPIPESEGMENT",
    "IFCDUCTSEGMENT", "IFCCABLECARRIERSEGMENT", "IFCCABLECARRIERFITTING",
    "IFCFLOWTERMINAL", "IFCAIRTERMINAL", "IFCSANITARYTERMINAL", "IFCLIGHTFIXTURE",
    "IFCFURNISHINGELEMENT", "IFCELEMENTASSEMBLY", "IFCDISTRIBUTIONELEMENT",
    "IFCENERGYCONVERSIONDEVICE", "IFCTRANSPORTELEMENT", "IFCVIRTUALELEMENT",
    "IFCOPENINGELEMENT", "IFCANNOTATION",
}
_PRODUCT_CLASSES = _ROOT_CLASSES - {"IFCPROJECT", "IFCSITE", "IFCBUILDING",
                                    "IFCBUILDINGSTOREY", "IFCSPACE", "IFCANNOTATION"}
_SPATIAL = {"IFCSITE": 5, "IFCBUILDING": 5, "IFCBUILDINGSTOREY": 5}
_QUANTITY_CLASSES = {"IFCQUANTITYLENGTH", "IFCQUANTITYAREA", "IFCQUANTITYVOLUME",
                     "IFCQUANTITYCOUNT", "IFCQUANTITYWEIGHT", "IFCQUANTITYNUMBER",
                     "IFCQUANTITYTIME"}


def revalidate_ifc_text(text: str) -> dict[str, Any]:
    """Static IFC/STEP revalidation: header, references, GlobalId, units,
    product representation/placement, solids/profile positivity, quantities."""
    defects: list[str] = []
    stats: dict[str, Any] = {
        "entities": 0, "classes": 0, "products": 0, "products_missing_rep": 0,
        "products_missing_placement": 0, "bad_refs": 0, "dup_ids": 0,
        "bad_guid": 0, "dup_guid": 0, "quantities": 0, "nonpositive_quantities": 0,
        "nonpositive_solids": 0, "nonpositive_profiles": 0, "unit_assignments": 0,
        "si_length_units": 0, "projects": 0, "unresolved_ref_examples": [],
    }
    t = text or ""
    if not re.match(r"\s*ISO-10303-21\s*;", t):
        defects.append("E_IFC_HEADER: missing `ISO-10303-21;`")
    if not re.search(r"\bDATA\s*;", t):
        defects.append("E_IFC_DATA: missing `DATA;` section")
    if not re.search(r"^\s*ENDSEC\s*;\s*$", t, re.M):
        defects.append("E_IFC_ENDSEC: missing `ENDSEC;`")
    if not re.search(r"^\s*END-ISO-10303-21\s*;\s*$", t, re.M):
        defects.append("E_IFC_ENDISO: missing `END-ISO-10303-21;`")
    schema_m = re.search(r"FILE_SCHEMA\s*\(\s*\(\s*'([^']+)'", t)
    stats["schema"] = schema_m.group(1) if schema_m else ""

    ents = split_step_entities(t)
    stats["entities"] = len(ents)
    by_id: dict[int, dict[str, Any]] = {}
    for e in ents:
        if e["id"] in by_id:
            stats["dup_ids"] += 1
            defects.append("E_IFC_DUP_ID: #%d defined twice (line %d)" % (e["id"], e["line"]))
        by_id[e["id"]] = e
    stats["classes"] = len({e["class"] for e in ents})

    unresolved: list[str] = []
    for e in ents:
        for ref in _refs_in(e["args"]):
            if ref not in by_id:
                stats["bad_refs"] += 1
                if len(unresolved) < 8:
                    unresolved.append("#%d -> #%d (line %d)" % (e["id"], ref, e["line"]))
    stats["unresolved_ref_examples"] = unresolved
    if unresolved:
        defects.append("E_IFC_BAD_REF: %d dangling reference(s): %s" % (
            stats["bad_refs"], "; ".join(unresolved[:4])))

    # GlobalId (attribute 0 of IfcRoot subtypes)
    guids: dict[str, int] = {}
    for e in ents:
        if e["class"] not in _ROOT_CLASSES:
            continue
        args = _split_args(e["args"])
        if not args:
            defects.append("E_IFC_ARITY: #%d %s has no attributes" % (e["id"], e["class"]))
            continue
        g = args[0]
        if not (len(g) == 24 and g.startswith("'") and g.endswith("'")):
            stats["bad_guid"] += 1
            defects.append("E_IFC_GUID: #%d %s GlobalId %s is not a 22-char string" % (
                e["id"], e["class"], _short(g, 40)))
            continue
        gid = g[1:-1]
        if len(gid) != 22 or any(c not in _IFC_B64 for c in gid):
            stats["bad_guid"] += 1
            defects.append("E_IFC_GUID: #%d %s GlobalId `%s` is not 22 base64 chars" % (
                e["id"], e["class"], gid))
            continue
        if gid in guids:
            stats["dup_guid"] += 1
            defects.append("E_IFC_GUID_DUP: `%s` used by #%d and #%d" % (gid, guids[gid], e["id"]))
        guids[gid] = e["id"]

    # spatial/products
    for e in ents:
        cls = e["class"]
        args = _split_args(e["args"])
        stats["projects"] += 1 if cls == "IFCPROJECT" else 0
        if cls in _PRODUCT_CLASSES:
            stats["products"] += 1
            if len(args) < 7:
                defects.append("E_IFC_ARITY: #%d %s has %d attributes, needs >=7" % (
                    e["id"], cls, len(args)))
                continue
            if (args[5] or "$").strip() in ("$", "*"):
                stats["products_missing_placement"] += 1
                defects.append("E_IFC_NO_PLACEMENT: #%d %s has no ObjectPlacement" % (e["id"], cls))
            if (args[6] or "$").strip() in ("$", "*"):
                stats["products_missing_rep"] += 1
                defects.append("E_IFC_NO_REP: #%d %s has no Representation" % (e["id"], cls))
        if cls in _SPATIAL and len(args) >= 6:
            if (args[5] or "$").strip() in ("$", "*"):
                defects.append("E_IFC_NO_PLACEMENT: #%d %s has no ObjectPlacement" % (e["id"], cls))
        if cls == "IFCUNITASSIGNMENT":
            stats["unit_assignments"] += 1
            refs = _refs_in(e["args"])
            if not refs:
                defects.append("E_IFC_UNITS: #%d IfcUnitAssignment is empty" % e["id"])
        if cls == "IFCSIUNIT":
            a = _split_args(e["args"])
            if len(a) >= 4 and "LENGTHUNIT" in a[1].upper():
                if a[3].strip().upper() not in (".METRE.", ".MILLI.METRE."):
                    defects.append("E_IFC_UNIT: #%d length unit %s is not metre-based" % (e["id"], a[3]))
                else:
                    stats["si_length_units"] += 1
        if cls == "IFCEXTRUDEDAREASOLID":
            a = _split_args(e["args"])
            if len(a) >= 4:
                depth = _num(a[3].strip())
                if depth is None or depth <= 0:
                    stats["nonpositive_solids"] += 1
                    defects.append("E_IFC_SOLID: #%d extrusion depth %s is not > 0" % (e["id"], a[3]))
        if cls == "IFCRECTANGLEPROFILEDEF":
            a = _split_args(e["args"])
            if len(a) >= 5:
                xd, yd = _num(a[3].strip()), _num(a[4].strip())
                if xd is None or yd is None or xd <= 0 or yd <= 0:
                    stats["nonpositive_profiles"] += 1
                    defects.append("E_IFC_PROFILE: #%d rectangle dims (%s, %s) not > 0" % (
                        e["id"], a[3], a[4]))
        if cls == "IFCCARTESIANPOINT":
            a = _split_args(e["args"])
            coords = re.findall(r"[-+]?\d*\.?\d+(?:[eE][-+]?\d+)?", a[0]) if a else []
            if coords and any(_num(c) is None or abs(_num(c) or 0) > 1e9 for c in coords):
                defects.append("E_IFC_POINT: #%d has non-finite/huge coordinates" % e["id"])
        if cls in _QUANTITY_CLASSES:
            stats["quantities"] += 1
            a = _split_args(e["args"])
            # IfcPhysicalSimpleQuantity: (Name, Description, Unit, Value, Formula)
            if len(a) >= 4:
                v = _num(a[3].strip())
                if v is None or v < 0:
                    stats["nonpositive_quantities"] += 1
                    defects.append("E_IFC_QUANTITY: #%d %s value %s is not >= 0" % (
                        e["id"], cls, a[3]))
    if stats["projects"] != 1:
        defects.append("E_IFC_PROJECT: expected exactly 1 IfcProject, found %d" % stats["projects"])
    if stats["unit_assignments"] == 0:
        defects.append("E_IFC_UNITS: no IfcUnitAssignment in the model")
    if stats["products"] == 0:
        defects.append("E_IFC_PRODUCTS: model contains no product entity")
    # dedupe, keep order
    seen: set[str] = set()
    deduped = []
    for d in defects:
        if d not in seen:
            seen.add(d)
            deduped.append(d)
    return {"ok": not deduped, "defects": deduped, "stats": stats,
            "detail": "ifc-static-revalidation"}


def ifc_express_validate(text: str) -> dict[str, Any]:
    """Optional full schema/EXPRESS validation with ifcopenshell.

    Only runs when ifcopenshell is installed (dev/CI with extra deps); returns
    `available=False` otherwise so the caller can fall back to the static
    subset checks.  No network, no subprocess, no model.
    """
    try:
        import ifcopenshell  # type: ignore
        import ifcopenshell.validate  # type: ignore
    except Exception:
        return {"available": False, "ok": None, "errors": []}
    import logging
    path = os.path.join(tempfile.mkdtemp(), "cfec_check.ifc")
    try:
        with open(path, "w", encoding="latin1", errors="replace") as fh:
            fh.write(text or "")
        model = ifcopenshell.open(path)
    except Exception as exc:
        return {"available": True, "ok": False,
                "errors": ["E_IFC_OPEN: %s" % str(exc)[:200]]}
    records: list[str] = []

    class _H(logging.Handler):
        def emit(self, rec):  # noqa: D401 - logging protocol
            records.append(str(rec.getMessage()))

    lg = logging.getLogger("cfec_ifc_express")
    old_handlers, old_level = lg.handlers, lg.level
    lg.handlers = [_H()]
    lg.setLevel(logging.DEBUG)
    try:
        ifcopenshell.validate.validate(model, logger=lg)
    except Exception as exc:  # pragma: no cover - library failure path
        records.append("E_IFC_EXPRESS: %s" % str(exc)[:200])
    finally:
        lg.handlers, lg.level = old_handlers, old_level
    return {"available": True, "ok": not records,
            "errors": [r.replace("\n", " ")[:220] for r in records[:8]],
            "count": len(records)}


# ---------------------------------------------------------------------------
# 6. final-artifact evidence audit (trace delivered numbers to sources)
# ---------------------------------------------------------------------------
def _texts_of_deliverables(spec: dict[str, Any], snap: dict[str, Any],
                           workdir: str) -> list[dict[str, Any]]:
    import cfec
    out = []
    for d in spec.get("deliverables") or []:
        nm = d.get("name") or ""
        try:
            txt = cfec._text_for_deliverable(d, snap, workdir)
        except Exception:
            txt = ""
        if not txt and str(d.get("ext")) in (".xlsx", ".xlsm", ".csv"):
            try:
                for sh in cfec._sheets_from_record_or_file(d, snap, workdir) or []:
                    rows = sh.get("rows") or []
                    txt += "\n".join(" | ".join(str(c) for c in r) for r in rows)
                    txt += "\n"
                    hdr = sh.get("headers") or []
                    if hdr:
                        txt += " | ".join(str(c) for c in hdr) + "\n"
            except Exception:
                txt = txt
        out.append({"name": nm or d.get("id"), "ext": d.get("ext"),
                    "path": d.get("path") or nm, "text": txt})
    return out


def _derived_values(vals: list[float], dim: str) -> set[float]:
    """Pairwise arithmetic closure of a bounded value sample (computed values)."""
    sample = sorted(set(round(v, 9) for v in vals if v is not None))[:40]
    out: set[float] = set()
    for i, a in enumerate(sample):
        for b in sample[i:]:
            for v in (a + b, a - b, b - a, a * b):
                out.add(v)
            if abs(b) > 1e-12:
                out.add(a / b)
            if abs(a) > 1e-12:
                out.add(b / a)
            if dim in ("length", "area", "volume"):
                for v in (a * b,):
                    out.add(v)
    return out


def audit_final(spec: dict[str, Any], snap: dict[str, Any], ir: dict[str, Any] | None, *,
                workdir: str = "", strict: bool = False,
                express: bool = False,
                max_defects: int = MAX_TRACE_DEFECTS) -> dict[str, Any]:
    """Trace numbers in the final deliverables back to EvidenceIR records.

    `strict=False` (advisory) reports untraced numbers as notes only; `strict`
    turns the high-confidence ones (engineering unit + value label) into
    defects.  Numbers explained by pairwise arithmetic of cited values, by a
    tolerance, or by the file's own structural defaults are accepted.
    """
    ir = ir or {}
    defects: list[str] = []
    advisory: list[str] = []
    by_dim: dict[str, list[float]] = {}
    for r in ir.get("records") or []:
        if r.get("kind") == "quantity" and r.get("si_value") is not None and r.get("dimension"):
            by_dim.setdefault(r["dimension"], []).append(float(r["si_value"]))
    derived = {d: _derived_values(v, d) for d, v in by_dim.items()}
    untraced: list[dict[str, Any]] = []
    traced = 0
    docs = _texts_of_deliverables(spec, snap, workdir) if spec else []
    for doc in docs:
        for m in _VALUE_RE.finditer(doc.get("text") or ""):
            num = _num(m.group(1))
            if num is None:
                continue
            info = _unit_info(m.group(2))
            dim = info["dimension"]
            if not dim or dim in ("ratio", "temperature", "temperature_f"):
                continue
            si = num * info["factor"]
            vals = by_dim.get(dim) or []
            ok = any(abs(si - v) <= max(abs(v) * 0.005, 1e-9) for v in vals)
            if not ok and dim in derived:
                ok = any(abs(si - v) <= max(abs(v) * 0.005, 1e-9) for v in derived[dim])
            if ok:
                traced += 1
                continue
            untraced.append({"value": num, "unit": info["unit"], "dimension": dim,
                             "si_value": si, "document": doc.get("name"),
                             "raw": _short(m.group(0), 60),
                             "label": _label_before(doc.get("text") or "", m.start())})
    for u in untraced[:max_defects * 2]:
        msg = ("EVIDENCE_UNTRACED_VALUE: %s in `%s` (label `%s`) has no matching source "
               "value for dimension %s" % (u["raw"], u["document"], u["label"], u["dimension"]))
        if strict:
            defects.append(msg)
        else:
            advisory.append(msg)
    # IFC deep revalidation for every IFC deliverable
    ifc_stats: dict[str, Any] = {}
    for d in (spec.get("deliverables") or []):
        if str(d.get("ext")) not in _IFC_EXTS:
            continue
        try:
            import cfec
            data = cfec._find_artifact_bytes(d.get("name") or "", d, snap, workdir)
        except Exception:
            data = None
        if not data:
            continue
        body = data.decode("latin1", "replace")
        res = revalidate_ifc_text(body)
        ifc_stats[d.get("name") or d.get("id")] = res["stats"]
        for x in res["defects"]:
            defects.append("CFEC_IFC: %s in `%s`" % (x, d.get("name")))
        if express:
            ex = ifc_express_validate(body)
            ifc_stats.setdefault(d.get("name") or d.get("id"), {})["express_available"] = ex["available"]
            ifc_stats[d.get("name") or d.get("id")]["express_errors"] = ex.get("count", 0)
            for x in ex.get("errors") or []:
                defects.append("CFEC_IFC_EXPRESS: %s in `%s`" % (x, d.get("name")))
    # unresolved conflicts/gaps always surface as notes; strict promotes conflicts
    for c in (ir.get("conflicts") or [])[:6]:
        msg = "EVIDENCE_CONFLICT [%s] %s" % (c.get("kind"), _short(c.get("detail"), 180))
        (defects if strict and c.get("kind") == "value_mismatch" else advisory).append(msg)
    for g in (ir.get("gaps") or [])[:6]:
        advisory.append("EVIDENCE_GAP [%s] %s %s" % (
            g.get("code"), g.get("path") or "", _short(g.get("detail"), 120)))
    ok = not defects
    return {
        "schema_version": CFEC_EVIDENCE_AUDIT_SCHEMA,
        "ok": ok,
        "strict": bool(strict),
        "defects": defects[:max_defects * 2],
        "advisory": advisory[:max_defects * 2],
        "untraced_values": untraced[:20],
        "traced_values": traced,
        "ifc": ifc_stats,
        "evidence_status": ir.get("status") or "missing",
        "stats": {
            "records": len(ir.get("records") or []),
            "dimensions": {k: len(v) for k, v in sorted(by_dim.items())},
            "untraced": len(untraced),
            "traced": traced,
        },
        "model_used": False,
    }


IFC_FINAL_CANDIDATES = ("output/model.ifc",)
CFEC_IFC_FINAL_SCHEMA = "cfec-ifc-final-audit/1"
# Auditable validator identity: bump when revalidate_ifc_text rules change so a
# C1 record can prove which rule set produced the defect list.
CFEC_IFC_VALIDATOR = "cfec_evidence.revalidate_ifc_text"
CFEC_IFC_VALIDATOR_VERSION = "revalidate_ifc_text/1"


def audit_ifc_artifact(path: str, *, workdir: str = "",
                       express: bool = False) -> dict[str, Any]:
    """P2-05: revalidate one delivered IFC artifact and record auditable evidence.

    Returns artifact sha256, the validator function name, raw defect codes and
    the static baseline result so a C1 record can show exactly what ran.
    """
    full = path if os.path.isabs(path) else os.path.join(workdir or "", path)
    data = open(full, "rb").read()
    body = data.decode("latin1", "replace")
    res = revalidate_ifc_text(body)
    defects = ["CFEC_IFC_ARTIFACT: %s in `%s`" % (d, path)
               for d in res.get("defects") or []]
    express_info: dict[str, Any] = {"enabled": bool(express)}
    if express:
        ex = ifc_express_validate(body)
        express_info.update({"available": ex.get("available"),
                             "count": ex.get("count", 0)})
        for e in ex.get("errors") or []:
            defects.append("CFEC_IFC_EXPRESS: %s in `%s`" % (e, path))
    return {
        "schema_version": CFEC_IFC_FINAL_SCHEMA,
        "ok": not defects,
        "path": path,
        "artifact_sha256": hashlib.sha256(data).hexdigest(),
        "size": len(data),
        "validator": CFEC_IFC_VALIDATOR,
        "validator_version": CFEC_IFC_VALIDATOR_VERSION,
        "trigger": ("output/model.ifc present AND CFEC_EVIDENCE_ENABLED=1 "
                    "AND spec.status=compiled"),
        "defects": defects,
        "codes": list(res.get("defects") or []),
        "baseline_ok": bool(res.get("ok")),
        "stats": res.get("stats") or {},
        "express": express_info,
        "model_used": False,
    }


def audit_summary(res: dict[str, Any]) -> str:
    st = (res or {}).get("stats") or {}
    return ("evidence audit: ok=%s strict=%s traced=%s untraced=%s conflicts=%s" % (
        bool((res or {}).get("ok")), bool((res or {}).get("strict")),
        st.get("traced", 0), st.get("untraced", 0), len((res or {}).get("advisory") or [])))
