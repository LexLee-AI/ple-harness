"""Unit + scripted-loop tests for the v4 rubric layer.

Covers the eight groups of analysis/V4_RUBRIC_LAYER.md section 9:
  1. parse_ledger (good JSON, fenced JSON, prose around it, invalid -> None)
  2. ledger grounding filter (source_quote substring, normalisation)
  3. clamp to 24 + fallback ledger (numbered list + "state ..." sentences)
  4. direct_answers_check (pass, missing id, dup, empty, pointer, echo,
     missing basis, bad confidence, missing file, no header)
  5. deliverable_text (.md + .docx + .xlsx, memo -> direct answers -> rest,
     truncation at cap)
  6. validate_audit (quote kept / quote edited -> unverified, missing
     recomputed, partial kept, defects <= 8, likely_failed_criteria slots)
  7. round controller (AUDIT_ROUNDS=2 -> exactly 2 patch prompts; a passing
     audit stops at once; AUDIT_ROUNDS=0 -> inert; a DA defect bounces
     without an auditor call)
  8. reconcile (NEW -> A{n+1}, source_quote carried, map coverage, drop)

Run:  python tests/test_v4_rubric.py   (from the repo root, in the venv)
"""

import asyncio
import io
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import zipfile

os.environ.setdefault("MODEL_NAME", "deepseek-ai/DeepSeek-V3.2")
os.environ.setdefault("MODEL_BASE_URL", "https://example.invalid/v1")
os.environ.setdefault("MODEL_API_KEY", "dummy")

sys.path.insert(
    0, os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
)
import serve  # noqa: E402


# --------------------------------------------------------------------------
# group 1-3: ledger
# --------------------------------------------------------------------------
LEDGER_INST = (
    "Write a verification memo to `output/memo.md`.\n"
    "State which benchmark elevation governs and why it governs.\n"
    "Recompute D* from the design fire.\n"
    "1. List the records you opened.\n"
    "2. Report the governing revision date.\n"
)


def _item(i, quote, text=None, kind="question"):
  return {
      "id": f"A{i}",
      "kind": kind,
      "text": text or f"State the answer for item {i}",
      "check": "the value appears",
      "source_quote": quote,
      "hint": "",
  }


def test_parse_ledger_formats():
  items = [_item(1, "which benchmark elevation governs"),
           _item(2, "Recompute D* from the design fire")]
  body = json.dumps({"items": items})
  # 1a good JSON
  led, notes = serve.parse_ledger(body, LEDGER_INST)
  assert led and len(led["items"]) == 2 and notes == [], (led, notes)
  assert [i["id"] for i in led["items"]] == ["A1", "A2"]
  assert led["source"] == "llm"
  # 1b JSON in a markdown fence, prose around it
  fenced = "Here is the ledger:\n```json\n" + body + "\n```\nDone."
  led, notes = serve.parse_ledger(fenced, LEDGER_INST)
  assert led and len(led["items"]) == 2, (led, notes)
  # 1c prose before and after the object (no fence)
  prose = "Sure. {\"items\": " + json.dumps(items) + "} Hope that helps."
  led, notes = serve.parse_ledger(prose, LEDGER_INST)
  assert led and len(led["items"]) == 2, (led, notes)
  # 1d invalid JSON -> None
  led, notes = serve.parse_ledger("not json at all", LEDGER_INST)
  assert led is None and "ledger_invalid_json" in notes, (led, notes)
  led, notes = serve.parse_ledger("{\"items\": [", LEDGER_INST)
  assert led is None, led
  # 1e items key missing -> None
  led, notes = serve.parse_ledger("{\"foo\": 1}", LEDGER_INST)
  assert led is None and "ledger_no_items" in notes, (led, notes)
  # the auditor alias: MODEL_JUDGE when configured, else the worker's MODEL
  old = os.environ.pop("MODEL_JUDGE", None)
  assert serve.audit_model() == serve.MODEL
  os.environ["MODEL_JUDGE"] = "gemma-4-26b-judge"
  assert serve.audit_model() == "gemma-4-26b-judge"
  if old is None:
    os.environ.pop("MODEL_JUDGE", None)
  else:
    os.environ["MODEL_JUDGE"] = old
  print("  group 1 parse_ledger ok")


def test_ledger_grounding():
  raw = json.dumps({"items": [
      _item(1, "Which benchmark   elevation governs"),          # case + ws
      _item(2, "made-up requirement not in the text"),          # dropped
      _item(3, "design fire", text="Recompute D*"),             # kept
  ]})
  led, notes = serve.parse_ledger(raw, LEDGER_INST)
  assert led is not None, notes
  assert [i["id"] for i in led["items"]] == ["A1", "A2"], led["items"]
  assert led["items"][0]["source_quote"] == "Which benchmark   elevation governs"
  assert led["items"][1]["text"] == "Recompute D*"
  assert any(n.startswith("ledger_unverified") for n in notes), notes
  # curly quotes / dashes fold as well
  inst2 = "State the \u201cgoverning\u201d elevation \u2014 now."
  raw2 = json.dumps({"items": [_item(1, 'the "governing" elevation - now')]})
  led2, notes2 = serve.parse_ledger(raw2, inst2)
  assert led2 and len(led2["items"]) == 1, notes2
  # every item ungrounded -> None
  raw3 = json.dumps({"items": [_item(1, "nothing like this appears")]})
  led3, notes3 = serve.parse_ledger(raw3, LEDGER_INST)
  assert led3 is None and "ledger_empty" in notes3, (led3, notes3)
  print("  group 2 ledger grounding ok")


def test_ledger_clamp_and_fallback():
  items = [_item(i, "design fire") for i in range(1, 31)]
  led, notes = serve.parse_ledger(json.dumps({"items": items}), LEDGER_INST)
  assert led is not None and len(led["items"]) == serve.LEDGER_MAX_ITEMS
  assert led["items"][-1]["id"] == f"A{serve.LEDGER_MAX_ITEMS}"
  fb = serve.fallback_ledger(LEDGER_INST)
  assert fb["source"] == "code"
  texts = [i["text"] for i in fb["items"]]
  assert any("benchmark elevation" in t for t in texts), texts
  assert any("D*" in t for t in texts), texts
  # the numbered list lines are kept one per item
  assert sum(1 for t in texts if t.startswith("List the records")) == 1, texts
  assert sum(1 for t in texts if t.startswith("Report the governing")) == 1
  # kind deliverable when the sentence names a file/format
  fb2 = serve.fallback_ledger("Save the report as output/memo.md.\nState the total.")
  kinds = {i["text"]: i["kind"] for i in fb2["items"]}
  assert kinds.get("Save the report as output/memo.md.") == "deliverable", kinds
  # cap 12
  many = "\n".join(f"- State the value number {i} clearly." for i in range(30))
  fb3 = serve.fallback_ledger(many)
  assert len(fb3["items"]) <= 12, len(fb3["items"])
  assert all(len(i["source_quote"].split()) <= 25 for i in fb3["items"])
  print("  group 3 clamp + fallback ok")


# --------------------------------------------------------------------------
# group 4: direct answers check
# --------------------------------------------------------------------------
DA_LEDGER = {"items": [
    {"id": "A1", "kind": "conflict",
     "text": "State which benchmark elevation governs and why it governs"},
    {"id": "A2", "kind": "number", "text": "Recompute D* from the design fire"},
]}
DA_GOOD = (
    "# Direct answers\n"
    "A1: The 2026-03 as-built survey governs because it is the later signed"
    " revision. | Basis: R-204 cover sheet \u00a71.2 | Confidence: high\n"
    "A2: D* equals 3.74 m using H 12.6 m and Q 8.5 m3/s. | Basis: NFPA 92"
    " Eq. 5.5.1 | Confidence: med\n"
)


def test_direct_answers_check():
  ok, defects = serve.direct_answers_check(DA_GOOD, 2, DA_LEDGER)
  assert ok and defects == [], defects

  # missing file
  ok, defects = serve.direct_answers_check(None, 2, DA_LEDGER)
  assert not ok and len(defects) == 1 and defects[0].startswith("DA_MISSING_FILE"), defects

  # no header
  ok, defects = serve.direct_answers_check(DA_GOOD.replace("# Direct answers\n", ""), 2, DA_LEDGER)
  assert defects == ["DA_NO_HEADER: no `# Direct answers` heading line"], defects

  # missing id
  ok, defects = serve.direct_answers_check(DA_GOOD.split("A2:")[0], 2, DA_LEDGER)
  assert len(defects) == 1 and defects[0].startswith("DA_ID_MISSING: A2"), defects
  # duplicate id
  dup = DA_GOOD + "A2: D* equals 3.74 m using H 12.6 m and Q 8.5 m3/s. | Basis: NFPA 92 Eq. 5.5.1 | Confidence: med\n"
  ok, defects = serve.direct_answers_check(dup, 2, DA_LEDGER)
  assert defects[0].startswith("DA_ID_DUP: A2 appears 2 times"), defects
  # empty answer
  empty = DA_GOOD.replace(
      "The 2026-03 as-built survey governs because it is the later signed revision.",
      "The survey governs.")
  ok, defects = serve.direct_answers_check(empty, 2, DA_LEDGER)
  assert len(defects) == 1 and defects[0].startswith("DA_EMPTY: A1"), defects
  # pointer
  ptr = DA_GOOD.replace(
      "The 2026-03 as-built survey governs because it is the later signed revision.",
      "See section 3.2 for the elevation that governs the site.")
  ok, defects = serve.direct_answers_check(ptr, 2, DA_LEDGER)
  assert len(defects) == 1 and defects[0].startswith("DA_POINTER: A1"), defects
  # echo of the ledger text
  echo = DA_GOOD.replace(
      "The 2026-03 as-built survey governs because it is the later signed revision.",
      "State which benchmark elevation governs and why it governs, per the record.")
  ok, defects = serve.direct_answers_check(echo, 2, DA_LEDGER)
  assert len(defects) == 1 and defects[0].startswith("DA_BLOCK_ECHO: A1"), defects
  # missing basis
  nob = DA_GOOD.replace("| Basis: R-204 cover sheet \u00a71.2 ", "")
  ok, defects = serve.direct_answers_check(nob, 2, DA_LEDGER)
  assert len(defects) == 1 and defects[0].startswith("DA_NO_BASIS: A1"), defects
  # bad confidence
  badc = DA_GOOD.replace("Confidence: med", "Confidence: very sure")
  ok, defects = serve.direct_answers_check(badc, 2, DA_LEDGER)
  assert len(defects) == 1 and defects[0].startswith("DA_BAD_CONF: A2"), defects
  # full-width colon/pipe and markdown bold around the id are tolerated
  fw = (
      "# Direct answers\n"
      "**A1**\uff1a The 2026-03 as-built survey governs because it is the"
      " later signed revision\uff5c Basis: R-204 cover sheet \u00a71.2 \uff5c"
      " Confidence: high\n"
      "- **A2**: D* equals 3.74 m using H 12.6 m and Q 8.5 m3/s. | Basis:"
      " NFPA 92 Eq. 5.5.1 | Confidence: med\n"
  )
  ok, defects = serve.direct_answers_check(fw, 2, DA_LEDGER)
  assert ok and defects == [], defects
  # exact defect list for the all-bad case
  allbad = (
      "A1: See appendix A for the full explanation of the governing elevation.\n"
      "A1: State which benchmark elevation governs and why it governs now.\n"
  )
  ok, defects = serve.direct_answers_check(allbad, 2, DA_LEDGER)
  assert defects[0] == "DA_NO_HEADER: no `# Direct answers` heading line", defects
  assert defects[1] == "DA_ID_DUP: A1 appears 2 times", defects
  assert any(d.startswith("DA_POINTER: A1") for d in defects), defects
  assert any(d.startswith("DA_NO_BASIS: A1") for d in defects), defects
  assert any(d.startswith("DA_BAD_CONF: A1") for d in defects), defects
  assert any(d.startswith("DA_ID_MISSING: A2") for d in defects), defects
  print("  group 4 direct_answers_check ok")


def test_da_cache_invalidated_on_ledger_growth():
  """A reconcile-grown ledger must not reuse a stale DA cache (text unchanged)."""
  tmp = tempfile.mkdtemp(prefix="ple_v4_cache_")
  old_state = serve.STATE_DIR
  serve.STATE_DIR = os.path.join(tmp, "ple_state")
  os.makedirs(serve.STATE_DIR, exist_ok=True)
  pathlib.Path(os.path.join(serve.STATE_DIR, "direct_answers.md")).write_text(V4_DA)
  ledger = {"items": [
      {"id": "A1", "kind": "conflict", "text": "State which benchmark elevation governs"},
      {"id": "A2", "kind": "number", "text": "Recompute D* from the design fire"},
  ]}

  async def go():
    agent = serve.Agent(FakeSession(tmp, "x"))
    agent.ledger = ledger
    agent.bits |= serve.BIT_LEDGER
    await agent.refresh_da_state()
    first = (agent._da_cache.get("ok"), agent._next_unanswered())
    ledger["items"].append({"id": "A3", "kind": "number",
                            "text": "State D* with its units"})
    await agent.refresh_da_state()      # direct_answers.md NOT touched
    return agent, first

  try:
    agent, first = asyncio.run(go())
  finally:
    serve.STATE_DIR = old_state
  assert first == (True, "none (all answered)"), first
  assert agent._da_cache.get("ok") is False, agent._da_cache
  assert any(d.startswith("DA_ID_MISSING: A3")
             for d in agent._da_cache.get("defects") or []), agent._da_cache
  assert agent._next_unanswered() == "A3", agent._next_unanswered()
  print("  group 4b DA cache invalidated on ledger growth ok")


# --------------------------------------------------------------------------
# group 5: deliverable_text
# --------------------------------------------------------------------------
DOCX_XML = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body>'
    '<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:r><w:t>Verification memo</w:t></w:r></w:p>'
    '<w:p><w:r><w:t>D* equals 3.74 m using H = 12.6 m and Q = 8.5 m3/s.</w:t></w:r></w:p>'
    '</w:body></w:document>'
)
SHEET_XML = (
    '<worksheet><sheetData>'
    '<row r="1"><c r="A1" t="s"><v>0</v></c><c r="B1" t="s"><v>1</v></c></row>'
    '<row r="2"><c r="A2"><v>3.74</v></c><c r="B2" t="s"><v>2</v></c></row>'
    '</sheetData></worksheet>'
)
SHARED_XML = ('<sst><si><t>Item</t></si><si><t>Value</t></si>'
              '<si><t>D* (m)</t></si></sst>')


def make_docx(path: pathlib.Path) -> None:
  buf = io.BytesIO()
  with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("[Content_Types].xml", "<Types/>")
    z.writestr("word/document.xml", DOCX_XML)
  path.write_bytes(buf.getvalue())


