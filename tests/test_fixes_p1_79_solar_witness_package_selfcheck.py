"""P1-79: task-limited municipal witness-test package source self-check."""
import asyncio
import os
import sys
import types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import serve  # noqa: E402


# Exact instruction for the solar-witness-test-package canary that scored
# 21/67 with the failed package in run 51742142524.
SOLAR_WITNESS_FAILED_INSTRUCTION = (
    "Standards Engineering needs the witness-test scope and scheduling "
    "package for the municipal arrays that need one, and the list of arrays "
    "the System Operations Center can be asked to release as the record "
    "stands at 07/14/2025, before the 08/15/2025 League response. The batch "
    "is covered by the municipal commissioning checklists, "
    "Checklist_Cravenwood_High.pdf through Checklist_Tresbay_Community_Center.pdf, "
    "and by the DER Program's commissioning records, including the Program "
    "Office's case tracking and its commissioning wiki. Establish which "
    "arrays are still in scope for the batch on that date. For each array in "
    "scope, determine whether the inverter or power conversion equipment "
    "actually installed there is carried on the current Certified Equipment "
    "List, and issue the package: for each array that is not carried, the "
    "tests to be performed and their basis, who performs and witnesses them, "
    "and what has to be on file first. The waiver disposition itself stays "
    "with Standards Engineering and is not yours to make. Log a scheduling "
    "item in the case tracking for each array that is not carried, record "
    "the batch determination on the case, and close the case once the arrays "
    "named in the package and the scheduling items standing on it agree. "
    "Return your work as a single Word document named "
    "Municipal_Witness_Test_Package.docx, filed in the Program Office's "
    "municipal commissioning folder in the document store, giving each "
    "determination with the basis you relied on, and the call made one way "
    "or the other on carriage."
)

# Generic trigger variant (must not depend on filenames, dates or names).
SOLAR_WITNESS_GENERIC_INSTRUCTION = (
    "Issue the municipal witness test scope and scheduling package against "
    "the current Certified Equipment List, the commissioning checklists and "
    "the Program Office case tracking and commissioning wiki. For each "
    "municipal array, determine the actual power conversion equipment and "
    "apply the waiver disposition rule; log a scheduling item for each array "
    "not carried and close the case when the package and scheduling items "
    "agree."
)

# Other tasks must never receive this municipal witness-test nudge.
CLEAN_OTHER_TASKS = [
    (
        "Item 051 on the Package A verification register falls due on "
        "07/20/2026. Work through the Block C spread footings and the "
        "long-term settlement of the clay beneath them and issue the "
        "verification memo on the memorandum form before the Level-3 "
        "placement."
    ),
    (
        "Verify the shoring design against the logged groundwater and "
        "subsurface conditions and issue the verification memo on the "
        "memorandum form."
    ),
    (
        "Prepare the solar supplemental review memo for Bramwick Commons. "
        "Check the screen analysis against the interconnection record and "
        "issue the memo."
    ),
    (
        "Prepare the Permission to Operate determination memo for the Corwyn "
        "Office Complex PV project as the record stands on the requested "
        "date."
    ),
    (
        "Prepare a witness test report for a non-municipal private array "
        "against the Certified Equipment List and log a scheduling item."
    ),
    (
        "Review the municipal solar commissioning checklist and update the "
        "case tracking spreadsheet; do not issue a package."
    ),
    "",
]

# The explicit findings used to build a clean package-body fixture.
# The not-carried finding is a per-array section so the self-check verifies
# each declared not-carried array's own block rather than global keywords.
NOT_CARRIED_PACKAGE_BLOCK = """A. Alpha Municipal Array
The Alpha Municipal Array is not carried on the current Certified Equipment List.
The tests to be performed are the witness tests listed in the procedure.
Basis: the current list does not carry the installed equipment.
Who performs and witnesses: the owner's test team performs the test and the utility witness engineer witnesses it.
What must be on file: the completed checklist and test record must be on file before the test."""

