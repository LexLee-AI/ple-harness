"""P1-76: task-limited Division 26 guide-specification fidelity lint."""
import asyncio
import html
import io
import json
import os
import sys
import types
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import serve  # noqa: E402


DIV26_FAILED_SAMPLE = (
    "You are working in `/filesystem/final_batch4__electrical_task8_electrical_specs__blind`. "
    "Write your deliverable to `output/submission.zip`.\n"
    "# Building 4410: Division 26 project specifications (final submittal)\n"
    "Your task order is to produce the Division 26 project specifications edited "
    "from the Unified Facilities Guide Specifications to this project's criteria.\n"
    "## What to deliver\n"
    "`output/submission.zip` containing:\n"
    "1. `specs/`: one `.docx` per Division 26 section this task order delivers, "
    "each a finished project section tailored from that guide specification. "
    "Edit the guide specification rather than writing sections from scratch: "
    "a document that does not retain the guide specification's text is not "
    "treated as a project section.\n"
    "2. `design_basis.xlsx`: the electrical design basis workbook.\n"
)

CLEAN_OTHER_TASKS = [
    "Verify the shoring design against the logged groundwater and subsurface "
    "conditions and issue the verification memo.",
    "Garrett wants the L-4 street tree revision worked into the landscape "
    "sheets and one memo to Callaway for my signature.",
    "Prepare the solar supplemental review memo for Bramwick Commons and check "
    "the screen analysis against the interconnection record.",
    "Design a phased data-center campus as a 3D BIM model and write "
    "output/model.ifc.",
    "Update the guide specification template for Division 26. Check the "
    "submitted guide sections and prepare the verification memo.",
    "Write output/submission.zip containing specs/ drawings edited from the "
    "unified facilities guide specification for Division 25.",
]


def _make_docx(paragraphs):
    body = "".join(
        "<w:p><w:r><w:t xml:space=\"preserve\">"
        + html.escape(p)
        + "</w:t></w:r></w:p>"
        for p in paragraphs
    )
    xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
        "<w:body>" + body + "</w:body></w:document>"
    )
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("[Content_Types].xml", "<Types/>")
        z.writestr("_rels/.rels", "<Relationships/>")
        z.writestr("word/document.xml", xml)
    return buf.getvalue()


def _make_zip(members):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        for name, data in members:
            z.writestr(name, data)
    return buf.getvalue()


def _guide_text(section, n_unique=120):
    head = f"SECTION {section} - GUIDE SPECIFICATION"
    paras = [head]
    for i in range(n_unique):
        paras.append(
            f"PART 1 GENERAL clause {section}.{i:03d}: the contractor shall "
            f"furnish and install guide requirement item {i} for building "
            f"electrical system component alpha{i} beta{i} gamma{i} delta{i}."
        )
    return "\n".join(paras)


def _guide_sec(section, n_unique=120):
    return (
        '<?xml version="1.0"?><SpecsIntact><Section title="Guide">'
        "<Text>" + html.escape(_guide_text(section, n_unique)) + "</Text>"
        "</Section></SpecsIntact>"
    ).encode("utf-8")


def _agent(instruction, files=None, contents=None, guide_paths=None):
    a = serve.Agent.__new__(serve.Agent)
    a.session = types.SimpleNamespace(
        instruction=instruction,
        workdir="/work",
        log=lambda msg: asyncio.sleep(0),
    )
    async def _log(msg):
        return None
    a.session.log = _log
    a.deliverables = ["output/submission.zip"]
    async def list_files():
        return list(files or [])
    a.list_deliverable_files = list_files
    async def read_file(path):
        return (contents or {}).get(path, b"")
    a.session.read_file = read_file
    async def exec_cmd(cmd, timeout_sec=60):
        data = guide_paths or {}
        return {"output": json.dumps(data) + "\n"}
    a.session.exec = exec_cmd
    return a


def test_div26_hint_triggers_only_for_division26_ufgs_task():
    assert serve._task_needs_div26_guide_fidelity_hint(DIV26_FAILED_SAMPLE)
    for instr in CLEAN_OTHER_TASKS:
        assert not serve._task_needs_div26_guide_fidelity_hint(instr), instr
    assert not serve._task_needs_div26_guide_fidelity_hint("")


def test_div26_hint_contract_and_no_answer_values():
    h = serve.DIV26_GUIDE_FIDELITY_HINT
    for phrase in (
        "Division 26 guide-specification fidelity contract",
        "edited copy of the supplied guide",
        "not a newly written summary",
        "BEFORE writing it",
        "programmatically",
        "python-docx",
        "not prefixed by `output/`",
        "at least half of the source guide's visible text",
        "regenerate it from the source guide",
    ):
        assert phrase in h, phrase
    for leaked in ("26 05 73", "26 20 00", "26 32 15", "26 51 00",
                   "3312", "facility", "Fort Calder"):
        assert leaked not in h, leaked


def test_div26_hint_injected_once_into_worker_prompt_only():
    prompt = _agent(DIV26_FAILED_SAMPLE).initial_user_content()
    assert prompt.startswith(DIV26_FAILED_SAMPLE.rstrip())
    assert prompt.count(serve.DIV26_GUIDE_FIDELITY_HINT) == 1
    assert prompt.endswith(serve.DIV26_GUIDE_FIDELITY_HINT)
    for instr in CLEAN_OTHER_TASKS:
        assert serve.DIV26_GUIDE_FIDELITY_HINT not in _agent(instr).initial_user_content()
    verifier = serve.verifier_system_for(
        DIV26_FAILED_SAMPLE, "/work", "deliverable: submission.zip",
        steps=24, budget=600)
    assert serve.DIV26_GUIDE_FIDELITY_HINT not in verifier