def make_xlsx(path: pathlib.Path) -> None:
  buf = io.BytesIO()
  with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("xl/sharedStrings.xml", SHARED_XML)
    z.writestr("xl/worksheets/sheet1.xml", SHEET_XML)
  path.write_bytes(buf.getvalue())


def test_deliverable_text():
  tmp = pathlib.Path(tempfile.mkdtemp(prefix="ple_v4_dt_"))
  memo = tmp / "memo.md"
  memo.write_text("# Verification memo\n\nD* equals 3.74 m per NFPA 92.\n")
  docx = tmp / "appendix.docx"
  make_docx(docx)
  xlsx = tmp / "calc.xlsx"
  make_xlsx(xlsx)
  binary = tmp / "drawing.dwg"
  binary.write_bytes(b"\x00\x01\x02\x03")
  da = "# Direct answers\nA1: The 2026 as-built survey governs. | Basis: R-204 1.2 | Confidence: high\n"
  out = serve.deliverable_text(
      [str(memo), str(docx), str(xlsx), str(binary)], 100000, da
  )
  # header order: memo, direct answers, then the rest in order
  i_memo = out.index(f"=== {memo} ===")
  i_da = out.index("=== direct_answers.md ===")
  i_docx = out.index(f"=== {docx} ===")
  i_xlsx = out.index(f"=== {xlsx} ===")
  assert i_memo == 0 and i_memo < i_da < i_docx < i_xlsx, out[:400]
  assert "D* equals 3.74 m using H = 12.6 m" in out, out
  assert "3.74\tD* (m)" in out, out
  assert "=== " + str(binary) + " ===\n(binary, not shown)" in out, out
  assert "A1: The 2026 as-built survey governs." in out
  # truncation at cap
  small = serve.deliverable_text([str(memo), str(docx)], 120, da)
  assert small.endswith("\u2026 [truncated]"), small
  assert len(small) <= 120, len(small)
  assert small.startswith(f"=== {memo} ==="), small[:60]
  # nothing readable -> ""
  assert serve.deliverable_text([str(tmp / "missing.md")], 1000, da) == ""
  # docx block insert: heading after the title paragraph, idempotent
  lines = ["A1: The 2026 as-built survey governs. | Basis: R-204 1.2 | Confidence: high"]
  data = docx.read_bytes()
  new = serve.docx_block_insert(data, lines)
  assert new is not None
  with zipfile.ZipFile(io.BytesIO(new)) as z:
    xml = z.read("word/document.xml").decode("utf-8")
    assert "[Content_Types].xml" in z.namelist()
  assert serve._docx_text(new).find("Direct answers") > serve._docx_text(new).find("Verification memo")
  assert "A1: The 2026 as-built survey governs." in serve._docx_text(new)
  assert serve.docx_block_insert(new, lines) is None      # already present
  # md block insert: after the title, idempotent
  text = memo.read_text()
  out_md = serve.md_block_insert(text, lines)
  assert out_md is not None
  assert out_md.index("# Verification memo") < out_md.index("## Direct answers") < out_md.index("D* equals")
  assert "A1: The 2026 as-built survey governs." in out_md
  assert serve.md_block_insert(out_md, lines) is None
  print("  group 5 deliverable_text ok")


# --------------------------------------------------------------------------
# group 6: validate_audit
# --------------------------------------------------------------------------
AUDIT_INST = (
    "State which benchmark elevation governs. Recompute D* from the design"
    " fire. Explain what this does not establish."
)
AUDIT_TEXT = (
    "=== memo.md ===\n# Verification memo\n"
    "The governing benchmark elevation is the 2026-03 as-built survey (R-204"
    " cover sheet).\n"
    "D* equals 3.74 m using H = 12.6 m and Q = 8.5 m3/s per NFPA 92 Eq. 5.5.1.\n"
)


def _req(rid, asks, source, status="answered", quote="", why="ok"):
  return {"id": rid, "kind": "question", "asks": asks, "source": source,
          "status": status, "quote": quote, "where": "s1", "why": why}


def test_validate_audit():
  good_quote = "D* equals 3.74 m using H = 12.6 m and Q = 8.5 m3/s per NFPA 92 Eq. 5.5.1."
  q1 = "The governing benchmark elevation is the 2026-03 as-built survey (R-204 cover sheet)."
  obj = {
      "requirements": [
          _req("R1", "State which elevation governs", "which benchmark elevation governs",
               "answered", q1),
          _req("R2", "Recompute D*", "Recompute D* from the design fire",
               "answered", good_quote, "states the value"),
      ],
      "missing": ["R9"],     # model's list is not trusted
      "likely_failed_criteria": ["the deliverable does not state the exemption"],
  }
  audit = serve.validate_audit(obj, AUDIT_INST, AUDIT_TEXT)
  assert audit["pass"] and audit["missing"] == [] and audit["unverified"] == [], audit
  assert [r["id"] for r in audit["requirements"]] == ["R1", "R2"]
  assert audit["answered"] == ["R1", "R2"]
  # quote edited by one word -> unverified
  edited = good_quote.replace("12.6", "12.9")
  obj2 = {"requirements": [
      _req("R1", "Recompute D*", "Recompute D* from the design fire", "answered", edited),
  ]}
  a2 = serve.validate_audit(obj2, AUDIT_INST, AUDIT_TEXT)
  assert a2["unverified"] == ["R1"] and not a2["pass"], a2
  assert a2["requirements"][0]["status"] == "unverified"
  assert "quote not found verbatim" in a2["requirements"][0]["why"]
  # short quote (< 20 chars) -> unverified
  a2b = serve.validate_audit({"requirements": [
      _req("R1", "Recompute D*", "Recompute D* from the design fire", "answered", "3.74 m"),
  ]}, AUDIT_INST, AUDIT_TEXT)
  assert a2b["unverified"] == ["R1"], a2b
  # missing recomputed: the model said answered, so nothing is missing
  a3 = serve.validate_audit({"requirements": [
      _req("R1", "State which elevation governs", "which benchmark elevation governs", "answered", q1),
  ], "missing": ["R1"]}, AUDIT_INST, AUDIT_TEXT)
  assert a3["missing"] == [] and a3["pass"], a3
  # partial kept
  a4 = serve.validate_audit({"requirements": [
      _req("R1", "State which elevation governs", "which benchmark elevation governs", "partial", q1, "no date"),
      _req("R2", "Explain scope", "what this does not establish", "missing", "", ""),
  ]}, AUDIT_INST, AUDIT_TEXT)
  assert a4["partial"] == ["R1"] and a4["missing"] == ["R2"] and not a4["pass"], a4
  # grounding: source not in instruction -> dropped; asks prefix fallback
  a5 = serve.validate_audit({"requirements": [
      _req("R1", "Do something invented", "totally invented source", "answered", q1),
      _req("R2", "State which benchmark elevation governs", "", "answered", q1),
      _req("R3", "Recompute D* from the design fire", "design fire", "answered", good_quote),
  ]}, AUDIT_INST, AUDIT_TEXT)
  assert a5["dropped"] == 1 and [r["id"] for r in a5["requirements"]] == ["R2", "R3"], a5
  assert a5["requirements"][0]["source"] == "State which benchmark elevation governs"
  # defects <= 8, likely_failed_criteria appended only in free slots
  reqs = [_req(f"R{i}", f"Ask number {i} invented", "totally invented source",
               "missing", "", "absent") for i in range(1, 13)]
  reqs[0] = _req("R1", "State which elevation governs", "which benchmark elevation governs", "missing", "", "absent")
  obj6 = {"requirements": reqs, "likely_failed_criteria": [f"criterion {i}" for i in range(1, 8)]}
  a6 = serve.validate_audit(obj6, AUDIT_INST, AUDIT_TEXT)
  assert len(a6["requirements"]) == 1 and len(a6["defects"]) <= 8, a6["defects"]
  # with 10 clean-missing requirements: defects capped at 8, no likely criterion
  reqs2 = []
  for i in range(1, 11):
    src = "which benchmark elevation governs" if i % 2 else "Recompute D* from the design fire"
    reqs2.append(_req(f"R{i}", f"ask {i}", src, "missing", "", "absent"))
  a7 = serve.validate_audit({"requirements": reqs2,
                             "likely_failed_criteria": ["crit 1", "crit 2", "crit 3"]},
                            AUDIT_INST, AUDIT_TEXT)
  assert len(a7["defects"]) == 8, a7["defects"]
  assert not any(d.startswith("LIKELY RUBRIC FAILURE") for d in a7["defects"])
  # 3 missing -> 3 defects + 5 slot for likely criteria -> exactly 8 lines, 5 appended
  a8 = serve.validate_audit({"requirements": reqs2[:3],
                             "likely_failed_criteria": [f"crit {i}" for i in range(1, 8)]},
                            AUDIT_INST, AUDIT_TEXT)
  assert len(a8["defects"]) == 8, a8["defects"]
  assert sum(d.startswith("LIKELY RUBRIC FAILURE") for d in a8["defects"]) == 5
  assert len(a8["likely_failed_criteria"]) == 5
  assert "1. " in serve.format_audit_defects(a8)
  assert serve.validate_audit(None, AUDIT_INST, AUDIT_TEXT) is None
  print("  group 6 validate_audit ok")


# --------------------------------------------------------------------------
# group 8: ledger reconcile
# --------------------------------------------------------------------------
def test_ledger_reconcile():
  ledger = {"task": "t", "source": "llm", "created": "x", "items": [
      {"id": "A1", "kind": "conflict", "text": "State which elevation governs",
       "check": "", "source_quote": "which benchmark elevation governs", "hint": ""},
      {"id": "A2", "kind": "number", "text": "Recompute D*",
       "check": "", "source_quote": "Recompute D* from the design fire", "hint": ""},
  ]}
  audit = {"requirements": [
      {"id": "R1", "asks": "State which elevation governs", "source": "which benchmark elevation governs",
       "status": "missing", "quote": "", "why": ""},
      {"id": "R2", "asks": "Explain what this does not establish", "source": "what this does not establish",
       "status": "missing", "quote": "", "why": ""},
  ]}
  reply = {
      "map": [{"auditor": "R1", "ledger": "A1"}, {"auditor": "R2", "ledger": "NEW"}],
      "new": [{"ledger_id": "A3", "from": "R2", "kind": "scope",
               "text": "Explain what this does not establish", "check": "scope sentence",
               "source_quote": "what this does not establish"}],
  }
  added, notes = serve.reconcile_ledger_obj(ledger, reply, audit, AUDIT_INST)
  assert added == ["A3"], (added, notes)
  assert notes == [], notes
  new_item = ledger["items"][-1]
  assert new_item["id"] == "A3" and new_item["source_quote"] == "what this does not establish"
  assert new_item["kind"] == "scope" and new_item["text"] == "Explain what this does not establish"
  # a map that misses an auditor id is reported
  reply2 = {"map": [{"auditor": "R1", "ledger": "A1"}],
            "new": [{"from": "R2", "kind": "scope", "text": "Explain scope",
                     "source_quote": "what this does not establish"}]}
  added2, notes2 = serve.reconcile_ledger_obj(ledger, reply2, audit, AUDIT_INST)
  assert added2 == ["A4"], added2
  assert "reconcile_unmapped:R2" in notes2, notes2
  # an ungrounded source_quote is dropped; a missing quote falls back to the auditor source
  reply3 = {"map": [], "new": [
      {"from": "R2", "text": "bad", "source_quote": "not in the instruction"},
      {"from": "R2", "text": "Explain scope", "source_quote": ""},
      {"from": "R2", "text": "x", "source_quote": "design fire"},
  ]}
  ledger3 = {"items": list(ledger["items"])}
  added3, notes3 = serve.reconcile_ledger_obj(ledger3, reply3, audit, AUDIT_INST)
  assert added3 == ["A5", "A6"], (added3, notes3)
  assert "reconcile_drop:unverified" in notes3, notes3
  assert ledger3["items"][-2]["source_quote"] == "what this does not establish"
  # max_new cap and ledger-full
  ledger4 = {"items": []}
  added4, _ = serve.reconcile_ledger_obj(ledger4, reply3, audit, AUDIT_INST, max_new=1)
  assert added4 == ["A1"], added4
  full = {"items": [dict(i) for i in ledger["items"]] * 1}
  full["items"] = [{"id": f"A{i}", "text": "t", "source_quote": "design fire"} for i in range(1, 25)]
  added5, notes5 = serve.reconcile_ledger_obj(full, reply, audit, AUDIT_INST)
  assert added5 == [] and "reconcile_ledger_full" in notes5, (added5, notes5)
  print("  group 8 ledger reconcile ok")


# --------------------------------------------------------------------------
# group 7: round controller (scripted Agent.run)
# --------------------------------------------------------------------------
class FakeSession:
  """In-process stand-in for taskbridge.Session backed by a temp dir."""

  def __init__(self, workdir: str, instruction: str, seconds: float = 3600):
    self.workdir = workdir
    self.instruction = instruction
    self.limits = {"exec_timeout_sec": 600}
    self.mcp_servers = []
    self.final_message = ""
    self.logs: list[str] = []
    self.usage_calls: list[tuple] = []
    self.seconds = seconds

  def time_left(self):
    return self.seconds

  async def log(self, text: str) -> None:
    self.logs.append(text)

  async def usage(self, *args) -> None:
    self.usage_calls.append(args)

  async def exec(self, command: str, timeout_sec: int = 120) -> dict:
    p = subprocess.run(
        ["bash", "-c", command], cwd=self.workdir, capture_output=True,
        text=True, timeout=timeout_sec,
    )
    return {"exit_code": p.returncode, "output": p.stdout + p.stderr,
            "truncated": False, "timed_out": False}

  async def read_file(self, path: str) -> bytes:
    return pathlib.Path(path).read_bytes()

  async def write_file(self, path: str, data, append: bool = False) -> int:
    p = pathlib.Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, str):
      data = data.encode()
    with open(p, "ab" if append else "wb") as f:
      f.write(data)
    return p.stat().st_size


def make_reply(text="", calls=None, finish=None):
  r = serve.Reply()
  r.text = text
  r.finish = finish or ("tool_calls" if calls else "stop")
  for i, (name, args) in enumerate(calls or []):
    r.calls[i] = {"id": f"c{i}", "name": name, "arguments": json.dumps(args),
                  "extra": {}, "function_extra": {}}
  return r


V4_LEDGER_REPLY = json.dumps({"items": [
    {"id": "A1", "kind": "conflict",
     "text": "State which benchmark elevation governs",
     "check": "names the governing survey", "source_quote": "which benchmark elevation governs",
     "hint": ""},
    {"id": "A2", "kind": "number", "text": "Recompute D* from the design fire",
     "check": "a D* value in metres", "source_quote": "Recompute D* from the design fire",
     "hint": ""},
]})

