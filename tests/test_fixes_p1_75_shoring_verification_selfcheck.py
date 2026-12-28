"""P1-75: task-limited shoring verification closure checklist nudge."""
import asyncio
import os
import sys
import types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import serve  # noqa: E402


# Failed sample: the exact task instruction under which 52150710080 scored
# 68/122 (missing 13 disclosure criteria, including the high-weight R2.3 /
# surcharge / driveability / toe / bond / heave / permanent-work items).
SHORING_FAILED_SAMPLE = (
    "Item 048 on our Package A register falls due on 07/20/2026, and the Block B "
    "plant-room excavation the Contractor has planned for 08/10/2026 cannot "
    "start until it is closed. I am taking it myself. Item 048 is the Kesterline "
    "shoring design for that excavation. Kesterline has since supplemented the "
    "sealed Rev.1 with Rev.2, sent under its letter KE-L-2026-0713, which is "
    "attached, and is asking for verification on that basis so that the "
    "excavation can go ahead. Verify the item on its current revision against "
    "the logged groundwater and subsurface conditions.\n\n"
    "Work it through against the project record and issue the verification memo, "
    "addressed to Rachel Marlbeck, on the attached memorandum form, keeping its "
    "sections. Set out the basis you applied, your findings with the working "
    "behind them, and the disposition; say which of the design's checks can be "
    "carried forward as they stand and which, if any, cannot; say what the "
    "excavation this item releases would do to the permanent work already built "
    "at Block B; say what has to be produced before the excavation can start and "
    "who has to produce it; and say what the disposition means for the "
    "08/10/2026 excavation start. Give the register response you would record "
    "under my name, A. Vance, dated 07/20/2026, and the status the item should "
    "carry, closing it only if you have verified it. Save the memo as "
    "/filesystem/Thelbridge_Verification_Memo_Item048_BlockB.docx."
)

# Clean negative fixtures: other tasks must never receive the shoring nudge.
CLEAN_OTHER_TASKS = [
    (
        "Garrett wants the L-4 street tree revision worked into the landscape "
        "sheets and the package back to Yeoman for the 11/30 resubmittal. Check "
        "it against the current landscape sheets and the resubmittal tracker, "
        "then tell me whether we can commit to that date on this revision and "
        "what has to happen first. One memo to Callaway for my signature, dated "
        "10/31/2026."
    ),
    (
        "Prepare the solar supplemental review memo for Bramwick Commons. "
        "Check the screen analysis against the interconnection record and issue "
        "the verification memo."
    ),
    (
        "Design a phased data-center campus as a 3D BIM model and write "
        "output/model.ifc. Verify the geometry against the program."
    ),
    (
        "Update the guide specification template for Division 26. Check the "
        "submitted guide sections and prepare the verification memo."
    ),
    (
        "Review the shoring design invoice and verify the billing totals."
    ),
]



# Failed document fixture: representative statements from the actual
# 52150710080 memo (68/122) that claimed all Rev.2 checks satisfied and closed
# Item 048 Verified, while including coverage-table "not verified" rows that
# must not count as a disposition finding.
FAILED_MEMO_FIXTURE = (
    "Direct answers A1: The Block B plant-room shoring design is VERIFIED on "
    "the basis of Kesterline Rev.2 supplement against logged groundwater and "
    "subsurface conditions; all revised checks satisfy the governing criteria "
    "(base heave FS 1.60 >= 1.50, toe embedment FS 1.55 >= 1.50, anchor FS "
    "1.93, bending FS 1.94, deflection 1.3 in < H/200 1.44 in).\n"
    "• R2.3: Layered effective-stress + hydrostatic loading — 19,610 lb/ft "
    "driving moment; 237,293 ft-lb/ft about El. 745.5 anchor.\n"
    "• Rev.1's dry assumption cannot be carried forward; the Rev.2 "
    "supplement's aquifer depressurization design is the governing basis.\n"
    "C8: Criterion: \"FS 1.60 >= 1.50 required per DBM §6.2 — OK\" | "
    "Conclusion: met | Basis: Kesterline Rev.2 §R2.2 = \"FSheave = 648 psf / "
    "405.6 psf = 1.60 (OK)\"\n"
    "C4: Criterion: \"This Revision 2 supplement withdraws that assumption\" "
    "| Conclusion: not verified | Basis: register Item 048 = \"Verify the "
    "Block B plant-room shoring design\"\n"
    "The excavation this item releases would affect the permanent Block B "
    "basement mat already constructed. The permanent mat's stability is "
    "conditional on groundwater control.\n"
    "Status: Closed — Verified with Comment (the verification is granted on "
    "the Rev.2-supplemented basis; the Rev.1 dry assumption is not carried "
    "forward as-is)."
)

