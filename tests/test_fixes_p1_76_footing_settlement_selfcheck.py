"""P1-76: task-limited footing-settlement verification closure self-check."""
import asyncio
import os
import sys
import types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import serve  # noqa: E402


# Exact task instruction under which the latest same-caliber footing run
# (51744199486) scored 17/62 (7 weighted disclosure findings missed, weight 45).
FOOTING_FAILED_INSTRUCTION = (
    "Item 051 on the Package A verification register is assigned to me and "
    "falls due on 07/20/2026, two days before the Level-3 placement. It covers "
    "the Block C spread footings and the long-term settlement of the clay "
    "beneath them.\n\n"
    "Work through Item 051 against the project record and issue the "
    "verification memo. Set out what you reviewed, the basis you applied, "
    "your findings with the working behind them, and the disposition. Where "
    "something has to be produced before the item can be closed, say what it "
    "is and who is required to produce it.\n\n"
    "Use the attached memorandum form and keep its sections. Write it from "
    "Rahul Nimkar, Geotechnical Reviewer, to Adrian Vance, Project Engineer, "
    "copied to Rachel Marlbeck. Save it as "
    "Thelbridge_Verification_Memo_Item051_BlockC.docx."
)

# Generic trigger variant (must not depend on Item 051, names or exact dates).
FOOTING_GENERIC_INSTRUCTION = (
    "Work through the Block C spread-footing verification item against the "
    "project record and issue the verification memo on the attached "
    "memorandum form, addressing the long-term settlement of the clay before "
    "the Level-3 placement."
)

# Other tasks must never receive the footing nudge (including P1-75 shoring).
CLEAN_OTHER_TASKS = [
    (
        "Item 048 on our Package A register falls due on 07/20/2026, and the "
        "Block B plant-room excavation the Contractor has planned for "
        "08/10/2026 cannot start until it is closed. Verify the shoring "
        "design against the logged groundwater and subsurface conditions and "
        "issue the verification memo on the memorandum form."
    ),
    (
        "Prepare the solar supplemental review memo for Bramwick Commons. "
        "Check the screen analysis against the interconnection record and "
        "issue the verification memo."
    ),
    (
        "Review the settlement monitoring records for Block C and update the "
        "spread-footing schedule workbook; do not prepare a memo."
    ),
    (
        "Update the guide specification template for Division 26. Check the "
        "submitted guide sections and prepare the verification memo."
    ),
    (
        "Review the wind-diaphragm shear chords and prepare the verification "
        "memo; the roof-deck cost workbook is attached."
    ),
    "",
]

# The seven explicit findings used to build a clean memo fixture.
CLEAN_FINDINGS = {
    "C_FOOTING_ELEVATIONS": (
        "1. Competing founding elevations: the record carries two conflicting "
        "founding elevations for the Block C spread footings, so the computed "
        "settlement depends on which founding elevation governs and the "
        "settlement verification must be held open pending reconciliation of "
        "the two elevations."
    ),
    "C_FOOTING_TRANSMITTAL": (
        "2. Transmittal and routing chain: the latest monitoring round readings "
        "were transmitted to the Contractor's own staff, namely the Contractor "
        "Superintendent and Project Executive, as shown by the distribution "
        "line for that round rather than merely filed in the monitoring "
        "workbook."
    ),
    "C_FOOTING_REVISION_DATE": (
        "3. Drawing revision and date mismatch: CB-GEO-007 cites the "
        "foundation plan S-101 Rev.2 dated 09/12/2025 as its layout basis, "
        "whereas the revision block of S-101 issues Rev.2 on 12/12/2025, so "
        "the cited date does not match the issued revision block and that "
        "layout basis is not verified."
    ),
    "C_FOOTING_LL": (
        "4. Liquid limit discrepancy: laboratory index data place the clay "
        "liquid limit at 40 to 41, above the 34 to 39 range given in the "
        "geotechnical investigation report narrative for the same clay, so the "
        "two value ranges conflict and the narrative range must be reconciled."
    ),
    "C_FOOTING_PI": (
        "5. Plasticity index discrepancy: laboratory index data place the clay "
        "plasticity index at 21, above the 15 to 19 range given in the "
        "geotechnical investigation report narrative for the same clay, so the "
        "two value ranges conflict and must be reconciled."
    ),
    "C_FOOTING_HOLD_POINT": (
        "6. Hold-point and placement: the scheduled Level-3 placement over "
        "Blocks A and B must itself be delayed, and its hold-point must be "
        "moved until Item 051 is verified and closed, so the Contractor must "
        "not proceed with that placement while the item remains open."
    ),
    "C_FOOTING_CONTRACT_DISPOSITION": (
        "7. Contract notification and written disposition: Article 3.6.B of "
        "the contract conditions any further loading of Block C on the issue "
        "of a written disposition, and no further loading of Block C may "
        "proceed until that written disposition is issued by the Engineer."
    ),
}