V4_MEMO = (
    "# Footing verification memo\n\n"
    "The governing benchmark elevation is the 2026-03 as-built survey (R-204 cover sheet).\n"
    "D* equals 3.74 m using H = 12.6 m and Q = 8.5 m3/s per NFPA 92 Eq. 5.5.1.\n"
)
V4_DA = (
    "# Direct answers\n"
    "A1: The 2026-03 as-built survey governs because it is the later signed"
    " revision. | Basis: R-204 cover sheet \u00a71.2 | Confidence: high\n"
    "A2: D* equals 3.74 m using H 12.6 m and Q 8.5 m3/s. | Basis: NFPA 92"
    " Eq. 5.5.1 | Confidence: med\n"
)
V4_QUOTE1 = "The governing benchmark elevation is the 2026-03 as-built survey (R-204 cover sheet)."
V4_QUOTE2 = "D* equals 3.74 m using H = 12.6 m and Q = 8.5 m3/s per NFPA 92 Eq. 5.5.1."


def v4_audit_reply(missing_dstar=True):
  return json.dumps({
      "requirements": [
          {"id": "R1", "kind": "conflict", "asks": "State which benchmark elevation governs",
           "source": "which benchmark elevation governs", "status": "answered",
           "quote": V4_QUOTE1, "where": "body", "why": "names the survey"},
          {"id": "R2", "kind": "number", "asks": "Recompute D* from the design fire",
           "source": "Recompute D* from the design fire",
           "status": "missing" if missing_dstar else "answered",
           "quote": "" if missing_dstar else V4_QUOTE2,
           "where": "" if missing_dstar else "body",
           "why": "no value given" if missing_dstar else "states the value"},
      ],
      "missing": ["R2"] if missing_dstar else [],
      "likely_failed_criteria": ["the deliverable does not state D*"] if missing_dstar else [],
  })


V4_VERIFIER_SCRIPT = [
    lambda: make_reply(calls=[("bash", {"command": "ls output"})]),
    lambda: make_reply(
        '{"verdict": "PASS", "checked": ["ls output"], "recomputed":'
        ' [{"claim": "D* equals 3.74 m", "value_in_deliverable": "3.74",'
        ' "recomputed_value": "3.74", "source": "output/memo.md", "how":'
        ' "read the memo"}]}'
    ),
]


def _run_scripted(tmp, *, audit_replies, worker_script, audit_rounds=2,
                  reconcile_replies=None):
  """Runs Agent.run() with a scripted worker, verifier and aux model."""
  outs = os.path.join(tmp, "output")
  os.makedirs(outs, exist_ok=True)
  memo = os.path.join(outs, "memo.md")
  inst = (
      f"Write a verification memo to `{memo}`.\n"
      "State which benchmark elevation governs. Recompute D* from the design"
      " fire.\n"
  )
  sess = FakeSession(tmp, inst, seconds=3600)
  state = {"worker": 0, "verifier": 0, "aux": []}
  aux_script = list(audit_replies)
  rec_script = list(reconcile_replies or [])
  old_rounds = serve.AUDIT_ROUNDS
  old_state = serve.STATE_DIR
  old_hc = serve.HARDCHECK_ENABLED
  serve.AUDIT_ROUNDS = audit_rounds
  serve.HARDCHECK_ENABLED = False  # rubric-layer suite: hard-checks off
  serve.STATE_DIR = os.path.join(tmp, "ple_state")

  async def fake_complete(self, tool_choice="auto", reserve=None, head=None):
    first = self.messages[0]["content"]
    if "independent verifier" in first:
      reply = V4_VERIFIER_SCRIPT[state["verifier"] % len(V4_VERIFIER_SCRIPT)]()
      state["verifier"] += 1
    else:
      reply = worker_script[min(state["worker"], len(worker_script) - 1)]()
      state["worker"] += 1
    self.prompt_tokens = 100
    self.total_tokens += 100
    return reply

  async def fake_aux(self, messages, max_tokens, timeout_sec, model=None):
    sysmsg = messages[0]["content"]
    if "requirements clerk" in sysmsg:
      state["aux"].append("ledger")
      return V4_LEDGER_REPLY, None
    if "completeness auditor" in sysmsg:
      state["aux"].append("audit")
      reply = aux_script.pop(0) if aux_script else v4_audit_reply(False)
      return reply, None
    if "reconcile two checklists" in sysmsg:
      state["aux"].append("reconcile")
      if rec_script:
        return rec_script.pop(0), None
      return json.dumps({"map": [
          {"auditor": "R1", "ledger": "A1"}, {"auditor": "R2", "ledger": "A2"},
      ], "new": []}), None
    state["aux"].append("other")
    return "{}", None

  async def main():
    agent = serve.Agent(sess)
    orig_c, orig_a = serve.Agent.complete, serve.Agent.aux_complete
    serve.Agent.complete = fake_complete
    serve.Agent.aux_complete = fake_aux
    try:
      out = await agent.run()
    finally:
      serve.Agent.complete = orig_c
      serve.Agent.aux_complete = orig_a
      serve.AUDIT_ROUNDS = old_rounds
      serve.STATE_DIR = old_state
      serve.HARDCHECK_ENABLED = old_hc
    return agent, out

  agent, out = asyncio.run(main())
  return agent, out, sess, memo, state


def test_round_controller():
  # ---- case A: audit fails three times with AUDIT_ROUNDS=2 -------------
  tmp = tempfile.mkdtemp(prefix="ple_v4_rc_a_")
  da_path = os.path.join(tmp, "ple_state", "direct_answers.md")

  def write_first():
    return make_reply(calls=[
        ("write_file", {"path": os.path.join(tmp, "output", "memo.md"),
                        "content": V4_MEMO}),
        ("write_file", {"path": da_path, "content": V4_DA}),
    ])

  worker = [
      write_first,
      lambda: make_reply("Done: output/memo.md and direct_answers.md are written."),
      lambda: make_reply("Patched: added the missing D* discussion to the memo."),
      lambda: make_reply("Patched again: D* is now stated in the memo body."),
  ]
  agent, out, sess, memo, state = _run_scripted(
      tmp, audit_replies=[v4_audit_reply(True)] * 3, worker_script=worker
  )
  assert out.startswith("Done") or out, out
  assert agent.audit_calls == 3, agent.audit_calls
  assert agent.audit_round == 2, agent.audit_round
  assert agent.audit_pass is False
  assert not (agent.bits & serve.BIT_AUDITED)
  assert agent.bits & serve.BIT_LEDGER and agent.bits & serve.BIT_VERIFIED
  prompts = [m for m in agent.messages
             if m.get("role") == "user"
             and "completeness auditor read your deliverable" in str(m.get("content"))]
  assert len(prompts) == 2, len(prompts)
  assert "audit round 2/2" in prompts[1]["content"], prompts[1]["content"][:200]
  assert state["aux"].count("audit") == 3, state["aux"]
  assert state["aux"].count("ledger") == 1 and state["aux"].count("reconcile") == 2, state["aux"]
  # the in-memo block was inserted after the title
  memo_text = pathlib.Path(memo).read_text()
  assert memo_text.index("# Footing verification memo") < memo_text.index("## Direct answers")
  assert "A1: The 2026-03 as-built survey governs" in memo_text
  # the ledger state file holds the audit state
  led = json.loads(pathlib.Path(os.path.join(tmp, "ple_state", "ledger.json")).read_text())
  assert led["state"]["audit_calls"] == 3 and led["state"]["audit_round"] == 2
  assert led["state"]["audit_pass"] is False
  assert any("v4 audit round 0: FAIL" in s for s in sess.logs), sess.logs[-8:]

  # ---- case B: audit passes on the first round -> stops at once -------
  tmp = tempfile.mkdtemp(prefix="ple_v4_rc_b_")
  da_path = os.path.join(tmp, "ple_state", "direct_answers.md")

  def write_first_b():
    return make_reply(calls=[
        ("write_file", {"path": os.path.join(tmp, "output", "memo.md"),
                        "content": V4_MEMO}),
        ("write_file", {"path": da_path, "content": V4_DA}),
    ])

  agent, out, sess, memo, state = _run_scripted(
      tmp, audit_replies=[v4_audit_reply(False)],
      worker_script=[write_first_b,
                     lambda: make_reply("Done: output/memo.md is written.")],
  )
  assert agent.audit_calls == 1 and agent.audit_pass is True, (agent.audit_calls, agent.audit_pass)
  assert agent.audit_round == 0 and agent.bits & serve.BIT_AUDITED
  assert not any("completeness auditor read your deliverable" in str(m.get("content"))
                 for m in agent.messages if m.get("role") == "user")
  assert state["aux"].count("audit") == 1 and state["aux"].count("reconcile") == 0

  # ---- case C: a DA defect bounces without an auditor call -------------
  tmp = tempfile.mkdtemp(prefix="ple_v4_rc_c_")
  da_path = os.path.join(tmp, "ple_state", "direct_answers.md")
  bad_da = V4_DA.split("A2:")[0]          # A2 missing

  def write_bad_da():
    return make_reply(calls=[
        ("write_file", {"path": os.path.join(tmp, "output", "memo.md"),
                        "content": V4_MEMO}),
        ("write_file", {"path": da_path, "content": bad_da}),
    ])

  def fix_da():
    return make_reply(calls=[
        ("write_file", {"path": da_path, "content": V4_DA}),
    ])

  agent, out, sess, memo, state = _run_scripted(
      tmp, audit_replies=[v4_audit_reply(False)],
      worker_script=[write_bad_da,
                     lambda: make_reply("Done: output/memo.md is written."),
                     fix_da,
                     lambda: make_reply("Fixed the direct answers file as asked.")],
  )
  da_prompts = [m for m in agent.messages
                if m.get("role") == "user"
                and "direct-answers file" in str(m.get("content"))]
  assert len(da_prompts) == 1, [p["content"][:120] for p in da_prompts]
  assert "DA_ID_MISSING: A2" in da_prompts[0]["content"]
  # the DA bounce used round 1 and no auditor call; the audit then ran at round 1
  assert state["aux"][:3] == ["ledger", "audit"], state["aux"]
  assert agent.audit_calls == 1 and agent.audit_pass is True, (agent.audit_calls, agent.audit_pass)
  assert agent.audit_round == 1, agent.audit_round

  # ---- case D: AUDIT_ROUNDS=0 -> the whole layer is inert --------------
  tmp = tempfile.mkdtemp(prefix="ple_v4_rc_d_")
  da_path = os.path.join(tmp, "ple_state", "direct_answers.md")

  def write_d():
    return make_reply(calls=[
        ("write_file", {"path": os.path.join(tmp, "output", "memo.md"),
                        "content": V4_MEMO}),
    ])

  agent, out, sess, memo, state = _run_scripted(
      tmp, audit_replies=[], worker_script=[write_d, lambda: make_reply("Done.")],
      audit_rounds=0,
  )
  assert agent.ledger is None and not (agent.bits & serve.BIT_LEDGER)
  assert state["aux"] == [], state["aux"]
  assert "Direct-answers contract" not in agent.messages[1]["content"]
  assert "## Direct answers" not in pathlib.Path(memo).read_text()
  assert not any(s.startswith("v4 ") for s in sess.logs), sess.logs[:5]

  # ---- case E: reconcile grows the ledger -> the DA check must see A3 ----
  tmp = tempfile.mkdtemp(prefix="ple_v4_rc_e_")
  da_path = os.path.join(tmp, "ple_state", "direct_answers.md")
  da_a3 = V4_DA + (
      "A3: The record fixes no separate unit rule beyond NFPA 92 Eq. 5.5.1"
      " for this item. | Basis: NFPA 92 Eq. 5.5.1 | Confidence: low\n"
  )
  rec_new = json.dumps({
      "map": [{"auditor": "R1", "ledger": "A1"}, {"auditor": "R2", "ledger": "NEW"}],
      "new": [{"ledger_id": "A3", "from": "R2", "kind": "number",
               "text": "State D* with its units", "check": "a D* value",
               "source_quote": "Recompute D* from the design fire"}],
  })

  def write_first_e():
    return make_reply(calls=[
        ("write_file", {"path": os.path.join(tmp, "output", "memo.md"),
                        "content": V4_MEMO}),
        ("write_file", {"path": da_path, "content": V4_DA}),
    ])

  def fix_da_a3():
    return make_reply(calls=[
        ("write_file", {"path": da_path, "content": da_a3}),
    ])

  agent, out, sess, memo, state = _run_scripted(
      tmp, audit_replies=[v4_audit_reply(True), v4_audit_reply(False)],
      reconcile_replies=[rec_new],
      worker_script=[write_first_e,
                     lambda: make_reply("Done: output/memo.md is written."),
                     lambda: make_reply("Patched the memo body for R2."),
                     fix_da_a3,
                     lambda: make_reply("Added A3 and fixed the memo.")],
  )
  da_prompts = [m["content"] for m in agent.messages
                if m.get("role") == "user"
                and "direct-answers file" in str(m.get("content"))]
  assert len(da_prompts) == 1, [p[:140] for p in da_prompts]
  assert "DA_ID_MISSING: A3" in da_prompts[0], da_prompts[0][:400]
  # the audit-fix prompt's state line already names A3 as unanswered
  afix = [m["content"] for m in agent.messages if m.get("role") == "user"
          and "completeness auditor read your deliverable" in str(m.get("content"))]
  assert afix and "A1..A3" in afix[0] and "Next unanswered: A3" in afix[0], afix[-1][-400:]
  assert state["aux"] == ["ledger", "audit", "reconcile", "audit"], state["aux"]
  assert agent.audit_calls == 2 and agent.audit_pass is True, (agent.audit_calls, agent.audit_pass)
  assert agent.audit_round == 2 and agent.bits & serve.BIT_AUDITED

  # ---- case F: DA still fails after the last round -> no auditor call ----
  tmp = tempfile.mkdtemp(prefix="ple_v4_rc_f_")
  da_path = os.path.join(tmp, "ple_state", "direct_answers.md")
  bad_da = V4_DA.split("A2:")[0]

  def write_first_f():
    return make_reply(calls=[
        ("write_file", {"path": os.path.join(tmp, "output", "memo.md"),
                        "content": V4_MEMO}),
        ("write_file", {"path": da_path, "content": bad_da}),
    ])

  agent, out, sess, memo, state = _run_scripted(
      tmp, audit_replies=[],
      worker_script=[write_first_f,
                     lambda: make_reply("Done: output/memo.md is written."),
                     lambda: make_reply("Patched the memo body."),
                     lambda: make_reply("Patched the memo body again.")],
  )
  assert state["aux"] == ["ledger"], state["aux"]         # no auditor call at all
  assert agent.audit_calls == 0 and agent.audit_pass is False
  assert agent.audit_round == 2 and not (agent.bits & serve.BIT_AUDITED)
  assert agent.bits & serve.BIT_VERIFIED                  # the v3.8 verifier ran
  da_prompts = [m for m in agent.messages if m.get("role") == "user"
                and "direct-answers file" in str(m.get("content"))]
  assert len(da_prompts) == 2, len(da_prompts)
  assert any("direct answers: final round reached" in s for s in sess.logs), sess.logs[-6:]
  assert "## Direct answers" not in pathlib.Path(memo).read_text()
  print("  group 7 round controller ok")


