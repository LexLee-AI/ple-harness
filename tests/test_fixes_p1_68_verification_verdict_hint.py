"""P1-68: verification-memo rule hint for design/submittal verification tasks."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import serve  # noqa: E402


SHORING_BRIEF = (
    "Item 048 on our Package A register falls due on 07/20/2026, and the Block B "
    "plant-room excavation the Contractor has planned for 08/10/2026 cannot "
    "start until it is closed. I am taking it myself. Item 048 is the Kesterline "
    "shoring design for that excavation. Kesterline has since supplemented the "
    "sealed Rev.1 with Rev.2, sent under its letter KE-L-2026-0713, which is "
    "attached, and is asking for verification on that basis so that the "
    "excavation can go ahead. Verify the item on its current revision against "
    "the logged groundwater and subsurface conditions."
)


def test_verification_verdict_hint_triggers_for_shoring_brief():
    assert serve._task_needs_verification_verdict_hint(SHORING_BRIEF)


def test_verification_verdict_hint_triggers_for_design_verification():
    assert serve._task_needs_verification_verdict_hint(
        "Provide the design verification memo for the revised submittal.")
    assert serve._task_needs_verification_verdict_hint(
        "Verify the calculation basis against the governing code.")


def test_verification_verdict_hint_absent_for_unrelated_tasks():
    assert not serve._task_needs_verification_verdict_hint(
        "Review the IFC documents and write a memo.docx.")
    assert not serve._task_needs_verification_verdict_hint(
        "Size every low-voltage feeder and branch circuit using the data.")
    assert not serve._task_needs_verification_verdict_hint(
        "Update the landscape sheet revision and tracker.")


def test_verification_verdict_hint_requires_independent_check_and_no_rubber_stamp():
    h = serve.VERIFICATION_VERDICT_HINT
    assert "independently recompute or test" in h
    assert "carried forward as they stand" in h
    assert "do not default to 'adequate', 'verified', or 'no issues'" in h
    assert "unverified" in h


if __name__ == "__main__":
    test_verification_verdict_hint_triggers_for_shoring_brief()
    test_verification_verdict_hint_triggers_for_design_verification()
    test_verification_verdict_hint_absent_for_unrelated_tasks()
    test_verification_verdict_hint_requires_independent_check_and_no_rubber_stamp()
    print("P1-68 verification verdict hint tests OK")