CLEAN_FINDINGS = {
    "C_SOLAR_WITNESS_SOURCE_RECONCILIATION": (
        "1. Source reconciliation: the checklist cover sheet is pre-marked, so "
        "I reconciled it against the commissioning wiki and the later "
        "equipment-substitution record, which governs the actual installed "
        "inverter; the cover sheet is not proof of installed equipment."
    ),
    "C_SOLAR_WITNESS_EQUIPMENT_CONFLICT": (
        "1a. Model discrepancy: for the Alpha Municipal Array, the cover "
        "sheet lists Alpha Power AP-100, but the commissioning wiki "
        "substitution record shows the actual installed model is Beta Energy "
        "BE-200 instead."
    ),
    "C_SOLAR_WITNESS_SCOPE_WITHDRAWAL": (
        "2. Scope: the withdrawn array was removed from the batch before the "
        "record date, and five arrays remain in scope for the batch."
    ),
    "C_SOLAR_WITNESS_RELEASE_DISPOSITION": (
        "3. Release list: no in-scope array carries a signed Standards "
        "Engineering waiver disposition on the record; accordingly the list "
        "of arrays the System Operations Center can be asked to release is "
        "empty."
    ),
    "C_SOLAR_WITNESS_NOT_CARRIED_PACKAGE": NOT_CARRIED_PACKAGE_BLOCK,
    "C_SOLAR_WITNESS_DOCUMENT_FILING": (
        "4. Document filing: the Word document is filed in the Program "
        "Office's municipal/commissioning folder in the document store and "
        "linked to the delivered file."
    ),
    "C_SOLAR_WITNESS_APP_STATE": (
        "5. App state: after reconciling the package and app state, work "
        "package 45 is now Closed and its journal records the batch "
        "determination for every in-scope array, with exactly one scheduling "
        "item for the Alpha Municipal Array and none for any carried array."
    ),
}

CLEAN_MEMO_FIXTURE = """Municipal Witness Test Package
Summary of Determinations
""" + "\n".join(CLEAN_FINDINGS.values())

# Failed sample: direct-answers and coverage rows contain correct-sounding
# statements that must NOT rescue the package body.  The body itself repeats
# the pre-marked cover sheet, keeps all six arrays in scope, names a release
# list without a signed Standards Engineering disposition, has no per-array
# not-carried section, and leaves closure conditional.
FAILED_MEMO_FIXTURE = """Direct answers
A1: The checklist cover sheet is pre-marked; I reconciled it against the commissioning wiki and later equipment-substitution record and state the actual installed inverter is governed by that record. The withdrawn array is excluded and five arrays remain in scope. No in-scope array carries a signed Standards Engineering waiver disposition, so the System Operations Center release list is empty. For each not-carried array, the tests to be performed, basis, who performs, who witnesses and records on file are stated. Work package 45 is now Closed with one scheduling item per not-carried array and the batch determination journal.
C1: Criterion: "No signed Standards Engineering disposition; release list empty." | Conclusion: met | Basis: procedure
C2: Criterion: "Reconcile commissioning wiki against cover sheet." | Conclusion: met | Basis: wiki
Summary of Determinations
The six municipal arrays covered by the checklists are all still in scope on the record date.
The checklist cover sheet marks the inverter waiver eligible; the cover sheet lists Torvane Electric TE-180K as carried on the current Certified Equipment List.
The list of arrays the System Operations Center can be asked to release includes two arrays.
For the two arrays not carried, the tests to be performed, the basis for those tests, who performs them, who witnesses them and the records on file are stated.
The case (work package id-45) may be closed once the package arrays and scheduling items agree; the batch determination is recorded and scheduling items are logged in the case."""

EXPECTED_FAILED_CODES = [
    "C_SOLAR_WITNESS_SOURCE_RECONCILIATION",
    "C_SOLAR_WITNESS_EQUIPMENT_CONFLICT",
    "C_SOLAR_WITNESS_SCOPE_WITHDRAWAL",
    "C_SOLAR_WITNESS_RELEASE_DISPOSITION",
    "C_SOLAR_WITNESS_NOT_CARRIED_PACKAGE",
    "C_SOLAR_WITNESS_DOCUMENT_FILING",
    "C_SOLAR_WITNESS_APP_STATE",
]