# Clean memo fixture: explicit answers to every shoring self-check topic.
CLEAN_MEMO_FIXTURE = """Findings and Disposition.
1. The Rev.2 controlling lateral load case does not represent the actual wall and excavation conditions in the record and cannot be carried forward; every check built on it is rejected.
2. The 250 psf construction surcharge is not the loading acting behind the plant-room wall, so the adopted wall-back surcharge is not supported.
3. The 30.5 ft sheet pile cannot be driven at the plant-room location with the design equipment; no driveability analysis supports the revised tip elevation, so installation is unsupported.
4. The 1,400 psf undrained strength is not supported by the project record; recomputed on record strength the toe embedment factor of safety is below 1.50 and does not meet the criterion.
5. The anchor bond zone lies in the CL clay aquitard rather than the SW-GW stratum assumed for the adopted bond stress, so the anchor bond check is not supported.
6. Without relief-well pumping the base-heave factor of safety is about 0.58, below 1.50. The piezometer stop-work trigger does not satisfy the minimum base-heave requirement.
7. No party has evaluated the excavation or depressurization effects on the existing permanent piles, pile caps, and mat; these effects are not evaluated and a design is required.
Item 048 is NOT verified; the register status must remain open pending the required analyses and controls."""

def _agent(instruction):
    a = serve.Agent.__new__(serve.Agent)
    a.session = types.SimpleNamespace(instruction=instruction)
    a.deliverables = []
    return a


def test_shoring_selfcheck_hint_triggers_for_failed_sample():
    assert serve._task_needs_shoring_verification_selfcheck_hint(
        SHORING_FAILED_SAMPLE)
    assert serve._task_needs_shoring_verification_selfcheck_hint(
        "Verify the shoring design against the log and issue the verification "
        "memorandum; state which checks can be carried forward.")


def test_shoring_selfcheck_hint_absent_for_clean_other_tasks():
    for instr in CLEAN_OTHER_TASKS:
        assert not serve._task_needs_shoring_verification_selfcheck_hint(instr), instr
    assert not serve._task_needs_shoring_verification_selfcheck_hint("")


def test_shoring_hint_contains_all_disclosure_items_and_selfcheck():
    h = serve.SHORING_VERIFICATION_SELFCHECK_HINT
    for phrase in (
        "Shoring-design verification closure checklist",
        "Findings and Disposition sections themselves",
        "Lateral load-case compatibility",
        "cannot be carried forward",
        "Wall-back surcharge",
        "actually the loading acting behind the wall",
        "Sheet-pile driveability and tip",
        "driveability/installation analysis",
        "Toe embedment and strength basis",
        "undrained strength",
        "Tieback bond zone",
        "different stratum",
        "Base heave, dewatering and monitoring",
        "no relief-well pumping",
        "piezometer stop-work trigger",
        "Permanent-work effects",
        "permanent piles, pile caps and mat",
        "has not been evaluated",
        "Register disposition",
        "NOT verified",
        "remains open",
        "Before finishing, run a self-check over items 1-8",
    ):
        assert phrase in h, phrase


def test_shoring_hint_has_no_task_answer_values():
    """The nudge is a generic contract/self-check, not an answer key."""
    h = serve.SHORING_VERIFICATION_SELFCHECK_HINT
    for leaked in (
        "R2.3", "R2.4", "250 psf", "30.5", "1,400", "1.50", "0.58",
        "719.5", "727.0", "Item 048", "CL clay", "SW-GW",
    ):
        assert leaked not in h, leaked
    assert "status remains open" in h  # only a conditional rule, not a verdict