# --------------------------------------------------------------------------
# group 7b: gate-exhausted path still runs v4_gate + hc_gate (0c37143)
# --------------------------------------------------------------------------
def test_gate_exhausted_runs_v4_and_hc_gates():
  """Two gate rejects -> ensure_deliverable fallback -> v4_gate + hc_gate run.

  Run 50463916023 (footing): the deliverable gate rejected the final answer
  twice, then `elif gate_attempts >= DELIVERABLE_GATE_ATTEMPTS` stored the
  fallback and fell straight into the verifier: the v4/hc gates lived inside
  the gate-passed branch only (ledger n=15, but no DA / audit / hc line).
  0c37143 moved both gates behind the sticky BIT_DELIVERABLE check.
  """
  tmp = tempfile.mkdtemp(prefix="ple_v4_gate_exh_")
  outs = os.path.join(tmp, "output")
  os.makedirs(outs, exist_ok=True)
  memo = os.path.join(outs, "memo.md")
  inst = (
      f"Write a verification memo to `{memo}`.\n"
      "State which benchmark elevation governs. Recompute D* from the design"
      " fire.\n"
  )
  sess = FakeSession(tmp, inst, seconds=3600)
  state = {"worker": 0, "verifier": 0, "gates": [], "aux": []}
  old = (serve.AUDIT_ROUNDS, serve.HARDCHECK_ENABLED, serve.HC_ROUNDS,
         serve.STATE_DIR)
  serve.AUDIT_ROUNDS = 2
  serve.HARDCHECK_ENABLED = True
  serve.HC_ROUNDS = 2
  serve.STATE_DIR = os.path.join(tmp, "ple_state")

  async def fake_complete(self, tool_choice="auto", reserve=None, head=None):
    first = self.messages[0]["content"]
    if "independent verifier" in first:
      reply = V4_VERIFIER_SCRIPT[state["verifier"] % len(V4_VERIFIER_SCRIPT)]()
      state["verifier"] += 1
    else:
      # the worker never writes a file: every final answer is text only
      reply = make_reply("Done: the memo is written to output/memo.md.")
      state["worker"] += 1
    self.prompt_tokens = 100
    self.total_tokens += 100
    return reply

  async def fake_aux(self, messages, max_tokens, timeout_sec, model=None):
    sysmsg = messages[0]["content"]
    if "requirements clerk" in sysmsg:
      state["aux"].append("ledger")
      return V4_LEDGER_REPLY, None
    state["aux"].append("other")
    return "{}", None

  async def spy_v4(self):
    state["gates"].append(("v4", self.gate_attempts,
                           bool(self.bits & serve.BIT_DELIVERABLE)))
    return "pass"

  async def spy_hc(self):
    state["gates"].append(("hc", self.gate_attempts,
                           bool(self.bits & serve.BIT_DELIVERABLE)))
    return "pass"

  orig_c, orig_a = serve.Agent.complete, serve.Agent.aux_complete
  orig_v4, orig_hc = serve.Agent.v4_gate, serve.Agent.hc_gate

  async def main():
    agent = serve.Agent(sess)
    serve.Agent.complete = fake_complete
    serve.Agent.aux_complete = fake_aux
    serve.Agent.v4_gate = spy_v4
    serve.Agent.hc_gate = spy_hc
    try:
      out = await agent.run()
    finally:
      serve.Agent.complete = orig_c
      serve.Agent.aux_complete = orig_a
      serve.Agent.v4_gate = orig_v4
      serve.Agent.hc_gate = orig_hc
      (serve.AUDIT_ROUNDS, serve.HARDCHECK_ENABLED, serve.HC_ROUNDS,
       serve.STATE_DIR) = old
    return agent, out

  agent, out = asyncio.run(main())
  # two gate rejects, then the third final answer takes the exhausted path
  assert state["worker"] == 3, state
  assert agent.gate_attempts == 2, agent.gate_attempts
  rejects = [s for s in sess.logs if "deliverable gate rejected final answer" in s]
  assert len(rejects) == 2, [s[:120] for s in rejects]
  # the fallback deliverable was written and verified
  assert getattr(agent, "_fallback_done", False) is True
  assert os.path.exists(memo) and os.path.getsize(memo) > 0
  assert pathlib.Path(memo).read_text().startswith("# Answer written by the harness fallback")
  # both gates were reached on the exhausted path, with BIT_DELIVERABLE set
  assert state["gates"] == [("v4", 2, True), ("hc", 2, True)], state["gates"]
  assert agent.bits & serve.BIT_DELIVERABLE
  assert agent.bits & serve.BIT_VERIFIED
  # the v3.8 verifier still ran (2 scripted steps) and the run returned text
  assert state["verifier"] == 2, state["verifier"]
  assert out and out.startswith("Done"), out
  print("  group 7b gate-exhausted v4/hc ok")


# --------------------------------------------------------------------------
# group 7c: the last audit round is skipped when the previous audit round
# already had missing=[] (only unverified / partial quotes were left):
# a FAIL at the last round can no longer bounce, so the call buys nothing.
# --------------------------------------------------------------------------
def audit_reply_unverified_only():
  """R1 answered verbatim; R2 answered with a paraphrase -> unverified only."""
  return json.dumps({
      "requirements": [
          {"id": "R1", "kind": "conflict", "asks": "State which benchmark elevation governs",
           "source": "which benchmark elevation governs", "status": "answered",
           "quote": V4_QUOTE1, "where": "body", "why": "names the survey"},
          {"id": "R2", "kind": "number", "asks": "Recompute D* from the design fire",
           "source": "Recompute D* from the design fire", "status": "answered",
           "quote": "D* equals 9.99 m using H = 12.6 m and Q = 8.5 m3/s in this memo",
           "where": "body", "why": "states the value (paraphrase, not verbatim)"},
      ],
      "missing": [],
      "likely_failed_criteria": [],
  })


def test_audit_last_round_skip_when_prev_missing_empty():
  # ---- case A: round 0 failed with missing=[] (unverified R2 only) ------
  tmp = tempfile.mkdtemp(prefix="ple_v4_rc_g_")
  da_path = os.path.join(tmp, "ple_state", "direct_answers.md")

  def write_first_g():
    return make_reply(calls=[
        ("write_file", {"path": os.path.join(tmp, "output", "memo.md"),
                        "content": V4_MEMO}),
        ("write_file", {"path": da_path, "content": V4_DA}),
    ])

  agent, out, sess, memo, state = _run_scripted(
      tmp, audit_rounds=1,
      audit_replies=[audit_reply_unverified_only(), v4_audit_reply(True)],
      worker_script=[
          write_first_g,
          lambda: make_reply("Done: output/memo.md is written."),
          lambda: make_reply("Patched: the D* quote now matches the memo."),
      ],
  )
  assert state["aux"][:3] == ["ledger", "audit", "reconcile"], state["aux"]
  assert state["aux"].count("audit") == 1, state["aux"]  # 2nd reply never used
  assert agent.audit_calls == 1 and agent.audit_pass is False
  assert agent.audit_round == 1 and agent.audit_last_round == 1
  assert agent.audit_log[-1]["missing"] == []
  assert agent.audit_log[-1]["unverified"] == ["R2"]
  assert any("v4 audit round 0: FAIL missing=[] unverified=['R2']" in s
             for s in sess.logs), sess.logs[-8:]
  assert any("v4 audit: skipped (last round; previous missing=[]" in s
             for s in sess.logs), sess.logs[-8:]
  assert not any("final round reached" in s for s in sess.logs), sess.logs[-8:]
  assert agent.bits & serve.BIT_VERIFIED and out
  assert not (agent.bits & serve.BIT_AUDITED)
  # the skipped last round is not retried on a later final answer
  assert asyncio.run(agent.v4_gate()) == "skip"

  # ---- case B: previous round had missing=['R2'] -> last round still runs
  tmp = tempfile.mkdtemp(prefix="ple_v4_rc_h_")
  da_path = os.path.join(tmp, "ple_state", "direct_answers.md")

  def write_first_h():
    return make_reply(calls=[
        ("write_file", {"path": os.path.join(tmp, "output", "memo.md"),
                        "content": V4_MEMO}),
        ("write_file", {"path": da_path, "content": V4_DA}),
    ])

  agent, out, sess, memo, state = _run_scripted(
      tmp, audit_rounds=1,
      audit_replies=[v4_audit_reply(True), v4_audit_reply(True)],
      worker_script=[
          write_first_h,
          lambda: make_reply("Done: output/memo.md is written."),
          lambda: make_reply("Patched: added the missing D* discussion."),
      ],
  )
  assert state["aux"].count("audit") == 2, state["aux"]
  assert agent.audit_calls == 2 and agent.audit_pass is False
  assert agent.audit_round == 1 and agent.audit_last_round == 1
  assert not any("skipped (last round" in s for s in sess.logs), sess.logs[-8:]
  assert any("v4 audit: final round reached; residual missing=['R2']" in s
             for s in sess.logs), sess.logs[-8:]
  print("  group 7c audit last-round skip ok")


# --------------------------------------------------------------------------
# group 7d: an existing in-memo Direct answers block is rewritten in place
# from the state direct_answers.md (never skipped as a stale snapshot)
# --------------------------------------------------------------------------
def test_memo_block_replace_syncs_with_da_state():
  lines1 = ["A1: The 2026 as-built survey governs. | Basis: R-204 1.2 | Confidence: high"]
  lines2 = [
      "A1: The 2026-03 as-built survey governs (rechecked). | Basis: R-204 1.2 | Confidence: high",
      "A2: D* equals 3.74 m. | Basis: NFPA 92 5.5.1 | Confidence: med",
  ]

  # ---- md: replace in place, idempotent when unchanged -----------------
  text = "# Verification memo\n\nBody line one.\nSecond paragraph.\n"
  assert serve.md_block_replace(text, lines1) is None          # no block yet
  out = serve.md_block_insert(text, lines1)
  assert out is not None and "## Direct answers" in out
  assert serve.md_block_replace(out, lines1) is None           # unchanged -> no-op
  rep = serve.md_block_replace(out, lines2)
  assert rep is not None
  assert (rep.index("# Verification memo") < rep.index("## Direct answers")
          < rep.index("A1: The 2026-03") < rep.index("Body line one")), rep
  assert "A1: The 2026 as-built survey governs." not in rep
  assert "A2: D* equals 3.74 m." in rep and "Second paragraph." in rep
  assert serve.md_block_replace(rep, lines2) is None
  assert serve.md_block_insert(rep, lines2) is None            # block still present
  # a heading with no A-lines is left alone (conservative)
  bare = "# Memo\n\n## Direct answers\n\n(see the appendix)\n"
  assert serve.md_block_replace(bare, lines2) is None

  # ---- docx: replace the block paragraphs in place ---------------------
  tmpd = pathlib.Path(tempfile.mkdtemp(prefix="ple_v4_br_"))
  docx = tmpd / "memo.docx"
  make_docx(docx)
  data = docx.read_bytes()
  ins = serve.docx_block_insert(data, lines1)
  assert ins is not None and serve.docx_block_insert(ins, lines1) is None
  assert serve.docx_block_replace(ins, lines1) is None
  rep_d = serve.docx_block_replace(ins, lines2)
  assert rep_d is not None
  txt = serve._docx_text(rep_d)
  assert "A1: The 2026-03 as-built survey governs (rechecked)." in txt, txt
  assert "A2: D* equals 3.74 m." in txt, txt
  assert "A1: The 2026 as-built survey governs. |" not in txt, txt
  assert txt.count("Direct answers") == 1, txt
  assert serve.docx_block_replace(rep_d, lines2) is None
  assert serve.docx_block_insert(rep_d, lines2) is None
  with zipfile.ZipFile(io.BytesIO(rep_d)) as z:
    assert "[Content_Types].xml" in z.namelist()             # other members kept

  # ---- Agent.insert_memo_block: stale block follows the state DA -------
  tmp = tempfile.mkdtemp(prefix="ple_v4_br2_")
  outdir = os.path.join(tmp, "output")
  os.makedirs(outdir, exist_ok=True)
  os.makedirs(os.path.join(tmp, "ple_state"), exist_ok=True)
  memo = os.path.join(outdir, "memo.md")
  da_path = os.path.join(tmp, "ple_state", "direct_answers.md")
  inst = f"Write a verification memo to `{memo}`. State the acceptance basis."
  sess = FakeSession(tmp, inst, seconds=3600)
  old_state = serve.STATE_DIR
  serve.STATE_DIR = os.path.join(tmp, "ple_state")

  async def go():
    with open(memo, "w") as f:
      f.write(V4_MEMO)
    with open(da_path, "w") as f:
      f.write(V4_DA)
    ag = serve.Agent(sess)
    r1 = await ag.insert_memo_block()
    t1 = pathlib.Path(memo).read_text()
    r2 = await ag.insert_memo_block()                  # unchanged -> no-op
    t2 = pathlib.Path(memo).read_text()
    # direct_answers.md changes -> the memo block must follow it
    new_da = V4_DA.replace("D* equals 3.74 m using H 12.6 m and Q 8.5 m3/s.",
                           "D* equals 3.74 m (recomputed, 2 dp).")
    assert new_da != V4_DA
    with open(da_path, "w") as f:
      f.write(new_da)
    r3 = await ag.insert_memo_block(tag="re-inserted")
    t3 = pathlib.Path(memo).read_text()
    r4 = await ag.insert_memo_block()
    return r1, r2, r3, r4, t1, t2, t3

  try:
    r1, r2, r3, r4, t1, t2, t3 = asyncio.run(go())
  finally:
    serve.STATE_DIR = old_state
  assert (r1, r2, r3, r4) == (True, False, True, False), (r1, r2, r3, r4)
  assert "## Direct answers" in t1 and t1 == t2
  assert "D* equals 3.74 m (recomputed, 2 dp)." in t3
  assert t3.count("## Direct answers") == 1
  assert "D* equals 3.74 m using H 12.6 m and Q 8.5 m3/s." not in t3
  assert (t3.index("# Footing verification memo") < t3.index("## Direct answers")
          < t3.index("D* equals 3.74 m (recomputed")), t3
  logs = "\n".join(sess.logs)
  assert "v4 memo block: inserted after the title" in logs, logs
  assert "v4 memo block: re-inserted (replaced) after the title" in logs, logs
  print("  group 7d memo block replace ok")