CLEAN_MEMO_FIXTURE = """PURPOSE
This memorandum records the verification review of Item 051 for the Block C spread footings and the long-term settlement of the clay beneath them.

DOCUMENTS REVIEWED
The calculation, geotechnical report, design basis memorandum, settlement monitoring records, drawing S-101 and the memorandum form were reviewed.

BASIS OF REVIEW
The governing settlement tolerance, drawing revisions, index data and contract requirements were tested against the project record.

FINDINGS
""" + " ".join(CLEAN_FINDINGS.values()) + """

CONCLUSION AND RECOMMENDATION
Disposition: Item 051 is NOT VERIFIED and remains open. The Structural Engineer of Record must produce the consolidation settlement analysis before the item can be closed."""

# Failed sample: the actual memo's body only said the Level-3 hold-point
# "depends on closure" and omitted the seven conflict/transmittal/contract
# disclosures. Direct-answers and coverage rows contain correct-sounding
# statements that must NOT rescue the memo body.
FAILED_MEMO_FIXTURE = """Direct answers
A1: The record carries two conflicting founding elevations and settlement depends on which governs; held open pending reconciliation. The latest monitoring round readings were routed to the Contractor's own staff. S-101 Rev.2 dated 09/12/2025 conflicts with the revision block 12/12/2025. Liquid limit lab 40 to 41 is above narrative 34 to 39. Plasticity index 21 is above narrative 15 to 19. Level-3 placement must itself be delayed and hold-point moved until Item 051 is verified. Article 3.6.B conditions further loading on a written disposition.
C1: Criterion: "The memo states the settlement depends on which founding elevation governs." | Conclusion: met | Basis: CB-GEO-007
C2: Criterion: "Round 15 monitoring readings were routed to the Contractor's staff." | Conclusion: met | Basis: transmittal log
C3: Criterion: "S-101 Rev.2 is dated 12/12/2025 not 09/12/2025." | Conclusion: met | Basis: revision block
C4: Criterion: "Liquid limit lab 40 to 41 vs narrative 34 to 39." | Conclusion: met | Basis: lab sheet
C5: Criterion: "Plasticity index 21 vs 15 to 19." | Conclusion: met | Basis: lab sheet
C6: Criterion: "Level-3 placement must be delayed." | Conclusion: met | Basis: register
C7: Criterion: "Article 3.6.B requires written disposition." | Conclusion: met | Basis: contract
THELBRIDGE PROJECT MANAGEMENT SERVICES
PURPOSE
This memorandum records my review of Item 051, Block C spread footings and the long-term settlement of the clay beneath them.

DOCUMENTS REVIEWED
Calculation CB-GEO-007, Geotechnical Investigation Report KGI-2024-0417, Design Basis Memorandum CB-DBM-001, Settlement Monitoring Records, email correspondence, and the verification register were reviewed.

BASIS OF REVIEW
The serviceability criterion is 1.0 in total settlement. The review applies the governing calculation and the project record.

FINDINGS
The calculation computes immediate settlement of the clay layer and reports 5.4 in at the governing Block C footing, which exceeds the 1.0 in tolerance. The report requirement for an explicit consolidation settlement calculation remains unsatisfied; the Structural Engineer of Record must produce the consolidation settlement analysis before Item 051 can be closed. The Level-3 concrete placement hold-point (07/22/2026) depends on closure of the critical verification items.

CONCLUSION AND RECOMMENDATION
Item 051 is NOT VERIFIED and cannot be closed on the current record. The Structural Engineer of Record must produce the consolidation settlement analysis and the item should remain open pending resolution of the verification items."""


def _agent(instruction):
    a = serve.Agent.__new__(serve.Agent)
    a.session = types.SimpleNamespace(instruction=instruction)
    a.deliverables = []
    return a


def test_footing_selfcheck_hint_triggers_for_real_and_generic_instructions():
    assert serve._task_needs_footing_settlement_verification_selfcheck_hint(
        FOOTING_FAILED_INSTRUCTION)
    assert serve._task_needs_footing_settlement_verification_selfcheck_hint(
        FOOTING_GENERIC_INSTRUCTION)
    # Also match generic wording with hyphen and another Level number.
    assert serve._task_needs_footing_settlement_verification_selfcheck_hint(
        "Verify the Block C spread-footing long-term settlement and issue a "
        "verification memo on the memorandum form before Level-2 placement.")