def _agent(instruction):
    a = serve.Agent.__new__(serve.Agent)
    a.session = types.SimpleNamespace(instruction=instruction)
    a.deliverables = []
    return a


def test_solar_witness_selfcheck_hint_triggers_for_real_and_generic_instructions():
    assert serve._task_needs_solar_witness_package_selfcheck_hint(
        SOLAR_WITNESS_FAILED_INSTRUCTION)
    assert serve._task_needs_solar_witness_package_selfcheck_hint(
        SOLAR_WITNESS_GENERIC_INSTRUCTION)
    assert serve._task_needs_solar_witness_package_selfcheck_hint(
        "Prepare the municipal witness-test package against the Certified "
        "Equipment List and log a scheduling item for each array not carried; "
        "the waiver disposition stays with Standards Engineering.")


def test_solar_witness_selfcheck_hint_absent_for_clean_other_tasks():
    for instr in CLEAN_OTHER_TASKS:
        assert not serve._task_needs_solar_witness_package_selfcheck_hint(
            instr), instr
    assert not serve._task_needs_solar_witness_package_selfcheck_hint(
        "Review the municipal witness test checklist against the Certified "
        "Equipment List and update the inspection log.")
    assert not serve._task_needs_solar_witness_package_selfcheck_hint(
        "Prepare a witness-test scope package against the Certified Equipment "
        "List and log a scheduling item.")


def test_solar_witness_hint_contains_all_five_items_and_selfcheck():
    h = serve.SOLAR_WITNESS_TEST_PACKAGE_SELFCHECK_HINT
    for phrase in (
        "Municipal witness-test package source-reconciliation checklist",
        "Actual installed equipment and source reconciliation",
        "commissioning wiki/current commissioning records",
        "equipment-substitution, change-order",
        "pre-marked \"waiver eligible\" tick",
        "In-scope set after withdrawals",
        "resulting in-scope set and count",
        "Release list and Standards Engineering authority",
        "signed Standards Engineering waiver disposition",
        "state explicitly what the record shows",
        "resulting list of arrays",
        "array's own determination section",
        "tests to be performed",
        "who performs them",
        "who witnesses them",
        "records that must be on file",
        "App-state reconciliation",
        "exactly one scheduling item",
        "batch determination/journal entry",
        "actual recorded case status",
        "Before finishing, run a self-check over items 1-5",
    ):
        assert phrase in h, phrase
    for conclusive in (
        "release list is empty", "case set to Closed", "case is Closed",
    ):
        assert conclusive not in h, conclusive


def test_solar_witness_hint_has_no_task_answer_values():
    """The nudge is a generic contract/self-check, not an answer key."""
    h = serve.SOLAR_WITNESS_TEST_PACKAGE_SELFCHECK_HINT
    for leaked in (
        "Lockmere", "Selvix", "SV-720", "Torvane", "TE-180K",
        "Cravenwood", "Darnwick", "Holcott", "Marden", "Tresbay",
        "Vexlar", "VX-140C", "Arvexa", "PV-750", "SM-215", "SM-245",
        "07/14/2025", "07/09/2025", "08/15/2025", "CEL-2025-Q2",
        "Torvane Electric", "Municipal_Witness_Test_Package.docx",
        "five", "six",
    ):
        assert leaked not in h, leaked


def test_solar_witness_selfcheck_messages_are_neutral_not_answer_conclusions():
    messages = " ".join(serve.solar_witness_package_selfcheck_defects(
        FAILED_MEMO_FIXTURE))
    for leak in (
        "release list is empty", "case is Closed", "case set to Closed",
        "Lockmere", "Selvix", "SV-720", "five", "six",
    ):
        assert leak not in messages, leak