# --------------------------------------------------------------------------
# aux call over real HTTP (stub gateway, non-streaming JSON)
# --------------------------------------------------------------------------
def test_aux_complete_http():
  import threading
  from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
  import openai

  seen = {}

  class H(BaseHTTPRequestHandler):
    def log_message(self, *a):  # silence
      pass

    def do_POST(self):
      n = int(self.headers.get("Content-Length") or 0)
      body = json.loads(self.rfile.read(n) or b"{}")
      seen["body"] = body
      if seen.get("once") and "max_tokens" in body:
        # mimic an endpoint that only accepts max_completion_tokens
        self.send_response(400)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps({"error": {
            "message": "Unknown parameter: 'max_tokens'.",
            "type": "invalid_request_error"}}).encode())
        return
      out = {
          "id": "c1", "object": "chat.completion", "created": 0,
          "model": body.get("model"),
          "choices": [{"index": 0, "finish_reason": "stop", "message": {
              "role": "assistant", "content": "{\"items\": []}"}}],
          "usage": {"prompt_tokens": 11, "completion_tokens": 7,
                    "total_tokens": 18},
      }
      data = json.dumps(out).encode()
      self.send_response(200)
      self.send_header("Content-Type", "application/json")
      self.send_header("Content-Length", str(len(data)))
      self.end_headers()
      self.wfile.write(data)

  srv = ThreadingHTTPServer(("127.0.0.1", 0), H)
  threading.Thread(target=srv.serve_forever, daemon=True).start()
  old_client = serve.client
  serve.client = openai.AsyncOpenAI(
      base_url=f"http://127.0.0.1:{srv.server_address[1]}/v1",
      api_key="sk-test", max_retries=0, timeout=30)
  tmp = tempfile.mkdtemp(prefix="ple_v4_aux_")

  async def go():
    sess = FakeSession(tmp, "x")
    agent = serve.Agent(sess)
    text, usage = await agent.aux_complete(
        [{"role": "system", "content": "s"}, {"role": "user", "content": "u"}],
        120, 20)
    await agent.report_aux("m-audit", usage)
    seen["once"] = True
    text2, usage2 = await agent.aux_complete(
        [{"role": "system", "content": "s"}, {"role": "user", "content": "u"}],
        120, 20)
    await agent.report_aux("m-audit", usage2)
    return agent, text, usage, text2, usage2, sess

  try:
    agent, text, usage, text2, usage2, sess = asyncio.run(go())
  finally:
    serve.client = old_client
    srv.shutdown()
  assert json.loads(text) == {"items": []}, text
  assert usage.prompt_tokens == 11 and usage.completion_tokens == 7
  assert json.loads(text2) == {"items": []}, text2
  assert usage2 is not None
  # temperature 0 was requested; the retry switched to max_completion_tokens
  assert seen["body"]["messages"][1]["content"] == "u"
  assert "max_completion_tokens" in seen["body"], seen["body"]
  assert agent.total_tokens == 18 + 18, agent.total_tokens
  assert len(sess.usage_calls) == 2 and sess.usage_calls[0][0] == "m-audit"
  assert sess.usage_calls[0][1:3] == (11, 7), sess.usage_calls[0]
  print("  aux_complete over HTTP ok")


# --------------------------------------------------------------------------
# group 7e: the deliverable gate resolves `output/` for a bare deliverable
# name, and the fallback never writes a text stub under a real (non-text)
# deliverable's own name.  50463916023 footing: the instruction names the memo
# as a bare `Thelbridge_Verification_Memo_Item051_BlockC.docx`, the model wrote
# it to output/, the gate looked only at the bare name -> 2 rejects ->
# ensure_deliverable() wrote a 3.6 KB `.docx` text stub at the root, and the
# grader scored that stub instead of the 42 KB memo in output/.
# --------------------------------------------------------------------------
FOOTING_MEMO_NAME = "Thelbridge_Verification_Memo_Item051_BlockC.docx"
FOOTING_TAIL = (
    "Use the attached memorandum form and keep its sections. Write it from"
    " Rahul Nimkar, Geotechnical Reviewer, to Adrian Vance, Project Engineer,"
    " copied to Rachel Marlbeck. Save it as " + FOOTING_MEMO_NAME
)


def test_gate_resolves_output_dir_and_safe_fallback():
  # ---- 1a: a bare deliverable name is found at output/<name> ------------
  tmp = tempfile.mkdtemp(prefix="ple_v4_gatefix_")
  inst = "Do the job.\n\n" + FOOTING_TAIL
  sess = FakeSession(tmp, inst, seconds=3600)
  agent = serve.Agent(sess)
  assert agent.deliverables == [FOOTING_MEMO_NAME], agent.deliverables
  assert agent.output_contract == [], agent.output_contract
  outs = os.path.join(tmp, "output")
  os.makedirs(outs, exist_ok=True)
  memo = os.path.join(outs, FOOTING_MEMO_NAME)
  pathlib.Path(memo).write_bytes(b"PK\x03\x04" + b"m" * 2048)
  ok, detail = asyncio.run(agent.check_deliverables())
  assert ok is True, detail
  assert "(at " in detail and memo in detail and "bytes" in detail, detail
  # list_deliverable_files() (memo_target / audit text) resolves it too
  files = asyncio.run(agent.list_deliverable_files())
  assert [f["path"] for f in files] == [os.path.realpath(memo)], files

  # ---- 1b: run(): gate passes, no stub, no reject ------------------------
  tmp2 = tempfile.mkdtemp(prefix="ple_v4_gatefix_run_")
  outs2 = os.path.join(tmp2, "output")
  os.makedirs(outs2, exist_ok=True)
  memo2 = os.path.join(outs2, FOOTING_MEMO_NAME)
  sess2 = FakeSession(tmp2, "Do the job.\n\n" + FOOTING_TAIL, seconds=3600)
  state = {"worker": 0, "gates": []}
  old = (serve.AUDIT_ROUNDS, serve.HARDCHECK_ENABLED, serve.HC_ROUNDS,
         serve.VERIFY_ROUNDS, serve.STATE_DIR)
  serve.AUDIT_ROUNDS = 2
  serve.HARDCHECK_ENABLED = True
  serve.HC_ROUNDS = 2
  serve.VERIFY_ROUNDS = 0  # isolated: the gate path is what is under test
  serve.STATE_DIR = os.path.join(tmp2, "ple_state")
  payload = "# Footing memo\n\nReal memo body written by the worker.\n"

  def worker_replies():
    return [
        make_reply(calls=[("write_file", {
            "path": "output/" + FOOTING_MEMO_NAME, "content": payload})]),
        make_reply("Done: the memo is saved."),
    ]

  script = worker_replies()

  async def fake_complete(self, tool_choice="auto", reserve=None, head=None):
    reply = script[min(state["worker"], len(script) - 1)]
    state["worker"] += 1
    self.prompt_tokens = 100
    self.total_tokens += 100
    return reply

  async def spy_v4(self):
    state["gates"].append(("v4", self.gate_attempts,
                           bool(self.bits & serve.BIT_DELIVERABLE)))
    return "pass"

  async def spy_hc(self):
    state["gates"].append(("hc", self.gate_attempts,
                           bool(self.bits & serve.BIT_DELIVERABLE)))
    return "pass"

  orig_c = serve.Agent.complete
  orig_v4, orig_hc = serve.Agent.v4_gate, serve.Agent.hc_gate

  async def main():
    a = serve.Agent(sess2)
    serve.Agent.complete = fake_complete
    serve.Agent.v4_gate = spy_v4
    serve.Agent.hc_gate = spy_hc
    try:
      return a, await a.run()
    finally:
      serve.Agent.complete = orig_c
      serve.Agent.v4_gate = orig_v4
      serve.Agent.hc_gate = orig_hc
      (serve.AUDIT_ROUNDS, serve.HARDCHECK_ENABLED, serve.HC_ROUNDS,
       serve.VERIFY_ROUNDS, serve.STATE_DIR) = old

  agent2, out = asyncio.run(main())
  assert state["worker"] == 2, state
  assert agent2.gate_attempts == 0, agent2.gate_attempts
  rejects = [s for s in sess2.logs if "deliverable gate rejected" in s]
  assert rejects == [], rejects
  fbs = [s for s in sess2.logs if "deliverable fallback" in s]
  assert fbs == [], fbs
  # no root-level stub under the real memo's name; the real memo is intact
  assert not os.path.exists(os.path.join(tmp2, FOOTING_MEMO_NAME))
  assert pathlib.Path(memo2).read_text() == payload
  assert agent2.bits & serve.BIT_DELIVERABLE
  assert state["gates"] == [("v4", 0, True), ("hc", 0, True)], state["gates"]
  assert out.startswith("Done"), out

  # ---- 1c: nothing written -> fallback goes to <stem>.md, not <name>.docx
  tmp3 = tempfile.mkdtemp(prefix="ple_v4_gatefix_fb_")
  sess3 = FakeSession(tmp3, "Do the job.\n\n" + FOOTING_TAIL, seconds=3600)
  agent3 = serve.Agent(sess3)
  assert agent3.fallback_target() == FOOTING_MEMO_NAME[:-5] + ".md", (
      agent3.fallback_target())
  cwd = os.getcwd()
  try:
    os.chdir(tmp3)
    ok3 = asyncio.run(agent3.ensure_deliverable("The memo: D* equals 3.74 m."))
  finally:
    os.chdir(cwd)
  assert ok3 is True
  assert not os.path.exists(os.path.join(tmp3, FOOTING_MEMO_NAME))
  fb = os.path.join(tmp3, FOOTING_MEMO_NAME[:-5] + ".md")
  assert os.path.exists(fb), os.listdir(tmp3)
  txt = pathlib.Path(fb).read_text()
  assert txt.startswith("# Answer written by the harness fallback"), txt[:80]
  assert "3.74" in txt
  assert any("deliverable fallback: wrote" in s and "verified" in s
             for s in sess3.logs), sess3.logs

  # ---- 1d: an existing non-empty fallback file is kept, never overwritten
  tmp4 = tempfile.mkdtemp(prefix="ple_v4_gatefix_keep_")
  fb4 = os.path.join(tmp4, FOOTING_MEMO_NAME[:-5] + ".md")
  pathlib.Path(fb4).write_text("my own working notes")
  sess4 = FakeSession(tmp4, "Do the job.\n\n" + FOOTING_TAIL, seconds=3600)
  agent4 = serve.Agent(sess4)
  cwd = os.getcwd()
  try:
    os.chdir(tmp4)
    ok4 = asyncio.run(agent4.ensure_deliverable("stub text that must not land"))
  finally:
    os.chdir(cwd)
  assert ok4 is True
  assert pathlib.Path(fb4).read_text() == "my own working notes"
  assert any("kept existing" in s for s in sess4.logs), sess4.logs
  assert not os.path.exists(os.path.join(tmp4, FOOTING_MEMO_NAME))

  # ---- 1e: plain-text paths and directory contracts keep their old target
  plain = serve.Agent(FakeSession(
      tempfile.mkdtemp(prefix="ple_v4_gatefix_txt_"),
      "Write the file `output/answer.txt` holding the result.", 3600))
  assert plain.fallback_target().endswith("output/answer.txt"), (
      plain.fallback_target())
  dtmp = tempfile.mkdtemp(prefix="ple_v4_gatefix_dir_")
  dirt = serve.Agent(FakeSession(
      dtmp, "Do it.\n\n## Where to put your answer\n\nSave the files under"
      " `output/` in this workspace.", 3600))
  assert dirt.deliverables[0] == dtmp.rstrip("/") + "/output", dirt.deliverables
  assert dirt.fallback_target() == dtmp.rstrip("/") + "/output/answer.md", (
      dirt.fallback_target())

  # ---- 1f: the nudge sees a bare name that lives in output/ -------------
  if serve.DELIVERABLE_NUDGE_AT:
    ntmp = tempfile.mkdtemp(prefix="ple_v4_gatefix_nudge_")
    nsess = FakeSession(ntmp, "Do the job.\n\n" + FOOTING_TAIL, seconds=3600)
    nagent = serve.Agent(nsess)
    nagent.tool_rounds = serve.DELIVERABLE_NUDGE_AT[0]
    nagent.messages = [{"role": "tool", "content": "wrote file"}]
    os.makedirs(os.path.join(ntmp, "output"), exist_ok=True)
    pathlib.Path(os.path.join(ntmp, "output", FOOTING_MEMO_NAME)).write_text(
        "memo")
    asyncio.run(nagent.nudge_deliverable())
    assert nagent.deliverable_nudges == 0, nagent.messages[-1]
    pathlib.Path(os.path.join(ntmp, "output", FOOTING_MEMO_NAME)).unlink()
    asyncio.run(nagent.nudge_deliverable())
    assert nagent.deliverable_nudges == 1
    assert "[harness] No deliverable file exists yet" in nagent.messages[-1][
        "content"]
  print("  group 7e gate output/ resolution + safe fallback ok")


# --------------------------------------------------------------------------
# group 7f: a prose mention of "Direct answers" in a .docx must not suppress
# the block insert.  50479388143 shoring: the memo paragraph read "DIRECT
# ANSWERS BLOCK: Item 048 ... is VERIFIED ..." and docx_block_insert treated
# any occurrence of the words as "block already present" -> silent no-op, the
# memo ended with no Direct answers block at all.
# --------------------------------------------------------------------------
def _docx_with_paras(paras):
  """Minimal .docx bytes: one plain <w:p> per string (no styles)."""
  body = "".join(
      "<w:p><w:r><w:t xml:space=\"preserve\">" + p + "</w:t></w:r></w:p>"
      for p in paras
  )
  xml = (
      '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
      '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml'
      '/2006/main"><w:body>' + body + "</w:body></w:document>"
  )
  buf = io.BytesIO()
  with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("[Content_Types].xml", "<Types/>")
    z.writestr("word/document.xml", xml)
  return buf.getvalue()