def test_div26_fidelity_flags_short_retyped_docs_and_passes_faithful_edit():
    source = _guide_text("26 05 73")
    guide_map = {"260573": ("26 05 73.SEC", source)}
    short_doc = (
        "SECTION 26 05 73 - POWER SYSTEM STUDIES\n"
        "PART 1 GENERAL\nProvide a short circuit study and an arc flash study. "
        "PART 2 PRODUCTS\nNot applicable. PART 3 EXECUTION\nSubmit reports."
    )
    defects, info = serve.div26_guide_fidelity_defects(
        [("specs/26 05 73 Power System Studies.docx", short_doc)], guide_map)
    assert len(defects) == 1
    assert defects[0].startswith("C_GUIDE_FIDELITY:")
    assert info["codes"] == ["C_GUIDE_FIDELITY"]
    rec = info["docs"][0]
    assert rec["section"] == "260573"
    assert rec["ratio"] < 0.35 and rec["coverage"] < 0.15

    faithful = source + "\nPART 2 PRODUCTS project edit: add the project criteria."
    defects2, info2 = serve.div26_guide_fidelity_defects(
        [("specs/26 05 73 Power System Studies.docx", faithful)], guide_map)
    assert defects2 == []
    assert info2["docs"][0]["ratio"] >= 0.35
    assert info2["docs"][0]["coverage"] >= 0.15


def test_div26_fidelity_unmatched_guide_is_skipped_not_blocking():
    defects, info = serve.div26_guide_fidelity_defects(
        [("specs/26 99 99 Unknown Section.docx", "short text")], {})
    assert defects == []
    assert info["unmatched"] == ["26 99 99 Unknown Section.docx"]


def test_div26_source_text_extracts_sec_xml_text():
    raw = _guide_sec("26 05 73", n_unique=5)
    txt = serve._div26_source_text(raw)
    assert "SECTION 26 05 73" in txt
    assert "<Text>" not in txt and "&lt;" not in txt
    assert "clause 26 05 73.000" in txt


def test_hc_div26_guide_fidelity_method_detects_real_style_zip():
    good_doc = _make_docx([_guide_text("26 05 73"), "Project edit."])
    bad_doc = _make_docx([
        "SECTION 26 05 73 - POWER SYSTEM STUDIES",
        "PART 1 GENERAL - Provide a short study.",
        "PART 3 EXECUTION - Submit reports.",
    ])
    zip_bad = _make_zip([
        ("specs/26 05 73 Power System Studies.docx", bad_doc),
    ])
    sec_path = "/work/20_guide_specifications/UFGS_Division_26_SpecsIntact/26 05 73.SEC"
    contents = {
        "/work/output/submission.zip": zip_bad,
        sec_path: _guide_sec("26 05 73"),
    }
    a = _agent(
        DIV26_FAILED_SAMPLE,
        files=[{"path": "/work/output/submission.zip", "size": len(zip_bad), "mtime": 1}],
        contents=contents,
        guide_paths={"260573": sec_path},
    )
    defects, info = asyncio.run(a.hc_div26_guide_fidelity())
    assert info["applicable"] is True
    assert info["codes"] == ["C_GUIDE_FIDELITY"]
    assert len(defects) == 1 and "26 05 73.SEC" in defects[0]

    zip_good = _make_zip([
        ("specs/26 05 73 Power System Studies.docx", good_doc),
    ])
    b = _agent(
        DIV26_FAILED_SAMPLE,
        files=[{"path": "/work/output/submission.zip", "size": len(zip_good), "mtime": 1}],
        contents={
            "/work/output/submission.zip": zip_good,
            sec_path: _guide_sec("26 05 73"),
        },
        guide_paths={"260573": sec_path},
    )
    defects2, info2 = asyncio.run(b.hc_div26_guide_fidelity())
    assert defects2 == []
    assert info2["codes"] == []


def test_hc_div26_guide_fidelity_is_task_limited():
    other = _agent(CLEAN_OTHER_TASKS[0])

    async def boom(*args, **kwargs):
        raise AssertionError("div26 checker must not inspect non-div26 task")

    other.session.read_file = boom
    other.list_deliverable_files = boom
    defects, info = asyncio.run(other.hc_div26_guide_fidelity())
    assert defects == [] and info["applicable"] is False


if __name__ == "__main__":
    test_div26_hint_triggers_only_for_division26_ufgs_task()
    test_div26_hint_contract_and_no_answer_values()
    test_div26_hint_injected_once_into_worker_prompt_only()
    test_div26_fidelity_flags_short_retyped_docs_and_passes_faithful_edit()
    test_div26_fidelity_unmatched_guide_is_skipped_not_blocking()
    test_div26_source_text_extracts_sec_xml_text()
    test_hc_div26_guide_fidelity_method_detects_real_style_zip()
    test_hc_div26_guide_fidelity_is_task_limited()
    print("P1-76 division-26 guide fidelity lint tests OK")