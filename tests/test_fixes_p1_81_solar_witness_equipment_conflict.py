"""P1-81: strengthen solar-witness self-check for equipment conflicts,
conditional closure, document-store filing and per-array scheduling items."""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import serve  # noqa: E402
import test_fixes_p1_79_solar_witness_package_selfcheck as base  # noqa: E402


def _codes(text):
    return [d.split(":", 1)[0]
            for d in serve.solar_witness_package_selfcheck_defects(text)]


def test_clean_fixture_passes_with_new_rules():
    assert serve.solar_witness_package_selfcheck_defects(
        base.CLEAN_MEMO_FIXTURE) == []


def test_single_model_cover_sheet_confirmation_fails_conflict_rule():
    fixture = base.CLEAN_MEMO_FIXTURE.replace(
        base.CLEAN_FINDINGS["C_SOLAR_WITNESS_EQUIPMENT_CONFLICT"],
        "1a. For the Alpha Municipal Array, the cover sheet lists Alpha Power "
        "AP-100 and the CEL body confirms Alpha Power AP-100 is carried.")
    assert _codes(fixture) == ["C_SOLAR_WITNESS_EQUIPMENT_CONFLICT"]


def test_conflict_rule_requires_two_distinct_models_and_conflict_cue():
    assert not serve._solar_witness_equipment_conflict_ok([
        "I reconciled the cover sheet against the commissioning wiki and the "
        "later equipment-substitution record, which governs the actual "
        "installed inverter."])
    assert not serve._solar_witness_equipment_conflict_ok([
        "The cover sheet cites CEL-2025-Q2 and the wiki cites ENG-PRC-014."])
    assert not serve._solar_witness_equipment_conflict_ok([
        "The cover sheet lists Alpha Power AP-100 and the actual installed "
        "unit is Beta Energy BE-200."])  # no difference/conflict cue
    assert serve._solar_witness_equipment_conflict_ok([
        "The cover sheet lists Alpha Power AP-100, but the commissioning wiki "
        "substitution record shows the actual installed model is Beta Energy "
        "BE-200 instead."])
    assert serve._solar_witness_equipment_conflict_ok([
        "The cover sheet lists Alpha Power AP-100, but the commissioning wiki "
        "shows Beta Energy BE-200."])
    # A weak conjunction across two sentences must not join two models.
    assert not serve._solar_witness_equipment_conflict_ok([
        "The cover sheet lists Alpha Power AP-100.",
        "The actual installed unit is Beta Energy BE-200, but the wiki "
        "does not list its waiver."])
    # Document/standard codes must not count as equipment model tokens.
    assert serve._solar_witness_model_tokens(
        "CEL-2025-Q2 ENG-PRC-014 IEEE 1547.1 TCS-02") == set()
    assert serve._solar_witness_model_tokens(
        "Certified Equipment List CEL-2025-Q2 and Section 1.3") == set()
    # A prose lead-in must not turn a document code into a second model.
    assert not serve._solar_witness_equipment_conflict_ok([
        "The commissioning record states Model listed on Certified Equipment "
        "List CEL-2025-Q2 with Pass — but the CEL-2025-Q2 body does not list "
        "Alpha Power AP-100 anywhere in the Inverters sheet.",
        "The actual installed equipment (Alpha Power AP-100) is governed by "
        "the CEL-2025-Q2 body, which does not carry it."])


def test_conditional_open_closure_and_pending_filing_are_flagged():
    app = base.CLEAN_FINDINGS["C_SOLAR_WITNESS_APP_STATE"]
    for bad in (
        "5. App state: work package 45 is Closed only when the package "
        "arrays and scheduling items agree; its journal records the batch "
        "determination with one scheduling item for the Alpha Municipal Array.",
        "5. App state: the case is Open and will be closed once the package "
        "arrays and scheduling items agree; its journal records the batch "
        "determination with one scheduling item for the Alpha Municipal Array.",
        "5. App state: the case remains open pending scheduling items; the "
        "journal records the batch determination with one scheduling item "
        "for the Alpha Municipal Array.",
    ):
        fixture = base.CLEAN_MEMO_FIXTURE.replace(app, bad)
        assert _codes(fixture) == ["C_SOLAR_WITNESS_APP_STATE"], bad
    filing = base.CLEAN_FINDINGS["C_SOLAR_WITNESS_DOCUMENT_FILING"]
    bad_filing = (
        "4. Document filing: no deliverable has been filed in the Program "
        "Office's municipal/commissioning folder in the document store yet; "
        "filing is pending case closure.")
    fixture = base.CLEAN_MEMO_FIXTURE.replace(filing, bad_filing)
    assert _codes(fixture) == ["C_SOLAR_WITNESS_DOCUMENT_FILING"]