def test_docx_block_insert_skips_prose_mention():
  lines1 = ["A1: The 2026-03 as-built survey governs. | Basis: R-204 1.2"
            " | Confidence: high"]
  lines2 = ["A1: The 2026-03 as-built survey governs (rechecked). | Basis: R-204"
            " 1.2 | Confidence: high",
            "A2: D* equals 3.74 m. | Basis: NFPA 92 5.5.1 | Confidence: med"]
  # ---- 7f-1: shoring-like memo: prose "DIRECT ANSWERS BLOCK: ..." paragraph
  data = _docx_with_paras([
      "THELBRIDGE PROJECT MANAGEMENT SERVICES",
      "To: Rachel Marlbeck, University Program Director",
      "Subject: Verification Memorandum - Item 048, Block B",
      "DIRECT ANSWERS BLOCK: Item 048 - Kesterline Block B shoring design -"
      " is VERIFIED on the basis of the Rev.2 supplement.",
      "1.  PURPOSE",
      "This memorandum addresses Register Item 048.",
  ])
  out = serve.docx_block_insert(data, lines1)
  assert out is not None, "a prose mention must not count as a present block"
  txt = serve._docx_text(out)
  assert "Direct answers" in txt and lines1[0] in txt, txt
  assert "DIRECT ANSWERS BLOCK: Item 048" in txt     # the prose stays
  assert (txt.index("THELBRIDGE PROJECT MANAGEMENT SERVICES")
          < txt.index("Direct answers") < txt.index("To: Rachel Marlbeck")), txt
  # idempotent now that the heading paragraph is there; replace rewrites it
  assert serve.docx_block_insert(out, lines1) is None
  rep = serve.docx_block_replace(out, lines2)
  assert rep is not None
  t2 = serve._docx_text(rep)
  assert lines2[0] in t2 and lines2[1] in t2 and lines1[0] not in t2, t2
  assert t2.count("Direct answers") == 1, t2      # the heading only
  assert "DIRECT ANSWERS BLOCK: Item 048" in t2    # prose untouched
  assert serve.docx_block_replace(rep, lines2) is None

  # ---- 7f-1b: a bare "Direct answers" heading with no A lines under it is
  # not "already present": the lines are added right below it, one heading
  bare = _docx_with_paras(["Verification memo", "Direct answers", "Body."])
  outb = serve.docx_block_insert(bare, lines1)
  assert outb is not None, "bare heading without A lines is not a block"
  tb = serve._docx_text(outb)
  assert lines1[0] in tb and tb.count("Direct answers") == 1, tb
  assert tb.index("Verification memo") < tb.index("Direct answers") < tb.index("Body."), tb
  assert serve.docx_block_insert(outb, lines1) is None
  # heading + A lines = present even when the lines are not exactly `lines`
  assert serve.docx_block_insert(outb, lines2) is None

  # ---- 7f-2: replace prefers the heading paragraph over an earlier mention
  data2 = _docx_with_paras([
      "Verification memo",
      "DIRECT ANSWERS BLOCK: prose mention near the top of the memo.",
      "Direct answers",
      "A1: old line one | Basis: x | Confidence: low",
      "A2: old line two | Basis: y | Confidence: low",
      "1. PURPOSE",
  ])
  rep2 = serve.docx_block_replace(data2, lines2)
  assert rep2 is not None, "heading paragraph must be preferred over prose"
  t3 = serve._docx_text(rep2)
  assert lines2[0] in t3 and lines2[1] in t3, t3
  assert "old line one" not in t3 and "old line two" not in t3, t3
  assert "DIRECT ANSWERS BLOCK: prose mention" in t3

  # ---- 7f-3: Agent.insert_memo_block on a prose-mention memo inserts and
  # logs; the second call is a logged no-op (never silent again)
  tmp = tempfile.mkdtemp(prefix="ple_v4_7f_")
  outdir = os.path.join(tmp, "output")
  os.makedirs(outdir, exist_ok=True)
  st = os.path.join(tmp, "ple_state")
  os.makedirs(st, exist_ok=True)
  memo = os.path.join(outdir, "Thelbridge_Verification_Memo_Item048_BlockB.docx")
  pathlib.Path(memo).write_bytes(data)
  pathlib.Path(os.path.join(st, "direct_answers.md")).write_text(V4_DA)
  inst = f"Write a verification memo to `{memo}`. State the basis."
  sess = FakeSession(tmp, inst, seconds=3600)
  old_state = serve.STATE_DIR
  serve.STATE_DIR = st

  async def go():
    ag = serve.Agent(sess)
    r1 = await ag.insert_memo_block()
    r2 = await ag.insert_memo_block()
    return r1, r2

  try:
    r1, r2 = asyncio.run(go())
  finally:
    serve.STATE_DIR = old_state
  assert (r1, r2) == (True, False), (r1, r2)
  final = serve._docx_text(pathlib.Path(memo).read_bytes())
  assert "Direct answers" in final and "A2: D* equals 3.74 m" in final, final
  logs = "\n".join(sess.logs)
  assert "v4 memo block: inserted after the title" in logs, logs
  assert "v4 memo block: inserted no-op" in logs, logs
  print("  group 7f docx block insert skips prose mention ok")


# --------------------------------------------------------------------------
# group 7g: M7 budget convergence is deferred until the first v4 audit call
# (run B/C: >2.5M-token tasks entered convergence before their first gate,
#  v4_gate skipped on convergence -> no DA check, no audit at all); and under
#  convergence the deterministic DA parse is still logged (QA Phase A, log
#  only: the deliverable is not touched).
# --------------------------------------------------------------------------
V4_DA_ONLY_A1 = (
    "# Direct answers\n"
    "A1: The 2026-03 as-built survey governs because it is the later signed"
    " revision. | Basis: R-204 cover sheet \u00a71.2 | Confidence: high\n"
)


def _run_conv_scripted(tmp, *, defer, variant="plain"):
  """Runs Agent.run() with HARDCHECK on, a scripted worker, and a token
  counter that crosses HC_BUDGET_PROMPT_TOKENS right after the first call.

  variant:
    "plain"        - DA ok at the first gate -> audit round 0 -> convergence.
    "repair"       - backfeed/shoring type: first DA misses A2 -> DA patch
                     round 1 -> DA ok -> audit round 1 -> convergence.
    "conv_da_fail" - audit round 0 bounced, convergence ON, then the worker
                     breaks direct_answers.md; the convergence DA parse must
                     only log FAIL and must not bounce the worker again.
  """
  outs = os.path.join(tmp, "output")
  os.makedirs(outs, exist_ok=True)
  memo = os.path.join(outs, "memo.md")
  da_path = os.path.join(tmp, "ple_state", "direct_answers.md")
  inst = (
      f"Write a verification memo to `{memo}`.\n"
      "State which benchmark elevation governs. Recompute D* from the design"
      " fire.\n"
  )
  sess = FakeSession(tmp, inst, seconds=3600)
  state = {"worker": 0, "verifier": 0, "aux": [], "memo_last": None,
           "hc_gate_calls": 0}
  old = (serve.AUDIT_ROUNDS, serve.HARDCHECK_ENABLED, serve.HC_ROUNDS,
         serve.STATE_DIR, serve.HC_BUDGET_DEFER_AUDIT)
  serve.AUDIT_ROUNDS = 2
  serve.HARDCHECK_ENABLED = True
  serve.HC_ROUNDS = 2
  serve.HC_BUDGET_DEFER_AUDIT = defer
  serve.STATE_DIR = os.path.join(tmp, "ple_state")

  def write_first(da=V4_DA):
    return make_reply(calls=[
        ("write_file", {"path": memo, "content": V4_MEMO}),
        ("write_file", {"path": da_path, "content": da}),
    ])

  if variant == "plain":
    worker = [
        write_first,
        lambda: make_reply("Done: output/memo.md and direct_answers.md written."),
        lambda: make_reply("Patched: added the missing D* discussion."),
    ]
    audit_script = [v4_audit_reply(True)]
  elif variant == "repair":
    worker = [
        lambda: write_first(V4_DA_ONLY_A1),
        lambda: make_reply("Done: output/memo.md and direct_answers.md written."),
        lambda: make_reply(calls=[
            ("write_file", {"path": da_path, "content": V4_DA})]),
        lambda: make_reply("Fixed: direct_answers.md now has A1 and A2."),
        lambda: make_reply("Patched: added the missing D* discussion."),
    ]
    audit_script = [v4_audit_reply(True)]
  elif variant == "conv_da_fail":
    worker = [
        write_first,
        lambda: make_reply("Done: output/memo.md and direct_answers.md written."),
        lambda: make_reply(calls=[
            ("write_file", {"path": da_path, "content": V4_DA_ONLY_A1})]),
        lambda: make_reply("Final answer: memo and direct answers are ready."),
    ]
    audit_script = [v4_audit_reply(True)]
  else:
    raise ValueError(variant)

  async def fake_complete(self, tool_choice="auto", reserve=None, head=None):
    first = self.messages[0]["content"]
    if "independent verifier" in first:
      reply = V4_VERIFIER_SCRIPT[state["verifier"] % len(V4_VERIFIER_SCRIPT)]()
      state["verifier"] += 1
    else:
      # snapshot the deliverable as it stands at the last worker call (i.e.
      # after convergence came on): nothing later may change it except the
      # end-of-run block re-insert, which swaps in identical DA text
      if state["worker"] >= 2:
        state["memo_last"] = pathlib.Path(memo).read_text()
      reply = worker[min(state["worker"], len(worker) - 1)]()
      state["worker"] += 1
    self.prompt_tokens = 100
    self.total_tokens += 100
    # the long-task condition: the token meter is over the M7 line from the
    # very first completion on (run B: 5.29M, run C: 4.88M prompt tokens)
    self.cum_prompt_tokens = serve.HC_BUDGET_PROMPT_TOKENS + 1
    return reply

  async def fake_aux(self, messages, max_tokens, timeout_sec, model=None):
    sysmsg = messages[0]["content"]
    if "requirements clerk" in sysmsg:
      state["aux"].append("ledger")
      return V4_LEDGER_REPLY, None
    if "completeness auditor" in sysmsg:
      state["aux"].append("audit")
      reply = audit_script.pop(0) if audit_script else v4_audit_reply(False)
      return reply, None
    if "reconcile two checklists" in sysmsg:
      state["aux"].append("reconcile")
      return json.dumps({"map": [
          {"auditor": "R1", "ledger": "A1"}, {"auditor": "R2", "ledger": "A2"},
      ], "new": []}), None
    state["aux"].append("other")
    return "{}", None

  async def spy_hc(self):
    state["hc_gate_calls"] += 1
    return "pass"

  orig_c, orig_a = serve.Agent.complete, serve.Agent.aux_complete
  orig_hc = serve.Agent.hc_gate

  async def main():
    agent = serve.Agent(sess)
    serve.Agent.complete = fake_complete
    serve.Agent.aux_complete = fake_aux
    serve.Agent.hc_gate = spy_hc
    try:
      out = await agent.run()
    finally:
      serve.Agent.complete = orig_c
      serve.Agent.aux_complete = orig_a
      serve.Agent.hc_gate = orig_hc
      (serve.AUDIT_ROUNDS, serve.HARDCHECK_ENABLED, serve.HC_ROUNDS,
       serve.STATE_DIR, serve.HC_BUDGET_DEFER_AUDIT) = old
    return agent, out

  agent, out = asyncio.run(main())
  return agent, out, sess, memo, state


