"""P1-69: revision-change audit hint for revised/supplemented submittals."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import serve  # noqa: E402


SHORING_BRIEF = (
    "Item 048 is the Kesterline shoring design for that excavation. Kesterline "
    "has since supplemented the sealed Rev.1 with Rev.2, sent under its letter "
    "KE-L-2026-0713, which is attached, and is asking for verification on that "
    "basis so that the excavation can go ahead. Verify the item on its current "
    "revision against the logged groundwater and subsurface conditions."
)


def test_revision_diff_hint_triggers_for_shoring_brief():
    assert serve._task_needs_revision_diff_hint(SHORING_BRIEF)


def test_revision_diff_hint_triggers_for_numbered_and_revised_submittal():
    assert serve._task_needs_revision_diff_hint(
        "Review drawing S-201 Rev. 3 against the comments.")
    assert serve._task_needs_revision_diff_hint(
        "Check the revised shoring design and report any new risks.")
    assert serve._task_needs_revision_diff_hint(
        "The supplier supplemented the original submittal with Revision 2.")


def test_revision_diff_hint_absent_for_unrelated_tasks():
    assert not serve._task_needs_revision_diff_hint(
        "Size every low-voltage feeder and branch circuit using the data.")
    assert not serve._task_needs_revision_diff_hint(
        "Review the IFC documents and write a memo.docx.")
    assert not serve._task_needs_revision_diff_hint(
        "Update the landscape sheet revision and tracker.")
    assert not serve._task_needs_revision_diff_hint(
        "Complete the guide specification template.")


def test_revision_diff_hint_requires_record_check_and_new_risk_audit():
    h = serve.REVISION_DIFF_HINT
    assert "locate both the earlier revision and the current revision" in h
    assert "claim, not proof" in h
    assert "recompute each check the change affects" in h
    assert "dewatering, uplift, heave" in h


if __name__ == "__main__":
    test_revision_diff_hint_triggers_for_shoring_brief()
    test_revision_diff_hint_triggers_for_numbered_and_revised_submittal()
    test_revision_diff_hint_absent_for_unrelated_tasks()
    test_revision_diff_hint_requires_record_check_and_new_risk_audit()
    print("P1-69 revision diff hint tests OK")