def test_document_filing_requires_store_folder_filing_and_link():
    filing = base.CLEAN_FINDINGS["C_SOLAR_WITNESS_DOCUMENT_FILING"]
    for bad in (
        "4. Document Filing: The Word document is saved locally and "
        "referenced in a Program Office email.",
        "4. Document Filing: The Word document is filed in the Program "
        "Office's municipal/commissioning folder at "
        "/filesystem/Commissioning/Municipal/Municipal_Witness_Test_"
        "Package.docx and linked to the delivered file.",
        "4. Document Filing: The Word document will be uploaded to the "
        "Program Office municipal/commissioning folder in the document "
        "store and linked to the delivered file.",
        "4. Document Filing: The Word document is archived in the Program "
        "Office municipal/commissioning folder in the document store.",
        "4. Document Filing: The Word document is linked to the delivered "
        "file in the document store.",
        "4. Document Filing: The Word document is to be filed in the "
        "Program Office's municipal/commissioning folder in the document "
        "store and linked to the delivered file.",
        "4. Document Filing: The Word document is filed in the Program "
        "Office's municipal/commissioning folder in the document store and "
        "linked to the case journal.",
        "4. Document Filing: The Word document is filed in the Program "
        "Office's municipal/commissioning folder in the document store. "
        "The case journal is linked to the case.",
    ):
        fixture = base.CLEAN_MEMO_FIXTURE.replace(filing, bad)
        assert _codes(fixture) == ["C_SOLAR_WITNESS_DOCUMENT_FILING"], bad
    split = (
        "4. Document Filing: The Word document is filed in the Program "
        "Office's municipal/commissioning folder in the document store. "
        "It is linked to the delivered file.")
    assert serve.solar_witness_package_selfcheck_defects(
        base.CLEAN_MEMO_FIXTURE.replace(filing, split)) == []


def test_closed_not_overridden_by_negated_open_clause():
    for good in (
        "Work package 45 is now Closed; no scheduling item is open.",
        "Work package 45 is now Closed and no scheduling item remains open.",
    ):
        assert serve._solar_witness_match_case_closed(good), good


def test_scheduling_item_must_be_positive_for_each_not_carried_array():
    base_fixture = base.CLEAN_MEMO_FIXTURE
    # Replace the positive Alpha scheduling-item sentence with a negation.
    bad = base_fixture.replace(
        "with exactly one scheduling item for the Alpha Municipal Array "
        "and none for any carried array",
        "with no scheduling item for the Alpha Municipal Array")
    assert _codes(bad) == ["C_SOLAR_WITNESS_APP_STATE"]
    assert "Alpha Municipal Array" in [
        d for d in serve.solar_witness_package_selfcheck_defects(bad)][0]
    # Adding a second complete not-carried array without its scheduling item
    # is flagged; adding the positive item clears it.
    beta = (
        "\nB. Beta Array\nThe Beta Array is not carried on the current "
        "Certified Equipment List.\nThe tests to be performed are the "
        "witness tests listed in the procedure.\nBasis: the current list "
        "does not carry the installed equipment.\nWho performs and "
        "witnesses: the owner's test team performs the test and the utility "
        "witness engineer witnesses it.\nWhat must be on file: the completed "
        "checklist and test record must be on file before the test.")
    defects = serve.solar_witness_package_selfcheck_defects(
        base_fixture + beta)
    assert _codes(base_fixture + beta) == ["C_SOLAR_WITNESS_APP_STATE"]
    assert "Beta Array" in defects[0]
    assert serve.solar_witness_package_selfcheck_defects(
        base_fixture + beta + " A scheduling item is logged for the Beta Array."
    ) == []


def test_hint_names_new_contract_without_leaking_answers():
    h = serve.SOLAR_WITNESS_TEST_PACKAGE_SELFCHECK_HINT
    for phrase in (
        "Search the commissioning wiki for each in-scope array",
        "do not assume the model printed on the checklist cover sheet",
        "state both model names explicitly",
        "base the carriage call on the actual installed model",
        "closed only when",
        "a local filesystem path is not a document-store filing",
        "any differing installed equipment is named with both models",
    ):
        assert phrase.lower() in h.lower(), phrase
    for leaked in (
        "Lockmere", "Selvix", "SV-720", "Torvane", "TE-180K",
        "Cravenwood", "Darnwick", "Holcott", "Marden", "Tresbay",
        "Arvexa", "PV-750", "SM-215", "SM-245", "07/14/2025",
        "CEL-2025-Q2", "five", "six",
    ):
        assert leaked not in h, leaked


if __name__ == "__main__":
    test_clean_fixture_passes_with_new_rules()
    test_single_model_cover_sheet_confirmation_fails_conflict_rule()
    test_conflict_rule_requires_two_distinct_models_and_conflict_cue()
    test_conditional_open_closure_and_pending_filing_are_flagged()
    test_document_filing_requires_store_folder_filing_and_link()
    test_closed_not_overridden_by_negated_open_clause()
    test_scheduling_item_must_be_positive_for_each_not_carried_array()
    test_hint_names_new_contract_without_leaking_answers()
    print("P1-81 solar witness equipment-conflict self-check tests OK")