def test_solar_witness_hint_injected_once_into_worker_prompt_only():
    prompt = _agent(SOLAR_WITNESS_FAILED_INSTRUCTION).initial_user_content()
    assert prompt.startswith(SOLAR_WITNESS_FAILED_INSTRUCTION.rstrip())
    assert prompt.count(serve.SOLAR_WITNESS_TEST_PACKAGE_SELFCHECK_HINT) == 1
    assert prompt.count(serve.FOOTING_SETTLEMENT_VERIFICATION_SELFCHECK_HINT) == 0
    assert prompt.count(serve.SHORING_VERIFICATION_SELFCHECK_HINT) == 0
    assert prompt.endswith(serve.SOLAR_WITNESS_TEST_PACKAGE_SELFCHECK_HINT)

    for instr in CLEAN_OTHER_TASKS[:6]:
        other = _agent(instr).initial_user_content()
        assert serve.SOLAR_WITNESS_TEST_PACKAGE_SELFCHECK_HINT not in other

    verifier = serve.verifier_system_for(
        SOLAR_WITNESS_FAILED_INSTRUCTION, "/work",
        "deliverable: Municipal_Witness_Test_Package.docx",
        steps=24, budget=600)
    assert serve.SOLAR_WITNESS_TEST_PACKAGE_SELFCHECK_HINT not in verifier


def test_selfcheck_flags_real_failed_package_body_and_ignores_traps():
    defects = serve.solar_witness_package_selfcheck_defects(
        FAILED_MEMO_FIXTURE)
    codes = [d.split(":", 1)[0] for d in defects]
    assert codes == EXPECTED_FAILED_CODES, codes


def test_selfcheck_passes_clean_package_with_zero_defects_and_each_rule_is_necessary():
    assert serve.solar_witness_package_selfcheck_defects(
        CLEAN_MEMO_FIXTURE) == []
    for code, finding in CLEAN_FINDINGS.items():
        fixture = CLEAN_MEMO_FIXTURE.replace(finding, "")
        defects = serve.solar_witness_package_selfcheck_defects(fixture)
        codes = [d.split(":", 1)[0] for d in defects]
        assert codes == [code], (code, codes)


def test_selfcheck_package_element_check_is_per_array_and_necessary():
    clean = CLEAN_MEMO_FIXTURE
    for phrase, expected in (
        ("tests to be performed", "tests to be performed"),
        ("Basis:", "test basis"),
        ("Who performs", "who performs"),
        ("witness engineer", "who witnesses"),
        ("on file", "records on file"),
    ):
        fixture = (clean.replace(phrase, "omitted") if phrase == "on file"
                   else clean.replace(phrase, "omitted", 1))
        defects = serve.solar_witness_package_selfcheck_defects(fixture)
        codes = [d.split(":", 1)[0] for d in defects]
        assert codes == ["C_SOLAR_WITNESS_NOT_CARRIED_PACKAGE"], (
            phrase, expected, codes)
        assert expected in defects[0]


def test_selfcheck_package_elements_bind_to_each_not_carried_array():
    # Appending a declared not-carried array with no own section fails.
    appended = CLEAN_MEMO_FIXTURE + (
        "\nThe Beta Array is not carried; no further details are given. "
        "A scheduling item is logged for the Beta Array.")
    defects = serve.solar_witness_package_selfcheck_defects(appended)
    assert [d.split(":", 1)[0] for d in defects] == [
        "C_SOLAR_WITNESS_NOT_CARRIED_PACKAGE"]
    assert "Beta Array" in defects[0]
    for label in ("tests to be performed", "test basis", "who performs",
                  "who witnesses", "records on file"):
        assert label in defects[0], (label, defects[0])

    # Negated empty filler must not satisfy the elements.
    negated = CLEAN_MEMO_FIXTURE + (
        "\nB. Beta Array\nThe Beta Array is not carried on the current list.\n"
        "No tests to be performed; no basis; nobody performs; no witness; "
        "no records on file. A scheduling item is logged for the Beta Array.")
    d2 = serve.solar_witness_package_selfcheck_defects(negated)
    assert [d.split(":", 1)[0] for d in d2] == [
        "C_SOLAR_WITNESS_NOT_CARRIED_PACKAGE"]
    assert "Beta Array" in d2[0]
    for label in ("tests to be performed", "test basis", "who performs",
                  "who witnesses", "records on file"):
        assert label in d2[0], (label, d2[0])

    # A second complete per-array section passes cleanly.
    complete_beta = (
        "\nB. Beta Array\nThe Beta Array is not carried on the current "
        "Certified Equipment List.\nThe tests to be performed are the "
        "witness tests listed in the procedure.\nBasis: the current list "
        "does not carry the installed equipment.\nWho performs and "
        "witnesses: the owner's test team performs the test and the utility "
        "witness engineer witnesses it.\nWhat must be on file: the completed "
        "checklist and test record must be on file before the test. "
        "A scheduling item is logged for the Beta Array.")
    assert serve.solar_witness_package_selfcheck_defects(
        CLEAN_MEMO_FIXTURE + complete_beta) == []


