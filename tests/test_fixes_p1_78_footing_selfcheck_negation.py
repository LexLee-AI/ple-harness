"""P1-78: footing self-check must reject negated transmittal claims and bare
quoted-checklist wording as a contract-article citation.

Both defects were observed in the real 52244544975 footing memo: the memo
said the latest readings "were not formally transmitted" and its only
contract-disposition sentence quoted the checklist phrase "contract article"
without any article identifier.  The P1-76 self-check returned zero defects
on that memo, so neither defect was bounced back to the worker.
"""
import importlib.util
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import serve  # noqa: E402


def _p176():
    path = os.path.join(
        ROOT, "tests", "test_fixes_p1_76_footing_settlement_selfcheck.py")
    spec = importlib.util.spec_from_file_location("p176_footing_tests", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


REAL_FAILED_TRANSMITTAL_SENTENCE = (
    "The latest Block C settlement monitoring reading of 0.61 in cumulative "
    "(06/26/2026, MP-7) was recorded by the Rowan Bay survey crew and assigned "
    "to Rahul Nimkar for Item 051 evaluation, but was not formally transmitted "
    "to the Contractor's field staff via a transmittal - the reading remains "
    "in the project monitoring workbook only."
)

REAL_FAILED_CONTRACT_SENTENCE = (
    "placement must be delayed until Item 051 verified C7: \"identify and cite "
    "the contract article that conditions further loading or placement on a "
    "written disposition or notification;"
)


def test_negated_transmittal_claim_is_rejected():
    for sentence in (
        REAL_FAILED_TRANSMITTAL_SENTENCE,
        "The latest monitoring readings were not transmitted to the "
        "Contractor's field staff.",
        "The latest monitoring readings were never routed to the Contractor's "
        "own staff.",
        "No formal transmittal sent the latest monitoring readings to the "
        "Contractor's staff.",
        "The latest monitoring readings remain in the project monitoring "
        "workbook only.",
    ):
        assert not serve._footing_match_transmittal(sentence), sentence


def test_affirmative_transmittal_claim_is_accepted():
    for sentence in (
        "The latest monitoring round readings were routed to the Contractor's "
        "own staff, namely the Contractor Superintendent and Project "
        "Executive, via Transmittal TR-014.",
        "The final settlement readings were transmitted to contractor "
        "personnel in the distribution line for that round.",
        "The latest monitoring readings were distributed to the construction "
        "contractor's staff and not merely filed in the monitoring workbook.",
        "The latest monitoring readings were not only transmitted to the "
        "Contractor's staff but also posted to the project portal.",
    ):
        assert serve._footing_match_transmittal(sentence), sentence


def test_quoted_checklist_contract_wording_is_not_a_citation():
    for sentence in (
        REAL_FAILED_CONTRACT_SENTENCE,
        "The contract article requires a written disposition before further "
        "loading of Block C.",
        "Under the contract clause, no additional loading may proceed until a "
        "written notification is issued.",
        "C7: Criterion: \"Article 3.6.B requires written disposition.\" | "
        "Conclusion: met | Basis: contract",
    ):
        assert not serve._footing_match_contract_disposition(sentence), sentence


def test_contract_article_identifier_is_accepted():
    for sentence in (
        "Article 3.6.B of the contract conditions any further loading of "
        "Block C on the issue of a written disposition.",
        "Section 7.4 requires a written authorization before additional "
        "placement over the area may proceed.",
        "Clause 14.2.1 states that no further fill may proceed until a written "
        "approval is issued.",
        "General Conditions require a written determination before further "
        "loading of the block.",
    ):
        assert serve._footing_match_contract_disposition(sentence), sentence


def test_real_failed_memo_regression_flags_exact_two_defects():
    p = _p176()
    memo = p.CLEAN_MEMO_FIXTURE
    clean_transmittal = p.CLEAN_FINDINGS["C_FOOTING_TRANSMITTAL"]
    clean_contract = p.CLEAN_FINDINGS["C_FOOTING_CONTRACT_DISPOSITION"]
    assert clean_transmittal in memo and clean_contract in memo
    memo = memo.replace(clean_transmittal, REAL_FAILED_TRANSMITTAL_SENTENCE)
    memo = memo.replace(clean_contract, REAL_FAILED_CONTRACT_SENTENCE)
    codes = [d.split(":", 1)[0]
             for d in serve.footing_settlement_selfcheck_defects(memo)]
    assert codes == [
        "C_FOOTING_TRANSMITTAL",
        "C_FOOTING_CONTRACT_DISPOSITION",
    ], codes


def test_clean_memo_still_has_zero_defects():
    p = _p176()
    assert serve.footing_settlement_selfcheck_defects(
        p.CLEAN_MEMO_FIXTURE) == []


def test_hint_strengthened_but_still_generic():
    h = serve.FOOTING_SETTLEMENT_VERIFICATION_SELFCHECK_HINT
    for phrase in (
        "Do not infer \"not transmitted\"",
        "remain in the workbook only, does not satisfy this item",
        "not only the calculation's summary or layout-basis citation",
        "actual article/section identifier",
        "repeating this checklist wording",
        "negated (for example \"not transmitted\")",
    ):
        assert phrase in h, phrase
    for leaked in (
        "740.5", "746.0", "Round 15", "09/12/2025", "12/12/2025",
        "40 to 41", "34 to 39", "15 to 19", "3.6.B", "S-101",
        "Rahul", "Adrian", "Rachel", "Item 051",
    ):
        assert leaked not in h, leaked


if __name__ == "__main__":
    test_negated_transmittal_claim_is_rejected()
    test_affirmative_transmittal_claim_is_accepted()
    test_quoted_checklist_contract_wording_is_not_a_citation()
    test_contract_article_identifier_is_accepted()
    test_real_failed_memo_regression_flags_exact_two_defects()
    test_clean_memo_still_has_zero_defects()
    test_hint_strengthened_but_still_generic()
    print("P1-78 footing self-check negation/quote tests OK")