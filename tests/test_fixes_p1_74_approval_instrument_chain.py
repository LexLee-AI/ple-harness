"""P1-74: approval-instrument chain hint and verifier check for landscape/resubmittal tasks."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import serve  # noqa: E402


LANDSCAPE = (
    "Garrett wants the L-4 street tree revision worked into the landscape "
    "sheets and the package back to Yeoman for the 11/30 resubmittal. Check it "
    "against the current landscape sheets and the resubmittal tracker, then "
    "tell me whether we can commit to that date on this revision and what has "
    "to happen first. One memo to Callaway for my signature, dated 10/31/2026."
)


def test_approval_chain_hint_triggers_for_landscape_resubmittal():
    assert serve._task_needs_approval_instrument_chain_hint(LANDSCAPE)
    assert serve._task_needs_approval_instrument_chain_hint(
        "Condition 14 of the approval letter governs this resubmittal.")
    assert serve._task_needs_approval_instrument_chain_hint(
        "Review the common-area landscape plan against the tentative map conditions.")
    assert serve._task_needs_approval_instrument_chain_hint(
        "Check the plan check comments and development review determination.")


def test_approval_chain_hint_absent_for_unrelated_tasks():
    assert not serve._task_needs_approval_instrument_chain_hint(
        "Size every low-voltage feeder and branch circuit using the data.")
    assert not serve._task_needs_approval_instrument_chain_hint(
        "Design a phased data-center campus as a 3D BIM model.")
    assert not serve._task_needs_approval_instrument_chain_hint(
        "Update the guide specification template for Division 26.")


def test_approval_chain_hint_requires_reading_instrument_and_decision_chain():
    h = serve.APPROVAL_INSTRUMENT_CHAIN_HINT
    assert "Recorded-approval determination chain" in h
    assert "not only the plan-check comment letter, resubmittal tracker" in h
    assert "Conditions_of_Approval" in h
    assert "Search the extracted text for the proposed work" in h
    assert "controlling condition number" in h
    assert "deciding agency or body" in h
    assert "no resubmittal date can be committed until it issues" in h
    assert "Do not treat a target date, tracker deadline or applicant/consultant email" in h


def test_verifier_requires_independent_approval_instrument_check():
    a = serve.VERIFIER_REVIEW_COVERAGE_ADDENDUM
    assert "Before PASS, independently locate and extract the recorded approval instrument itself" in a
    assert "Conditions_of_Approval PDF" in a
    assert "missing element, condition and agency" in a
    p = serve.verifier_system_for(LANDSCAPE, "/work", "deliverable: memo.docx",
                                  steps=24, budget=600)
    assert "Before PASS, independently locate and extract the recorded approval instrument itself" in p
    assert LANDSCAPE in p


if __name__ == "__main__":
    test_approval_chain_hint_triggers_for_landscape_resubmittal()
    test_approval_chain_hint_absent_for_unrelated_tasks()
    test_approval_chain_hint_requires_reading_instrument_and_decision_chain()
    test_verifier_requires_independent_approval_instrument_check()
    print("P1-74 approval instrument chain tests OK")