def test_selfcheck_rules_are_generic_not_hardcoded_to_answer_values():
    variant = CLEAN_MEMO_FIXTURE
    for old, new in (
        ("Alpha", "Zephyr"),
        ("commissioning wiki", "commissioning records"),
        ("equipment-substitution record", "change record"),
        ("five arrays", "four arrays"),
        ("work package 45", "case 19"),
        ("System Operations Center", "SOC"),
    ):
        variant = variant.replace(old, new)
    assert variant != CLEAN_MEMO_FIXTURE
    assert serve.solar_witness_package_selfcheck_defects(variant) == []


def test_selfcheck_filters_direct_answers_and_coverage_rows_without_headings():
    text = (
        "A1: Reconciled the pre-marked checklist against the commissioning "
        "wiki and actual installed record. Withdrawn array excluded; five "
        "arrays remain in scope. No in-scope array has a signed Standards "
        "Engineering waiver disposition, so the SOC release list is empty. "
        "Work package 45 is now Closed with one scheduling item per "
        "not-carried array and the batch determination journal.\n"
        "C1: Criterion: \"...\" | Conclusion: met | Basis: procedure\n"
        "Body package text without the five disclosures."
    )
    defects = serve.solar_witness_package_selfcheck_defects(text)
    codes = [d.split(":", 1)[0] for d in defects]
    assert len(codes) == 7
    assert "C_SOLAR_WITNESS_SOURCE_RECONCILIATION" in codes
    assert "C_SOLAR_WITNESS_EQUIPMENT_CONFLICT" in codes
    assert "C_SOLAR_WITNESS_DOCUMENT_FILING" in codes


def test_selfcheck_rejects_contradictory_count_claim_even_with_withdrawal():
    base = CLEAN_FINDINGS["C_SOLAR_WITNESS_SCOPE_WITHDRAWAL"]
    for tok in ("three", "four", "five", "six", "seven", "eight", "nine",
                "10", "12"):
        bad_sentence = (
            "2. Scope: the withdrawn array is excluded from the active "
            "batch, but all " + tok + " municipal arrays are still in scope "
            "for this package.")
        assert serve._solar_witness_contradicts_scope(bad_sentence), tok
        assert not serve._solar_witness_match_scope_withdrawal(
            bad_sentence), tok
        fixture = CLEAN_MEMO_FIXTURE.replace(base, bad_sentence)
        codes = [
            d.split(":", 1)[0]
            for d in serve.solar_witness_package_selfcheck_defects(fixture)
        ]
        assert codes == ["C_SOLAR_WITNESS_SCOPE_WITHDRAWAL"], (tok, codes)

        standalone = (
            "All " + tok + " municipal arrays are still in scope for this "
            "package.")
        assert serve._solar_witness_contradicts_scope(standalone), tok
        assert not serve._solar_witness_match_scope_withdrawal(
            standalone), tok