def test_budget_convergence_deferred_until_first_audit():
  # ---- 7g-0: unit - the gate is audit_calls >= 1 or audit_pass ---------
  tmp0 = tempfile.mkdtemp(prefix="ple_v4_rc_7g0_")
  sess0 = FakeSession(tmp0, "x", seconds=3600)
  ag0 = serve.Agent(sess0)
  assert serve.HC_BUDGET_DEFER_AUDIT is True   # new default
  ag0.cum_prompt_tokens = serve.HC_BUDGET_PROMPT_TOKENS + 10
  assert ag0.hc_budget_reason() == ""
  assert "prompt tokens" in ag0.hc_budget_deferred_reason()
  ag0.cum_prompt_tokens = 0
  sess0.limits = {"exec_timeout_sec": 600, "agent_timeout_sec": 6000}
  sess0.seconds = 600                       # 90 min elapsed
  assert ag0.hc_budget_reason() == ""
  assert "min elapsed" in ag0.hc_budget_deferred_reason()
  ag0.verify_fails = 2                      # never deferred
  assert "verifier FAILED" in ag0.hc_budget_reason()
  ag0.verify_fails = 0
  ag0.audit_calls = 1                       # one audit call lifts the gate
  assert "min elapsed" in ag0.hc_budget_reason()
  assert ag0.hc_budget_deferred_reason() == ""
  ag0.audit_calls = 0
  ag0.audit_pass = True                     # a passed audit does too
  assert "min elapsed" in ag0.hc_budget_reason()
  ag0.audit_pass = False
  old_flag = serve.HC_BUDGET_DEFER_AUDIT
  try:
    serve.HC_BUDGET_DEFER_AUDIT = False     # kill switch: legacy behaviour
    assert "min elapsed" in ag0.hc_budget_reason()
    assert ag0.hc_budget_deferred_reason() == ""
  finally:
    serve.HC_BUDGET_DEFER_AUDIT = old_flag

  # ---- 7g-1: default - token line crossed first, yet the audit still runs
  tmp = tempfile.mkdtemp(prefix="ple_v4_rc_7g1_")
  agent, out, sess, memo, state = _run_conv_scripted(tmp, defer=True)
  assert out and (out.startswith("Done") or out.startswith("Patched")), out
  # the first gate ran the real v4 layer: ledger -> DA ok -> audit round 0
  assert state["aux"][:3] == ["ledger", "audit", "reconcile"], state["aux"]
  assert state["aux"].count("audit") == 1, state["aux"]
  assert agent.audit_calls == 1 and agent.audit_pass is False
  assert agent.audit_round == 1
  assert any(s.startswith("v4 audit round 0: FAIL missing=['R2']")
             for s in sess.logs), sess.logs[-8:]
  # the deferral was logged once, before the audit, and convergence came on
  # only after that audit call
  def _idx(needle):
    return next(i for i, s in enumerate(sess.logs) if needle in s)
  deferred_logs = [s for s in sess.logs if "budget convergence deferred" in s]
  assert len(deferred_logs) == 1, deferred_logs
  assert "waiting for first v4 audit call" in deferred_logs[0]
  i_def = _idx("budget convergence deferred")
  i_aud = _idx("v4 audit round 0")
  i_conv = _idx("v4 hc: convergence ON (prompt tokens")
  assert i_def < i_aud < i_conv, (i_def, i_aud, i_conv)
  # once convergence is on, v4_gate skips the auditor but still logs the
  # deterministic DA verdict (Phase A: log only - no patch, no docx write)
  conv_line = ("v4 direct answers: ok (convergence mode; log only, no patch)")
  assert any(s == conv_line for s in sess.logs), [s for s in sess.logs if "direct answers" in s]
  assert sum(s.startswith("v4 audit: skipped (convergence mode)") for s in sess.logs) == 1
  assert sum(s.startswith("v4 direct answers: ok") for s in sess.logs) == 2
  # the deliverable was not rewritten while convergence was on: the memo seen
  # when the patched answer arrived equals the final memo (the end-of-run
  # re-insert swaps the block with identical DA text)
  assert state["memo_last"] is not None
  assert pathlib.Path(memo).read_text() == state["memo_last"]
  assert state["memo_last"].count("## Direct answers") == 1
  assert state["memo_last"].count("A1: The 2026-03 as-built survey governs") == 1

  # ---- 7g-2: kill switch (=0) restores the legacy inert behaviour ------
  tmp2 = tempfile.mkdtemp(prefix="ple_v4_rc_7g2_")
  agent2, out2, sess2, memo2, state2 = _run_conv_scripted(tmp2, defer=False)
  assert out2 and (out2.startswith("Done") or out2.startswith("Patched")), out2
  assert state2["aux"].count("audit") == 0, state2["aux"]
  assert agent2.audit_calls == 0 and agent2.audit_pass is False
  assert not any(s.startswith("v4 audit round") for s in sess2.logs), sess2.logs[-8:]
  assert not any("budget convergence deferred" in s for s in sess2.logs), sess2.logs[-8:]
  assert any(s.startswith("v4 hc: convergence ON (prompt tokens") for s in sess2.logs)
  assert any(s == conv_line for s in sess2.logs), [s for s in sess2.logs if "direct answers" in s]
  assert any(s.startswith("v4 audit: skipped (convergence mode)") for s in sess2.logs)

  # ---- 7g-3: backfeed/shoring type - first gate runs DA (one repair
  # round) and audit round 1; convergence comes on only after that audit ---
  tmp3 = tempfile.mkdtemp(prefix="ple_v4_rc_7g3_")
  agent3, out3, sess3, memo3, state3 = _run_conv_scripted(
      tmp3, defer=True, variant="repair")
  assert out3 and out3.startswith("Patched"), out3
  assert state3["aux"][:3] == ["ledger", "audit", "reconcile"], state3["aux"]
  assert state3["aux"].count("audit") == 1, state3["aux"]
  assert agent3.audit_calls == 1 and agent3.audit_pass is False
  assert agent3.audit_round == 2, agent3.audit_round  # DA patch 1/2 + audit patch 2/2
  assert state3["worker"] == 5, state3["worker"]

  def _idx3(needle):
    return next(i for i, s in enumerate(sess3.logs) if needle in s)
  i_def = _idx3("budget convergence deferred")
  i_daf = _idx3("v4 direct answers: FAIL ['DA_ID_MISSING: A2 has no line']")
  i_dap = _idx3("v4 direct answers: patch round 1/2")
  i_daok = next(i for i, s in enumerate(sess3.logs)
                if s == "v4 direct answers: ok")
  i_aud = _idx3("v4 audit round 1: FAIL missing=['R2']")
  i_conv = _idx3("v4 hc: convergence ON (prompt tokens")
  assert i_def < i_daf < i_dap < i_daok < i_aud < i_conv, (
      i_def, i_daf, i_dap, i_daok, i_aud, i_conv)
  assert len([s for s in sess3.logs if "budget convergence deferred" in s]) == 1
  # convergence-mode DA log after the audit; no second audit, no bounce
  assert any(s == conv_line for s in sess3.logs), [s for s in sess3.logs if "direct answers" in s]
  assert sum(s.startswith("v4 audit: skipped (convergence mode)") for s in sess3.logs) == 1
  assert not any(s.startswith("v4 audit round 2") for s in sess3.logs), sess3.logs[-8:]
  assert pathlib.Path(memo3).read_text() == state3["memo_last"]
  assert state3["memo_last"].count("## Direct answers") == 1
  assert state3["memo_last"].count("A2: D* equals 3.74 m") == 1

  # ---- 7g-4: convergence ON + DA FAIL -> log only, never bounce ---------
  tmp4 = tempfile.mkdtemp(prefix="ple_v4_rc_7g4_")
  agent4, out4, sess4, memo4, state4 = _run_conv_scripted(
      tmp4, defer=True, variant="conv_da_fail")
  assert out4 and out4.startswith("Final answer"), out4
  assert state4["aux"][:3] == ["ledger", "audit", "reconcile"], state4["aux"]
  assert state4["aux"].count("audit") == 1, state4["aux"]
  assert agent4.audit_calls == 1 and agent4.audit_round == 1
  assert state4["worker"] == 4, state4["worker"]
  # audit round 0 -> patch round 1/2 -> convergence ON, then the worker broke
  # direct_answers.md; the convergence gate logged the FAIL and let the
  # verifier take over (no DA patch prompt, audit_round unchanged, no bounce)
  def _idx4(needle):
    return next(i for i, s in enumerate(sess4.logs) if needle in s)
  i_aud4 = _idx4("v4 audit round 0: FAIL missing=['R2']")
  i_conv4 = _idx4("v4 hc: convergence ON (prompt tokens")
  i_fail4 = _idx4("v4 direct answers: FAIL ['DA_ID_MISSING: A2 has no line']"
                  " (convergence mode; log only, no patch)")
  assert i_aud4 < i_conv4 < i_fail4, (i_aud4, i_conv4, i_fail4)
  assert not any(s.startswith("v4 direct answers: patch round") for s in sess4.logs), sess4.logs
  assert sum(s.startswith("v4 direct answers: FAIL") for s in sess4.logs) == 1
  assert sum(s.startswith("v4 audit: skipped (convergence mode)") for s in sess4.logs) == 1
  # the worker answered exactly 4 times: w0 write, w1 Done, w2 break DA (tool
  # call only), w3 final text -> it was not bounced back for another patch
  assert state4["worker"] == 4
  assert not any("[direct answers round" in str(m.get("content", ""))
                 for m in agent4.messages), "a DA patch prompt was appended"
  # the only round-1 prompt is the audit patch (not a DA patch)
  assert sum("[direct answers round" in str(m.get("content", ""))
             for m in agent4.messages) == 0
  assert sum("completeness auditor read your deliverable" in str(m.get("content", ""))
             for m in agent4.messages) == 1
  assert state4["memo_last"] is not None
  assert pathlib.Path(memo4).read_text() == state4["memo_last"]

  # ---- 7g-5: (a) two generic contract rules + (b) ledger cap <= 16 -----
  assert serve.LEDGER_MAX_ITEMS == 16, serve.LEDGER_MAX_ITEMS
  ct = serve.direct_answers_contract_text("/tmp/ple/direct_answers.md", 15)
  assert "Carry out any check the record leaves undone" in ct
  assert "A verified / approved disposition needs every component closed" in ct
  # generic wording: no task-specific tokens leak into the contract
  for tok in ("footing", "consolidation", "verification memo", "psf"):
    assert tok not in ct.lower(), tok
  assert "{da_path}" not in ct and "{n+1}" not in ct
  assert "5 to 16 items" in serve.EXTRACT_LEDGER_SYSTEM
  assert "decide the disposition" in serve.EXTRACT_LEDGER_SYSTEM
  items30 = [_item(i, "design fire") for i in range(1, 31)]
  led16, _ = serve.parse_ledger(json.dumps({"items": items30}), "design fire")
  assert led16 is not None and len(led16["items"]) == 16, (
      len(led16["items"]) if led16 else None)
  assert [i["id"] for i in led16["items"]] == [f"A{i}" for i in range(1, 17)]
  print("  group 7g budget convergence deferral + convergence DA log ok")


# --------------------------------------------------------------------------
# group 7h: W2 regression - markdown-insensitive ledger grounding, ellipsis
# quotes, alt fallback, and a retry note chosen from the real failure
# (run D 50496556187 wind-diaphragm-shear: 0/6 LLM ledger items survived the
#  exact-substring check on both calls -> source=code, notes
#  ledger_unverified:1..6)
# --------------------------------------------------------------------------
def test_ledger_grounding_markdown_and_retry():
  inst = (
      "# Wind diaphragm shear\n\n"
      "Write **`output/submission.zip`** containing exactly these five files.\n\n"
      "**1. `lateral_schedule.xlsx`** — nine worksheets.\n"
      "* `DeckZones`: one row per deck zone — `zone_id, deck_code, capacity_plf, cost_usd`.\n"
      "* `ChordSchedule`: one row per chord — `chord_id, section_code, length_ft,\n"
      "  cost_usd`.\n"
      "Check the twelve wind scenarios on every wall line. Report all results as\n"
      "**magnitudes**. A register whose precision falls below 0.60 is voided entirely.\n"
  )
  norm_inst = serve._fold_text(inst)
  norm_inst_md = serve._norm_md(inst)
  # 1. exact still exact
  q_exact = "Check the twelve wind scenarios on every wall line"
  assert serve._quote_grounded(q_exact, norm_inst, norm_inst_md) == (True, "exact")
  # 2. model dropped the instruction's ` and ** -> md tier
  q_md = "lateral_schedule.xlsx — nine worksheets"
  assert serve._quote_grounded(q_md, norm_inst, norm_inst_md) == (True, "md"), (
      serve._quote_grounded(q_md, norm_inst, norm_inst_md))
  assert serve._fold_text(q_md) not in norm_inst, "fixture must fail the exact check"
  # a quote that drops the backticks around an inline code word
  q_cols = "DeckZones: one row per deck zone"
  assert serve._quote_grounded(q_cols, norm_inst, norm_inst_md) == (True, "md")
  # 3. an elided quote whose fragments appear in order
  q_ell = "DeckZones: one row per deck zone ... cost_usd."
  assert serve._quote_grounded(q_ell, norm_inst, norm_inst_md) == (True, "ellipsis"), (
      serve._quote_grounded(q_ell, norm_inst, norm_inst_md))
  # fragments out of order / not present -> not grounded
  assert serve._quote_grounded(
      "cost_usd. ... DeckZones: one row per deck zone", norm_inst, norm_inst_md) == (False, "")
  assert serve._quote_grounded(
      "This sentence is not present in the instruction at all",
      norm_inst, norm_inst_md) == (False, "")

  raw = json.dumps({"items": [
      {"id": "A1", "kind": "deliverable",
       "text": "Deliver lateral_schedule.xlsx with nine worksheets",
       "check": "nine worksheets", "source_quote": q_md, "hint": ""},
      {"id": "A2", "kind": "deliverable",
       "text": "DeckZones rows carry zone_id, deck_code, capacity_plf, cost_usd",
       "check": "four columns", "source_quote": q_ell, "hint": ""},
      {"id": "A3", "kind": "scope",
       "text": "State a value that is not in the instruction anywhere",
       "check": "", "source_quote": "This sentence is not present in the instruction at all",
       "hint": ""},
      {"id": "A4", "kind": "number",
       "text": "Check the twelve wind scenarios on every wall line for each case",
       "check": "twelve", "source_quote": "twelve wind scenarios in every load case",
       "hint": ""},
  ]})
  ledger, notes = serve.parse_ledger(raw, inst, slug="wind")
  assert ledger is not None, notes
  assert notes == ["ledger_unverified:3"], notes
  assert [i["id"] for i in ledger["items"]] == ["A1", "A2", "A3"], ledger["items"]
  assert ledger["source"] == "llm"
  assert ledger["items"][0]["source_quote"] == q_md
  assert ledger["items"][1]["source_quote"] == q_ell
  # A4: quote ungrounded -> the first six words of its own text are
  # grounded and stored as the source_quote
  assert ledger["items"][2]["source_quote"] == "Check the twelve wind scenarios on", (
      ledger["items"][2]["source_quote"])

  # reconcile: a markdown-stripped new item quote is accepted (was
  # reconcile_drop:unverified in data-hall-mep-routing)
  led2 = {"task": "t", "source": "llm", "created": "x", "items": [
      {"id": "A1", "kind": "question",
       "text": "Check the twelve wind scenarios on every wall line",
       "check": "", "source_quote": "Check the twelve wind scenarios on every wall line",
       "hint": ""},
  ]}
  audit = {"requirements": [
      {"id": "R1", "asks": "Report the results as magnitudes",
       "source": "Report all results as magnitudes", "status": "missing"},
  ]}
  q_rec = "Report all results as\nmagnitudes. A register whose precision falls below 0.60"
  assert serve._fold_text(q_rec) not in norm_inst, "fixture must fail the exact check"
  reply = {"map": [{"auditor": "R1", "ledger": "NEW"}],
           "new": [{"from": "R1", "kind": "question",
                    "text": "Report the results as magnitudes", "check": "",
                    "source_quote": q_rec}]}
  added, rnotes = serve.reconcile_ledger_obj(led2, reply, audit, inst)
  assert added == ["A2"], (added, rnotes)
  assert rnotes == [], rnotes

  # retry note is chosen from the actual notes: a valid JSON reply whose
  # quotes failed grounding must not be told it "could not be parsed"
  rn = serve.ledger_retry_note(["ledger_unverified:1", "ledger_unverified:2"])
  assert "source_quote" in rn and "CHARACTER-FOR-CHARACTER" in rn, rn
  assert "backticks" in rn and "could not be parsed" not in rn, rn
  assert "items" in serve.ledger_retry_note(["ledger_no_items"])
  assert "could not be parsed" in serve.ledger_retry_note(["ledger_invalid_json"])
  assert "backticks" in serve.EXTRACT_LEDGER_SYSTEM
  print("  group 7h ledger markdown/ellipsis grounding + retry note ok")