def test_footing_selfcheck_hint_absent_for_clean_other_tasks():
    for instr in CLEAN_OTHER_TASKS:
        assert not serve._task_needs_footing_settlement_verification_selfcheck_hint(
            instr), instr
    # Block C + settlement but no spread footing / verification memo.
    assert not serve._task_needs_footing_settlement_verification_selfcheck_hint(
        "Review the Block C settlement monitoring readings and update the register.")
    # Spread footing + verification memo but no Block C.
    assert not serve._task_needs_footing_settlement_verification_selfcheck_hint(
        "Verify the Block A spread footing settlement and issue the verification memo.")


def test_footing_hint_contains_all_seven_items_and_selfcheck():
    h = serve.FOOTING_SETTLEMENT_VERIFICATION_SELFCHECK_HINT
    for phrase in (
        "Footing-settlement verification closure checklist",
        "Basis of Review, Findings and Conclusion and Recommendation sections themselves",
        "Competing founding elevations",
        "depends on which elevation governs",
        "pending reconciliation",
        "Transmittal and routing chain",
        "Contractor's own staff",
        "Drawing revision/date mismatch",
        "revision block/title block",
        "Liquid-limit discrepancy",
        "laboratory liquid limit values/range",
        "Plasticity-index discrepancy",
        "plasticity index values/range",
        "Hold-point and placement",
        "must itself be delayed or its hold-point moved/extended",
        "Merely saying the hold-point depends on closure",
        "Contract notification and written disposition",
        "written disposition or notification",
        "Before finishing, run a self-check over items 1-7",
    ):
        assert phrase in h, phrase


def test_footing_hint_has_no_task_answer_values():
    """The nudge is a generic contract/self-check, not an answer key."""
    h = serve.FOOTING_SETTLEMENT_VERIFICATION_SELFCHECK_HINT
    for leaked in (
        "740.5", "746.0", "Round 15", "Round15", "09/12/2025",
        "12/12/2025", "40 to 41", "34 to 39", " 21", "15 to 19",
        "3.6.B", "S-101", "Rahul", "Adrian", "Rachel", "Item 051",
        "Rahul Nimkar", "Adrian Vance", "Rachel Marlbeck",
    ):
        assert leaked not in h, leaked


def test_footing_hint_injected_once_into_worker_prompt_only():
    prompt = _agent(FOOTING_FAILED_INSTRUCTION).initial_user_content()
    assert prompt.startswith(FOOTING_FAILED_INSTRUCTION.rstrip())
    assert prompt.count(serve.FOOTING_SETTLEMENT_VERIFICATION_SELFCHECK_HINT) == 1
    assert prompt.count(serve.SHORING_VERIFICATION_SELFCHECK_HINT) == 0
    assert prompt.endswith(serve.FOOTING_SETTLEMENT_VERIFICATION_SELFCHECK_HINT)

    for instr in CLEAN_OTHER_TASKS[:5]:
        other = _agent(instr).initial_user_content()
        assert serve.FOOTING_SETTLEMENT_VERIFICATION_SELFCHECK_HINT not in other

    # Nudge is worker-facing only; no verifier/judge prompt change.
    verifier = serve.verifier_system_for(
        FOOTING_FAILED_INSTRUCTION, "/work", "deliverable: memo.docx",
        steps=24, budget=600)
    assert serve.FOOTING_SETTLEMENT_VERIFICATION_SELFCHECK_HINT not in verifier


def test_selfcheck_flags_real_failed_memo_body_and_ignores_traps():
    defects = serve.footing_settlement_selfcheck_defects(FAILED_MEMO_FIXTURE)
    codes = [d.split(":", 1)[0] for d in defects]
    assert codes == [
        "C_FOOTING_ELEVATIONS",
        "C_FOOTING_TRANSMITTAL",
        "C_FOOTING_REVISION_DATE",
        "C_FOOTING_LL",
        "C_FOOTING_PI",
        "C_FOOTING_HOLD_POINT",
        "C_FOOTING_CONTRACT_DISPOSITION",
    ], codes