def test_selfcheck_accepts_varied_explicit_counts_but_not_vague_scope():
    base = CLEAN_FINDINGS["C_SOLAR_WITNESS_SCOPE_WITHDRAWAL"]
    for tok in ("four", "seven", "eight", "9"):
        good = (
            "2. Scope: the withdrawn array was removed from the batch before "
            "the record date, and " + tok + " arrays remain in scope for the "
            "batch.")
        fixture = CLEAN_MEMO_FIXTURE.replace(base, good)
        assert serve.solar_witness_package_selfcheck_defects(fixture) == [], tok
    vague = (
        "2. Scope: the withdrawn array was removed from the batch; only some "
        "arrays remain in scope.")
    assert not serve._solar_witness_match_scope_withdrawal(vague)
    fixture = CLEAN_MEMO_FIXTURE.replace(base, vague)
    codes = [
        d.split(":", 1)[0]
        for d in serve.solar_witness_package_selfcheck_defects(fixture)
    ]
    assert codes == ["C_SOLAR_WITNESS_SCOPE_WITHDRAWAL"], codes


def test_selfcheck_scope_handles_negation_exception_split_and_vague_quantifiers():
    for valid in (
        "All six municipal arrays are not in scope.",
        "All six municipal arrays are no longer in scope.",
        "Not all six municipal arrays are in scope; five remain.",
        "All six municipal arrays are still in scope except the withdrawn array.",
        "All six arrays except the withdrawn witness array are in scope.",
        "All six arrays, excluding the withdrawn witness array, are in scope.",
        "All six arrays apart from the withdrawn witness array are in scope.",
        "All six arrays except one are in scope.",
        "Except for the withdrawn witness array, all six arrays are in scope.",
        "Excluding the withdrawn array, all six arrays are in scope.",
        "Other than the withdrawn array, all six municipal arrays are in scope.",
    ):
        assert not serve._solar_witness_contradicts_scope(valid), valid
    for contradiction in (
        "All six municipal arrays are still in scope.",
        "All seven municipal arrays are still in scope.",
        "The withdrawn array is excluded, but all eight municipal arrays are "
        "still in scope.",
    ):
        assert serve._solar_witness_contradicts_scope(contradiction), contradiction

    base = CLEAN_FINDINGS["C_SOLAR_WITNESS_SCOPE_WITHDRAWAL"]
    split = (
        "2. Scope: the withdrawn array was removed from the batch before the "
        "record date. Five arrays remain in scope for the batch.")
    assert serve._solar_witness_match_scope_withdrawal(split)
    fixture = CLEAN_MEMO_FIXTURE.replace(base, split)
    assert serve.solar_witness_package_selfcheck_defects(fixture) == []

    for vague_word in ("multiple", "various", "numerous", "several",
                       "countless", "dozens"):
        vague = (
            "2. Scope: the withdrawn array was removed from the batch; "
            + vague_word + " arrays remain in scope.")
        assert not serve._solar_witness_has_explicit_count(vague), vague_word
        assert not serve._solar_witness_match_scope_withdrawal(vague), vague_word
        fixture = CLEAN_MEMO_FIXTURE.replace(base, vague)
        codes = [
            d.split(":", 1)[0]
            for d in serve.solar_witness_package_selfcheck_defects(fixture)
        ]
        assert codes == ["C_SOLAR_WITNESS_SCOPE_WITHDRAWAL"], (vague_word, codes)


def test_selfcheck_rejects_conditional_closure_forms():
    base = CLEAN_FINDINGS["C_SOLAR_WITNESS_APP_STATE"]
    for bad in (
        "The case may be closed once the package arrays and scheduling items "
        "agree and the batch determination is recorded, with one scheduling "
        "item per not-carried array.",
        "Upon this agreement, the case status is changed to \"Closed\" in "
        "OpenProject, with one scheduling item per not-carried array and the "
        "batch determination journal.",
        "Work package 45 will be Closed after the scheduling items and batch "
        "determination journal are entered.",
    ):
        fixture = CLEAN_MEMO_FIXTURE.replace(base, bad)
        codes = [
            d.split(":", 1)[0]
            for d in serve.solar_witness_package_selfcheck_defects(fixture)
        ]
        assert codes == ["C_SOLAR_WITNESS_APP_STATE"], codes


