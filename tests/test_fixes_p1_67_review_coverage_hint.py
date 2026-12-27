"""P1-67: review/response coverage hint for rubric tasks."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import serve  # noqa: E402


def test_review_coverage_hint_triggers_for_landscape_brief():
    inst = (
        "Garrett wants the L-4 street tree revision worked into the landscape "
        "sheets. Check it against the current landscape sheets and the "
        "resubmittal tracker, then tell me whether we can commit to that date "
        "on this revision and what has to happen first."
    )
    assert serve._task_needs_review_coverage_hint(inst)


def test_review_coverage_hint_triggers_for_condition_and_comment_tasks():
    assert serve._task_needs_review_coverage_hint(
        "Respond to the agency review comments and list every condition.")
    assert serve._task_needs_review_coverage_hint(
        "Review the issued-for-construction set and verify the tracker.")


def test_review_coverage_hint_absent_for_plain_ifc_review_memo():
    inst = "Review the IFC documents and write a memo.docx."
    assert not serve._task_needs_review_coverage_hint(inst)


def test_review_coverage_hint_absent_for_pure_sizing_task():
    inst = "Size every low-voltage feeder and branch circuit using the data."
    assert not serve._task_needs_review_coverage_hint(inst)


def test_review_coverage_hint_requires_numbered_item_table_and_memo_text():
    h = serve.REVIEW_COVERAGE_HINT
    assert "every numbered condition" in h
    assert "coverage table" in h
    assert "not only in a separate working file" in h
    assert "exact decision question" in h


if __name__ == "__main__":
    test_review_coverage_hint_triggers_for_landscape_brief()
    test_review_coverage_hint_triggers_for_condition_and_comment_tasks()
    test_review_coverage_hint_absent_for_pure_sizing_task()
    test_review_coverage_hint_requires_numbered_item_table_and_memo_text()
    print("P1-67 review coverage hint tests OK")