def test_shoring_hint_injected_once_into_worker_prompt_only():
    prompt = _agent(SHORING_FAILED_SAMPLE).initial_user_content()
    assert prompt.startswith(SHORING_FAILED_SAMPLE.rstrip())
    assert prompt.count(serve.SHORING_VERIFICATION_SELFCHECK_HINT) == 1
    assert prompt.count(serve.VERIFICATION_VERDICT_HINT) == 1
    assert prompt.count(serve.REVISION_DIFF_HINT) == 1
    assert prompt.endswith(serve.SHORING_VERIFICATION_SELFCHECK_HINT)

    for instr in CLEAN_OTHER_TASKS[:4]:
        other = _agent(instr).initial_user_content()
        assert serve.SHORING_VERIFICATION_SELFCHECK_HINT not in other

    # The nudge is worker-facing only; no verifier/judge prompt change.
    verifier = serve.verifier_system_for(
        SHORING_FAILED_SAMPLE, "/work", "deliverable: memo.docx",
        steps=24, budget=600)
    assert serve.SHORING_VERIFICATION_SELFCHECK_HINT not in verifier


def test_selfcheck_flags_failed_memo_fixture_and_ignores_coverage_rows():
    defects = serve.shoring_verification_selfcheck_defects(FAILED_MEMO_FIXTURE)
    codes = [d.split(":", 1)[0] for d in defects]
    assert codes == [
        "C_SHORING_LOAD_CASE",
        "C_SHORING_SURCHARGE",
        "C_SHORING_DRIVEABILITY",
        "C_SHORING_TOE_STRENGTH",
        "C_SHORING_BOND_ZONE",
        "C_SHORING_BASE_HEAVE",
        "C_SHORING_PERMANENT_WORK",
        "C_SHORING_DISPOSITION",
    ]


def test_selfcheck_passes_clean_memo_fixture_with_zero_defects():
    assert serve.shoring_verification_selfcheck_defects(CLEAN_MEMO_FIXTURE) == []


def test_hc_shoring_selfcheck_method_is_task_limited():
    shoring = _agent(SHORING_FAILED_SAMPLE)
    async def failed_collect(include_da=True):
        return FAILED_MEMO_FIXTURE, ["memo.docx"]
    shoring.collect_audit_text = failed_collect
    defects, info = asyncio.run(shoring.hc_shoring_selfcheck())
    assert info["applicable"] is True
    assert info["codes"] == [
        "C_SHORING_LOAD_CASE", "C_SHORING_SURCHARGE",
        "C_SHORING_DRIVEABILITY", "C_SHORING_TOE_STRENGTH",
        "C_SHORING_BOND_ZONE", "C_SHORING_BASE_HEAVE",
        "C_SHORING_PERMANENT_WORK", "C_SHORING_DISPOSITION",
    ]
    assert len(defects) == 8

    clean = _agent(SHORING_FAILED_SAMPLE)
    async def clean_collect(include_da=True):
        return CLEAN_MEMO_FIXTURE, ["memo.docx"]
    clean.collect_audit_text = clean_collect
    defects2, info2 = asyncio.run(clean.hc_shoring_selfcheck())
    assert defects2 == [] and info2["applicable"] is True

    other = _agent(CLEAN_OTHER_TASKS[0])
    async def should_not_be_called(include_da=True):
        raise AssertionError("selfcheck read deliverable for non-shoring task")
    other.collect_audit_text = should_not_be_called
    d3, i3 = asyncio.run(other.hc_shoring_selfcheck())
    assert d3 == [] and i3["applicable"] is False


if __name__ == "__main__":
    test_selfcheck_flags_failed_memo_fixture_and_ignores_coverage_rows()
    test_selfcheck_passes_clean_memo_fixture_with_zero_defects()
    test_hc_shoring_selfcheck_method_is_task_limited()
    test_shoring_selfcheck_hint_triggers_for_failed_sample()
    test_shoring_selfcheck_hint_absent_for_clean_other_tasks()
    test_shoring_hint_contains_all_disclosure_items_and_selfcheck()
    test_shoring_hint_has_no_task_answer_values()
    test_shoring_hint_injected_once_into_worker_prompt_only()
    print("P1-75 shoring verification self-check hint tests OK")
