"""P1-66: catalogue/product-selection hint is injected for catalogue-driven tasks."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import serve  # noqa: E402


def test_catalog_hint_triggers_for_joist_deck_design():
    inst = (
        "Design the roof deck using open-web steel joists at 6 ft on centre. "
        "Use the supplied manufacturer catalogue and templates."
    )
    assert serve._task_needs_catalog_selection_hint(inst)


def test_catalog_hint_triggers_for_explicit_catalogue_task():
    inst = "Select each breaker from the product table; unlisted combinations fail."
    assert serve._task_needs_catalog_selection_hint(inst)


def test_catalog_hint_absent_for_plain_memo_task():
    inst = "Write a memo explaining the schedule delay and the resubmittal date."
    assert not serve._task_needs_catalog_selection_hint(inst)


def test_catalog_hint_text_requires_exact_row_and_lookup_check():
    h = serve.CATALOG_SELECTION_HINT
    assert "EXACT row" in h
    assert "never invent a code/gage/pattern combination" in h
    assert "lookup/assertion" in h
    assert "closest VALID listed row" in h


if __name__ == "__main__":
    test_catalog_hint_triggers_for_joist_deck_design()
    test_catalog_hint_triggers_for_explicit_catalogue_task()
    test_catalog_hint_absent_for_plain_memo_task()
    test_catalog_hint_text_requires_exact_row_and_lookup_check()
    print("P1-66 catalog selection hint tests OK")