# --------------------------------------------------------------------------
# group 7i: W1 regression - the convergence round-cap exit runs
# wrap_up_gates() before finish() (50496556187 data-hall-mep-routing: 0 v4 /
# v4 hc / verifier lines after convergence ON)
# --------------------------------------------------------------------------
def test_convergence_wrap_up_gates():
  old = (serve.HARDCHECK_ENABLED, serve.HC_ROUNDS, serve.HC_MIN_SECONDS,
         serve.LEDGER_ENABLED, serve.AUDIT_ROUNDS, serve.AUDIT_MIN_SECONDS,
         serve.VERIFY_ROUNDS, serve.VERIFY_MIN_SECONDS, serve.STATE_DIR,
         serve.HC_CONVERGE_MAX_ROUNDS, serve.HC_WRAPUP_VERIFY)
  try:
    serve.HARDCHECK_ENABLED = True
    serve.HC_ROUNDS = 2
    serve.HC_MIN_SECONDS = 240
    serve.LEDGER_ENABLED = True
    serve.AUDIT_ROUNDS = 2
    serve.AUDIT_MIN_SECONDS = 420
    serve.VERIFY_ROUNDS = 2
    serve.VERIFY_MIN_SECONDS = 600
    serve.HC_WRAPUP_VERIFY = False
    items = [
        {"id": "A1", "kind": "conflict",
         "text": "Table 4-1 gives 115 mph, Section 4.2 gives 120 mph",
         "check": "", "hint": ""},
        {"id": "A2", "kind": "disposition",
         "text": "Recommend approving the alternate deck detail",
         "check": "", "hint": ""},
    ]
    memo_bad = "# Memo\nWe adopt 120 mph.\n"

    # ---- A: wrap_up_gates on its own: v4 log-only FAIL + skipped audit,
    #      hc forced pass logs the defects without bouncing, verifier skipped
    tmp = tempfile.mkdtemp(prefix="ple_v4_wrap_a_")
    serve.STATE_DIR = os.path.join(tmp, "ple_state")
    os.makedirs(os.path.join(tmp, "output"), exist_ok=True)
    os.makedirs(serve.STATE_DIR, exist_ok=True)
    memo = os.path.join(tmp, "output", "memo.md")
    with open(memo, "w") as f:
      f.write(memo_bad)
    inst = (f"Write a verification memo to `{memo}`. Decide whether the "
            "alternate deck detail should be approved.")
    sess = FakeSession(tmp, inst, seconds=3600)

    async def case_a():
      ag = serve.Agent(sess)
      ag.ledger = {"task": "t", "source": "llm", "created": "x", "items": items}
      ag.bits |= serve.BIT_LEDGER
      ag.convergence = True
      before = list(ag.messages)
      await ag.wrap_up_gates()
      return ag, before

    ag, before = asyncio.run(case_a())
    logs = sess.logs
    assert any(s.startswith("v4 direct answers: FAIL")
               and "(convergence mode; log only, no patch)" in s
               for s in logs), logs
    assert "v4 audit: skipped (convergence mode)" in logs, logs
    hc_line = next((s for s in logs if s.startswith("v4 hc: convergence mode - ")), "")
    assert hc_line, logs
    assert "(no bounce)" in hc_line and "CF_NO_GOVERNING" in hc_line, hc_line
    assert "DP_NO_BASIS" in hc_line, hc_line
    assert "verifier: skipped (convergence round cap; wrap-up is log-only)" in logs, logs
    assert not any(s.startswith("v4 hc: bounce") for s in logs), logs
    assert not any(s.startswith("v4 audit round") for s in logs), logs
    assert ag.hc_round == 0 and ag.hc_pass is False and not (ag.bits & serve.BIT_HC), (
        ag.hc_round, ag.hc_pass, ag.bits)
    assert ag.verify_rounds == 0 and not (ag.bits & serve.BIT_VERIFIED)
    assert ag.messages == before, "wrap-up must not append a patch prompt"
    assert ag.bits & serve.BIT_DELIVERABLE
    st = json.loads(open(os.path.join(serve.STATE_DIR, "hardchecks.json")).read())
    assert st["log"][-1]["event"] == "convergence_logged", st["log"]
    assert st["pass"] is False, st

    # ---- B: loop level - convergence round cap calls wrap_up_gates before
    #      finish(), then the summary is returned unchanged
    tmp2 = tempfile.mkdtemp(prefix="ple_v4_wrap_b_")
    serve.STATE_DIR = os.path.join(tmp2, "ple_state")
    serve.HC_CONVERGE_MAX_ROUNDS = 1
    os.makedirs(os.path.join(tmp2, "output"), exist_ok=True)
    os.makedirs(serve.STATE_DIR, exist_ok=True)
    memo2 = os.path.join(tmp2, "output", "memo.md")
    with open(memo2, "w") as f:
      f.write(memo_bad)
    inst2 = (f"Write a verification memo to `{memo2}`. Decide whether the "
             "alternate deck detail should be approved.")
    sess2 = FakeSession(tmp2, inst2, seconds=3600)

    async def part_b():
      ag2 = serve.Agent(sess2)
      ag2.ledger = {"task": "t", "source": "llm", "created": "x", "items": items}
      ag2.bits |= serve.BIT_LEDGER
      ag2.convergence = True
      state = {"n": 0, "finish": 0}

      async def fake_complete(self, tool_choice="auto", reserve=None, head=None):
        if tool_choice == "none":
          state["finish"] += 1
          return make_reply("Final summary text.")
        state["n"] += 1
        self.prompt_tokens = 100
        self.total_tokens += 100
        return make_reply(calls=[("bash", {"command": "true"})])

      async def fake_extract(self):
        # the ledger is preset: do not call the aux model
        self.bits |= serve.BIT_LEDGER
        return None

      orig = serve.Agent.complete
      orig_extract = serve.Agent.extract_ledger
      serve.Agent.complete = fake_complete
      serve.Agent.extract_ledger = fake_extract
      try:
        out = await ag2.run()
      finally:
        serve.Agent.complete = orig
        serve.Agent.extract_ledger = orig_extract
      return ag2, out, state

    ag2, out2, state2 = asyncio.run(part_b())
    assert out2 == "Final summary text.", out2
    assert state2["finish"] == 1 and state2["n"] == 1, state2
    assert ag2.conv_rounds == 1 and ag2.convergence is True
    logs2 = sess2.logs
    i_daf = next(i for i, s in enumerate(logs2)
                 if s.startswith("v4 direct answers: FAIL")
                 and "(convergence mode; log only, no patch)" in s)
    i_skip = logs2.index("v4 audit: skipped (convergence mode)")
    i_hc = next(i for i, s in enumerate(logs2)
                if s.startswith("v4 hc: convergence mode - "))
    i_ver = logs2.index(
        "verifier: skipped (convergence round cap; wrap-up is log-only)")
    assert i_daf < i_skip < i_hc < i_ver, (i_daf, i_skip, i_hc, i_ver)
    assert logs2[i_ver + 1:].count("verifier: skipped") == 0
    assert not any(s.startswith("v4 hc: bounce") for s in logs2), logs2
    assert ag2.hc_round == 0, ag2.hc_round
    st2 = json.loads(open(os.path.join(serve.STATE_DIR, "hardchecks.json")).read())
    assert st2["convergence"] is True and st2["conv_rounds"] == 1, st2
  finally:
    (serve.HARDCHECK_ENABLED, serve.HC_ROUNDS, serve.HC_MIN_SECONDS,
     serve.LEDGER_ENABLED, serve.AUDIT_ROUNDS, serve.AUDIT_MIN_SECONDS,
     serve.VERIFY_ROUNDS, serve.VERIFY_MIN_SECONDS, serve.STATE_DIR,
     serve.HC_CONVERGE_MAX_ROUNDS, serve.HC_WRAPUP_VERIFY) = old
  print("  group 7i convergence round-cap wrap-up gates ok")


# --------------------------------------------------------------------------
# group 7j: prompt hard cap (cost stop-loss, lead 16:07Z): crossing
# PROMPT_HARD_CAP_TOKENS ends the run after the same log-only v4/hc verdicts
# as the convergence round cap (no new model call besides finish())
# --------------------------------------------------------------------------
def test_prompt_hard_cap():
  old = (serve.HARDCHECK_ENABLED, serve.HC_ROUNDS, serve.HC_MIN_SECONDS,
         serve.LEDGER_ENABLED, serve.AUDIT_ROUNDS, serve.AUDIT_MIN_SECONDS,
         serve.VERIFY_ROUNDS, serve.VERIFY_MIN_SECONDS, serve.STATE_DIR,
         serve.HC_CONVERGE_MAX_ROUNDS, serve.HC_WRAPUP_VERIFY,
         serve.PROMPT_HARD_CAP_TOKENS)
  try:
    assert serve.PROMPT_HARD_CAP_TOKENS == 12000000, serve.PROMPT_HARD_CAP_TOKENS
    serve.HARDCHECK_ENABLED = True
    serve.HC_ROUNDS = 2
    serve.HC_MIN_SECONDS = 240
    serve.LEDGER_ENABLED = True
    serve.AUDIT_ROUNDS = 2
    serve.AUDIT_MIN_SECONDS = 420
    serve.VERIFY_ROUNDS = 2
    serve.VERIFY_MIN_SECONDS = 600
    serve.HC_WRAPUP_VERIFY = False
    serve.PROMPT_HARD_CAP_TOKENS = 500
    items = [
        {"id": "A1", "kind": "conflict",
         "text": "Table 4-1 gives 115 mph, Section 4.2 gives 120 mph",
         "check": "", "hint": ""},
        {"id": "A2", "kind": "disposition",
         "text": "Recommend approving the alternate deck detail",
         "check": "", "hint": ""},
    ]
    memo_bad = "# Memo\nWe adopt 120 mph.\n"

    def _mk(prefix):
      tmp = tempfile.mkdtemp(prefix=prefix)
      serve.STATE_DIR = os.path.join(tmp, "ple_state")
      os.makedirs(os.path.join(tmp, "output"), exist_ok=True)
      os.makedirs(serve.STATE_DIR, exist_ok=True)
      memo = os.path.join(tmp, "output", "memo.md")
      with open(memo, "w") as f:
        f.write(memo_bad)
      inst = (f"Write a verification memo to `{memo}`. Decide whether the "
              "alternate deck detail should be approved.")
      return FakeSession(tmp, inst, seconds=3600)

    # ---- A: the cap is crossed by a worker call (post-complete guard) -----
    sess = _mk("ple_v4_cap_a_")

    async def part_a():
      ag = serve.Agent(sess)
      ag.ledger = {"task": "t", "source": "llm", "created": "x", "items": items}
      ag.bits |= serve.BIT_LEDGER
      state = {"n": 0, "finish": 0}

      async def fake_complete(self, tool_choice="auto", reserve=None, head=None):
        if tool_choice == "none":
          state["finish"] += 1
          return make_reply("Final summary text.")
        state["n"] += 1
        self.prompt_tokens = 300
        self.total_tokens += 300
        self.cum_prompt_tokens += 300
        return make_reply(calls=[("bash", {"command": "true"})])

      async def fake_extract(self):
        self.bits |= serve.BIT_LEDGER
        return None

      orig = serve.Agent.complete
      orig_extract = serve.Agent.extract_ledger
      serve.Agent.complete = fake_complete
      serve.Agent.extract_ledger = fake_extract
      try:
        out = await ag.run()
      finally:
        serve.Agent.complete = orig
        serve.Agent.extract_ledger = orig_extract
      return ag, out, state

    ag, out, state = asyncio.run(part_a())
    assert out == "Final summary text.", out
    assert state["n"] == 2 and state["finish"] == 1, state
    logs = sess.logs
    assert "v4 hc: convergence ON (prompt tokens 600 >= hard cap 500)" in logs, logs
    assert any(s.startswith("v4 direct answers: FAIL")
               and "(convergence mode; log only, no patch)" in s
               for s in logs), logs
    assert "v4 audit: skipped (convergence mode)" in logs, logs
    assert any(s.startswith("v4 hc: convergence mode - ") and "(no bounce)" in s
               for s in logs), logs
    assert "verifier: skipped (convergence round cap; wrap-up is log-only)" in logs, logs
    assert ag.convergence is True and ag.hc_round == 0, (ag.convergence, ag.hc_round)
    assert not any(s.startswith("v4 hc: bounce") for s in logs), logs
    assert not any("[harness hard-check]" in str(m.get("content", ""))
                   for m in ag.messages), "a hard-check patch prompt was appended"
    st = json.loads(open(os.path.join(serve.STATE_DIR, "hardchecks.json")).read())
    assert st["convergence"] is True, st
    assert any(e.get("event") == "convergence" and "hard cap" in str(e.get("reason"))
               for e in st["log"]), st["log"]

    # ---- B: already over the cap at loop entry (pre-call guard) -----------
    sess2 = _mk("ple_v4_cap_b_")

    async def part_b():
      ag2 = serve.Agent(sess2)
      ag2.ledger = {"task": "t", "source": "llm", "created": "x", "items": items}
      ag2.bits |= serve.BIT_LEDGER
      ag2.cum_prompt_tokens = 600
      state = {"n": 0, "finish": 0}

      async def fake_complete(self, tool_choice="auto", reserve=None, head=None):
        if tool_choice == "none":
          state["finish"] += 1
          return make_reply("Final summary text.")
        state["n"] += 1
        return make_reply(calls=[("bash", {"command": "true"})])

      async def fake_extract(self):
        self.bits |= serve.BIT_LEDGER
        return None

      orig = serve.Agent.complete
      orig_extract = serve.Agent.extract_ledger
      serve.Agent.complete = fake_complete
      serve.Agent.extract_ledger = fake_extract
      try:
        out = await ag2.run()
      finally:
        serve.Agent.complete = orig
        serve.Agent.extract_ledger = orig_extract
      return ag2, out, state

    ag2, out2, state2 = asyncio.run(part_b())
    assert out2 == "Final summary text.", out2
    assert state2["n"] == 0 and state2["finish"] == 1, state2
    assert "v4 hc: convergence ON (prompt tokens 600 >= hard cap 500)" in sess2.logs
    assert any(s.startswith("v4 hc: convergence mode - ") for s in sess2.logs), sess2.logs
    assert not any(s.startswith("bash ") for s in sess2.logs), sess2.logs
  finally:
    (serve.HARDCHECK_ENABLED, serve.HC_ROUNDS, serve.HC_MIN_SECONDS,
     serve.LEDGER_ENABLED, serve.AUDIT_ROUNDS, serve.AUDIT_MIN_SECONDS,
     serve.VERIFY_ROUNDS, serve.VERIFY_MIN_SECONDS, serve.STATE_DIR,
     serve.HC_CONVERGE_MAX_ROUNDS, serve.HC_WRAPUP_VERIFY,
     serve.PROMPT_HARD_CAP_TOKENS) = old
  print("  group 7j prompt hard cap stop-loss exit ok")


# --------------------------------------------------------------------------
def main():
  tests = [
      test_parse_ledger_formats,
      test_ledger_grounding,
      test_ledger_clamp_and_fallback,
      test_direct_answers_check,
      test_da_cache_invalidated_on_ledger_growth,
      test_deliverable_text,
      test_validate_audit,
      test_ledger_reconcile,
      test_round_controller,
      test_gate_exhausted_runs_v4_and_hc_gates,
      test_audit_last_round_skip_when_prev_missing_empty,
      test_memo_block_replace_syncs_with_da_state,
      test_gate_resolves_output_dir_and_safe_fallback,
      test_docx_block_insert_skips_prose_mention,
      test_budget_convergence_deferred_until_first_audit,
      test_ledger_grounding_markdown_and_retry,
      test_convergence_wrap_up_gates,
      test_prompt_hard_cap,
      test_aux_complete_http,
  ]
  for t in tests:
    print(t.__name__)
    t()
  print("all v4 rubric tests passed")


if __name__ == "__main__":
  main()