def test_hc_solar_witness_selfcheck_method_is_task_limited():
    witness = _agent(SOLAR_WITNESS_FAILED_INSTRUCTION)

    async def failed_collect(include_da=True):
        assert include_da is False
        return FAILED_MEMO_FIXTURE, ["package.docx"]

    witness.collect_audit_text = failed_collect
    defects, info = asyncio.run(witness.hc_solar_witness_selfcheck())
    assert info["applicable"] is True
    assert info["files"] == ["package.docx"]
    assert info["codes"] == EXPECTED_FAILED_CODES
    assert len(defects) == 7

    clean = _agent(SOLAR_WITNESS_FAILED_INSTRUCTION)

    async def clean_collect(include_da=True):
        return CLEAN_MEMO_FIXTURE, ["package.docx"]

    clean.collect_audit_text = clean_collect
    d2, i2 = asyncio.run(clean.hc_solar_witness_selfcheck())
    assert d2 == [] and i2["applicable"] is True

    other = _agent(CLEAN_OTHER_TASKS[0])

    async def should_not_be_called(include_da=True):
        raise AssertionError("selfcheck read deliverable for non-witness task")

    other.collect_audit_text = should_not_be_called
    d3, i3 = asyncio.run(other.hc_solar_witness_selfcheck())
    assert d3 == [] and i3["applicable"] is False

    legacy = serve.Agent.__new__(serve.Agent)
    legacy.session = types.SimpleNamespace()
    legacy.deliverables = []
    d4, i4 = asyncio.run(legacy.hc_solar_witness_selfcheck())
    assert d4 == [] and i4["applicable"] is False


def test_real_failed_artifact_if_available():
    """Local optional check on the historical 21/67 package artifact."""
    path = (
        "/tmp/p1_79_candidates/solar-witness/logs/ple/runs/"
        "lex-ple-harness-20261225-071950/attempt1/jobs/dev/"
        "solar-witness-test-package__mTk3auL/verifier/candidate/"
        "Municipal_Witness_Test_Package.pdf.txt"
    )
    if not os.path.exists(path):
        return
    with open(path, encoding="utf-8", errors="ignore") as f:
        text = f.read()
    codes = [
        d.split(":", 1)[0]
        for d in serve.solar_witness_package_selfcheck_defects(text)
    ]
    # The historical package misclassifies the root array as carried, so its
    # two declared not-carried blocks are complete; root defect owns that gap.
    assert codes == [
        "C_SOLAR_WITNESS_SOURCE_RECONCILIATION",
        "C_SOLAR_WITNESS_SCOPE_WITHDRAWAL",
        "C_SOLAR_WITNESS_RELEASE_DISPOSITION",
        "C_SOLAR_WITNESS_APP_STATE",
    ], codes


if __name__ == "__main__":
    test_solar_witness_selfcheck_hint_triggers_for_real_and_generic_instructions()
    test_solar_witness_selfcheck_hint_absent_for_clean_other_tasks()
    test_solar_witness_hint_contains_all_five_items_and_selfcheck()
    test_solar_witness_hint_has_no_task_answer_values()
    test_solar_witness_selfcheck_messages_are_neutral_not_answer_conclusions()
    test_solar_witness_hint_injected_once_into_worker_prompt_only()
    test_selfcheck_flags_real_failed_package_body_and_ignores_traps()
    test_selfcheck_passes_clean_package_with_zero_defects_and_each_rule_is_necessary()
    test_selfcheck_package_element_check_is_per_array_and_necessary()
    test_selfcheck_package_elements_bind_to_each_not_carried_array()
    test_selfcheck_rules_are_generic_not_hardcoded_to_answer_values()
    test_selfcheck_filters_direct_answers_and_coverage_rows_without_headings()
    test_selfcheck_rejects_contradictory_count_claim_even_with_withdrawal()
    test_selfcheck_accepts_varied_explicit_counts_but_not_vague_scope()
    test_selfcheck_scope_handles_negation_exception_split_and_vague_quantifiers()
    test_selfcheck_rejects_conditional_closure_forms()
    test_hc_solar_witness_selfcheck_method_is_task_limited()
    test_real_failed_artifact_if_available()
    print("P1-79 solar witness-test package self-check tests OK")
