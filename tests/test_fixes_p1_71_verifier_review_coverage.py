"""P1-71: independent verifier must audit numbered conditions and agency primacy."""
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


def test_verifier_addendum_present_for_landscape_review_task():
    p = serve.verifier_system_for(LANDSCAPE, "/work", "deliverable: memo.docx",
                                  steps=24, budget=600)
    assert "Extra checks for this review/resubmittal/approval task" in p
    assert "Scan EVERY supplied PDF, DOCX, XLSX" in p
    assert "agency's written conditions as controlling" in p
    assert LANDSCAPE in p


def test_verifier_addendum_absent_for_unrelated_sizing_task():
    instr = "Size every low-voltage feeder and branch circuit using the data."
    p = serve.verifier_system_for(instr, "/work", "deliverable: out.xlsx",
                                  steps=24, budget=600)
    assert "Extra checks for this review/resubmittal/approval task" not in p
    assert instr in p


def test_verifier_addendum_requires_item_ids_and_disposition():
    a = serve.VERIFIER_REVIEW_COVERAGE_ADDENDUM
    assert "omitted, misstated, or answered with the wrong" in a
    assert "name the omitted item IDs" in a
    assert "cannot waive, amend or close an agency condition" in a


if __name__ == "__main__":
    test_verifier_addendum_present_for_landscape_review_task()
    test_verifier_addendum_absent_for_unrelated_sizing_task()
    test_verifier_addendum_requires_item_ids_and_disposition()
    print("P1-71 verifier review coverage tests OK")