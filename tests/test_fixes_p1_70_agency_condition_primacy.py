"""P1-70: governing-approval primacy hint for agency condition tasks."""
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


def test_agency_hint_triggers_for_landscape_resubmittal():
    assert serve._task_needs_agency_condition_primacy_hint(LANDSCAPE)
    assert serve._task_needs_agency_condition_primacy_hint(
        "Condition 14 of the approval letter governs this resubmittal.")
    assert serve._task_needs_agency_condition_primacy_hint(
        "Check the development standards and response to agency review comments.")


def test_agency_hint_absent_for_unrelated_tasks():
    assert not serve._task_needs_agency_condition_primacy_hint(
        "Size every low-voltage feeder and branch circuit using the data.")
    assert not serve._task_needs_agency_condition_primacy_hint(
        "Design a phased data-center campus as a 3D BIM model.")
    assert not serve._task_needs_agency_condition_primacy_hint(
        "Update the guide specification template for Division 26.")


def test_agency_hint_states_conditions_override_applicant_claims():
    h = serve.AGENCY_CONDITION_PRIMACY_HINT
    assert "approving agency's written conditions control" in h
    assert "cannot waive, amend, close or override" in h
    assert "issuing the decision in writing" in h or "issues the decision in writing" in h
    assert "applicant/consultant email" in h


if __name__ == "__main__":
    test_agency_hint_triggers_for_landscape_resubmittal()
    test_agency_hint_absent_for_unrelated_tasks()
    test_agency_hint_states_conditions_override_applicant_claims()
    print("P1-70 agency condition primacy tests OK")