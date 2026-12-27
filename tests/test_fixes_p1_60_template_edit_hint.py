"""P1-60: supplied guide/template editing hint is generic and only injected when relevant."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import serve  # noqa: E402


def test_hint_triggers_for_guide_specification_edit_task():
    inst = (
        "Edit the supplied guide specifications for Division 26 sections. "
        "Each delivered .docx must be an edited guide specification with fidelity and length preserved."
    )
    assert serve._task_needs_template_edit_hint(inst)


def test_hint_triggers_for_revise_provided_template():
    inst = "Revise the provided template and preserve its clause structure."
    assert serve._task_needs_template_edit_hint(inst)


def test_hint_absent_for_plain_new_document_task():
    inst = "Build a new workbook with three sheets from the raw measurements and submit it."
    assert not serve._task_needs_template_edit_hint(inst)


def test_hint_text_forbids_short_summary_replacement():
    assert "do NOT replace a supplied guide specification" in serve.TEMPLATE_EDIT_HINT
    assert "preserve its section/clause numbering" in serve.TEMPLATE_EDIT_HINT
    assert ".SEC" in serve.TEMPLATE_EDIT_HINT
    assert "fidelity and length" in serve.TEMPLATE_EDIT_HINT
    assert "do NOT manually retype" in serve.TEMPLATE_EDIT_HINT
    assert "ALL text nodes" in serve.TEMPLATE_EDIT_HINT


if __name__ == "__main__":
    test_hint_triggers_for_guide_specification_edit_task()
    test_hint_triggers_for_revise_provided_template()
    test_hint_absent_for_plain_new_document_task()
    test_hint_text_forbids_short_summary_replacement()
    print("P1-60 template edit hint tests OK")