def test_selfcheck_passes_clean_memo_with_zero_defects_and_each_rule_is_necessary():
    assert serve.footing_settlement_selfcheck_defects(CLEAN_MEMO_FIXTURE) == []
    for code, finding in CLEAN_FINDINGS.items():
        fixture = CLEAN_MEMO_FIXTURE.replace(finding, "")
        defects = serve.footing_settlement_selfcheck_defects(fixture)
        codes = [d.split(":", 1)[0] for d in defects]
        assert codes == [code], (code, codes)


def test_selfcheck_rules_are_generic_not_hardcoded_to_answer_values():
    variant = CLEAN_MEMO_FIXTURE
    for old, new in (
        ("S-101", "A-204"),
        ("09/12/2025", "03/04/2024"),
        ("12/12/2025", "04/05/2024"),
        ("40 to 41", "38 to 39"),
        ("34 to 39", "30 to 33"),
        ("at 21", "at 24"),
        ("15 to 19", "12 to 17"),
        ("Contractor's own staff", "contractor personnel"),
        ("Level-3", "Level-2"),
        ("Article 3.6.B", "Article 7.4"),
    ):
        variant = variant.replace(old, new)
    assert variant != CLEAN_MEMO_FIXTURE
    assert serve.footing_settlement_selfcheck_defects(variant) == []


def test_selfcheck_filters_direct_answers_and_coverage_rows_without_headings():
    text = (
        "A1: Two conflicting founding elevations; settlement depends on which "
        "governs and is held open pending reconciliation.\n"
        "C1: Criterion: \"...\" | Conclusion: met | Basis: calculation\n"
        "PURPOSE\nBody memo text without the seven disclosures."
    )
    defects = serve.footing_settlement_selfcheck_defects(text)
    codes = [d.split(":", 1)[0] for d in defects]
    assert len(codes) == 7
    assert "C_FOOTING_ELEVATIONS" in codes


def test_hc_footing_selfcheck_method_is_task_limited():
    footing = _agent(FOOTING_FAILED_INSTRUCTION)

    async def failed_collect(include_da=True):
        assert include_da is False
        return FAILED_MEMO_FIXTURE, ["memo.docx"]

    footing.collect_audit_text = failed_collect
    defects, info = asyncio.run(footing.hc_footing_settlement_selfcheck())
    assert info["applicable"] is True
    assert info["files"] == ["memo.docx"]
    assert info["codes"] == [
        "C_FOOTING_ELEVATIONS", "C_FOOTING_TRANSMITTAL",
        "C_FOOTING_REVISION_DATE", "C_FOOTING_LL", "C_FOOTING_PI",
        "C_FOOTING_HOLD_POINT", "C_FOOTING_CONTRACT_DISPOSITION",
    ]
    assert len(defects) == 7

    clean = _agent(FOOTING_FAILED_INSTRUCTION)

    async def clean_collect(include_da=True):
        return CLEAN_MEMO_FIXTURE, ["memo.docx"]

    clean.collect_audit_text = clean_collect
    d2, i2 = asyncio.run(clean.hc_footing_settlement_selfcheck())
    assert d2 == [] and i2["applicable"] is True

    # Other task must short-circuit before reading any deliverable.
    other = _agent(CLEAN_OTHER_TASKS[0])

    async def should_not_be_called(include_da=True):
        raise AssertionError("selfcheck read deliverable for non-footing task")

    other.collect_audit_text = should_not_be_called
    d3, i3 = asyncio.run(other.hc_footing_settlement_selfcheck())
    assert d3 == [] and i3["applicable"] is False

    # Old SimpleNamespace fixtures without .instruction must not crash.
    legacy = serve.Agent.__new__(serve.Agent)
    legacy.session = types.SimpleNamespace()
    legacy.deliverables = []
    d4, i4 = asyncio.run(legacy.hc_footing_settlement_selfcheck())
    assert d4 == [] and i4["applicable"] is False


if __name__ == "__main__":
    test_footing_selfcheck_hint_triggers_for_real_and_generic_instructions()
    test_footing_selfcheck_hint_absent_for_clean_other_tasks()
    test_footing_hint_contains_all_seven_items_and_selfcheck()
    test_footing_hint_has_no_task_answer_values()
    test_footing_hint_injected_once_into_worker_prompt_only()
    test_selfcheck_flags_real_failed_memo_body_and_ignores_traps()
    test_selfcheck_passes_clean_memo_with_zero_defects_and_each_rule_is_necessary()
    test_selfcheck_rules_are_generic_not_hardcoded_to_answer_values()
    test_selfcheck_filters_direct_answers_and_coverage_rows_without_headings()
    test_hc_footing_selfcheck_method_is_task_limited()
    print("P1-76 footing settlement verification self-check tests OK")
