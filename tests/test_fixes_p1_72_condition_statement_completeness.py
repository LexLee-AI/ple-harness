"""P1-72: condition coverage must state requirement, owner, and decision effect."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import serve  # noqa: E402


def test_worker_requires_three_elements_not_bare_condition_id():
    h = serve.REVIEW_COVERAGE_HINT
    assert "for each numbered condition state (a) what it requires, (b) the responsible agency or party" in h
    assert "A bare condition number or generic mention of a determination is NOT coverage" in h


def test_verifier_requires_three_elements_and_missing_element_label():
    a = serve.VERIFIER_REVIEW_COVERAGE_ADDENDUM
    assert "must explicitly state (a) what the item requires, (b)" in a
    assert "the responsible agency or party" in a
    assert "A bare mention of the item ID" in a
    assert "the missing element (a/b/c)" in a


def test_verifier_addendum_still_injected_for_landscape():
    instr = "Check it against the current landscape sheets and the resubmittal tracker, then tell me whether we can commit."
    p = serve.verifier_system_for(instr, "/w", "deliverable: memo.docx", 24, 600)
    assert "the missing element (a/b/c)" in p


if __name__ == "__main__":
    test_worker_requires_three_elements_not_bare_condition_id()
    test_verifier_requires_three_elements_and_missing_element_label()
    test_verifier_addendum_still_injected_for_landscape()
    print("P1-72 condition statement completeness tests OK")