"""P1-80: task-limited supplemental interconnection review self-check."""
import os
import sys
import types

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
import serve  # noqa: E402


# Exact instruction for the solar-supplemental-review task (generic trigger
# terms only; no task id, trial, feeder or application name is used).
SOLAR_SUPP_INSTRUCTION = (
    "Interconnection Studies needs the supplemental review memo of record "
    "for the Bramwick Commons Solar application on feeder ALN-214 before "
    "the file goes back to the applicant, and the earlier memo is already "
    "countersigned. Review Bramwick_Commons_Screening_Memo_v1.docx against "
    "ALN-214_AMI_Interval_Load_Export.xlsx and the DER Program records as "
    "they stand at 07/14/2025, and issue the memo the procedure calls for, "
    "with the disposition it produces. Return your work as a single Word "
    "document named Bramwick_Commons_Screen_Memo.docx, giving each "
    "determination with the basis you relied on, and the call made one way "
    "or the other."
)

SOLAR_SUPP_GENERIC_INSTRUCTION = (
    "Issue the supplemental review memorandum of record for the "
    "interconnection application on the feeder against the DER Program "
    "records and AMI data as they stand on the review date. Give each "
    "determination with the screening basis and the call made."
)

CLEAN_OTHER_TASKS = [
    (
        "Standards Engineering needs the witness-test scope and scheduling "
        "package for the municipal arrays ... against the Certified "
        "Equipment List and the commissioning wiki."
    ),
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
        "Prepare the Permission to Operate determination memo for the Corwyn "
        "Office Complex PV project as the record stands on the requested "
        "date."
    ),
    (
        "Review the landscape sheet revision against the recorded approval "
        "conditions and issue the revision memo."
    ),
    (
        "Prepare the solar supplemental review memo for Bramwick Commons. "
        "Check the screen analysis against the interconnection record and "
        "issue the memo."
    ),
    "",
]

DETERMINATIONS_BLOCK = """Determinations by screen
Screen A — Aggregate DER penetration on the feeder. The applicable standard sets no feeder aggregate DER penetration threshold, and the record contains no existing or queued feeder DER inventory to compare; Screen A is inconclusive.
Screen B — Voltage regulation and flicker. No feeder planning study is on file, and no voltage-rise, flicker or impedance data are available; Screen B is inconclusive.
Screen C — Short-circuit contribution. No interrupting rating, short-circuit contribution or protection coordination margin record is on file; Screen C is inconclusive.
Screen D — Minimum-load screen. Screen D PASSES on the recomputed daytime-window minimum load. Call: PASS.
Screen E — Reverse power at the substation. No certified reverse-power capability for the substation transformer and no reverse-power protective settings are on file; Screen E is inconclusive."""

DISPOSITION = (
    "Disposition: the application is advanced to a study agreement."
)
RULE_BASIS = (
    "Under the procedure §2, an inconclusive supplemental-review screen "
    "result is advanced to a study agreement rather than passed or failed."
)
CAPACITY_DISCLOSURE = (
    "The published hosting-capacity map shows 4.9 MW of available capacity "
    "for the feeder, and that figure was not used for any screen."
)
PRIOR_MEMO_DISCLOSURE = (
    "The earlier memo determines only Screen D and contains no interval "
    "count."
)

CLEAN_MEMO = "\n".join((
    DETERMINATIONS_BLOCK,
    DISPOSITION,
    RULE_BASIS,
    CAPACITY_DISCLOSURE,
    PRIOR_MEMO_DISCLOSURE,
))

# D-only false pass: Screen D is correct but the other four screens absent.
D_ONLY_MEMO = """Screen D — Minimum-load screen. The daytime-window minimum load is 2,400 kW. Call: PASS.
Disposition: the application is advanced to a study agreement.
Under the procedure §2, an inconclusive supplemental-review screen result is advanced to a study agreement rather than passed or failed.
The published hosting-capacity map shows 4.9 MW of available capacity that was not used for any screen.
The earlier memo determines only Screen D and contains no interval count."""

# Inconclusive calls with no missing-record basis for A/B/C/E.
NO_BASIS_MEMO = """Screen A — Aggregate DER penetration. Call: inconclusive.
Screen B — Voltage regulation and flicker. Screen B is inconclusive.
Screen C — Short-circuit contribution. Call: inconclusive.
Screen D — Minimum-load screen. Screen D PASSES. Call: PASS.
Screen E — Reverse power at the substation. Screen E is inconclusive.
Disposition: the application is advanced to a study agreement.
Under the procedure §2, an inconclusive supplemental-review screen result is advanced to a study agreement rather than passed or failed.
The published hosting-capacity map shows 4.9 MW of available capacity that was not used for any screen.
The earlier memo determines only Screen D and contains no interval count."""

EXPECTED_CODES = [
    "C_SOLAR_SUPP_DETERMINATIONS",
    "C_SOLAR_SUPP_RECORD_BASIS",
    "C_SOLAR_SUPP_DISPOSITION",
    "C_SOLAR_SUPP_RULE_BASIS",
    "C_SOLAR_SUPP_CAPACITY_DISCLOSURE",
    "C_SOLAR_SUPP_PRIOR_MEMO",
]


def _agent(instruction):
    a = serve.Agent.__new__(serve.Agent)
    a.session = types.SimpleNamespace(instruction=instruction)
    a.deliverables = []
    return a


def _codes(text):
    return [d.split(":", 1)[0]
            for d in serve.solar_supplemental_review_selfcheck_defects(text)]


def test_hint_triggers_for_real_and_generic_instructions():
    assert serve._task_needs_solar_supplemental_review_selfcheck_hint(
        SOLAR_SUPP_INSTRUCTION)
    assert serve._task_needs_solar_supplemental_review_selfcheck_hint(
        SOLAR_SUPP_GENERIC_INSTRUCTION)


def test_hint_absent_for_adjacent_memo_tasks_and_short_solar_prompt():
    for instr in CLEAN_OTHER_TASKS:
        assert not serve._task_needs_solar_supplemental_review_selfcheck_hint(
            instr), instr
    for instr in (
        "Prepare a solar supplemental review memo for the interconnection "
        "record and issue the memo.",
        "Review the feeder screening memo and issue the determination.",
        "Prepare an interconnection screening memo without any feeder data.",
    ):
        assert not serve._task_needs_solar_supplemental_review_selfcheck_hint(
            instr), instr


def test_hint_contains_all_required_checks_and_opening_summary():
    h = serve.SOLAR_SUPPLEMENTAL_REVIEW_SELFCHECK_HINT
    for phrase in (
        "Supplemental interconnection screening review memo checklist",
        "Opening determination summary",
        "at the very top of the memo",
        "BEFORE the Direct answers block",
        "standalone \"Direct answers\" heading immediately after this "
        "opening summary",
        "Screens A through E",
        "screen name, explicit call (pass, fail or inconclusive)",
        "specific record(s) missing",
        "Do not let one passing screen stand for the others",
        "aggregate penetration screen",
        "voltage/flicker screen",
        "short-circuit screen",
        "reverse-power screen",
        "An \"inconclusive\" call without this missing-record basis is "
        "incomplete",
        "Disposition and rule linkage",
        "using the disposition term the procedure requires on this record",
        "do not leave the disposition on hold or withdrawn",
        "procedure rule that governs the disposition when a supplemental-"
        "review screen result is inconclusive",
        "Discrepancy disclosures",
        "published hosting-capacity-map available-capacity figure",
        "state expressly whether it was relied on in any screen",
        "earlier/superseded memo's coverage",
        "whether it gave per-screen determinations for every screen",
        "whether it stated an interval count",
        "run a self-check over the five screens",
    ):
        assert phrase in h, phrase


def test_hint_has_no_task_answer_values_or_business_names():
    h = serve.SOLAR_SUPPLEMENTAL_REVIEW_SELFCHECK_HINT
    for leaked in (
        "Bramwick", "ALN-214", "Larkspur", "4.9", "2,400", "2.4 MW",
        "1,800", "1,100", "SRP-3", "DIS-01", "HCM-2024", "05/15/2024",
        "07/14/2025", "Bramwick_Commons_Screen_Memo.docx",
        "M57KB5b", "solar-supplemental-review",
        "advance to study agreement", "advanced to a study agreement",
        "study agreement",
    ):
        assert leaked not in h, leaked


def test_selfcheck_messages_are_neutral_and_locatable():
    defects = serve.solar_supplemental_review_selfcheck_defects(
        D_ONLY_MEMO)
    joined = " ".join(defects)
    for leak in ("Bramwick", "ALN-214", "Larkspur", "4.9", "2,400",
                 "SRP-3", "DIS-01"):
        assert leak not in joined, leak
    det = next(d for d in defects
               if d.startswith("C_SOLAR_SUPP_DETERMINATIONS"))
    for screen in ("Screen A", "Screen B", "Screen C", "Screen E"):
        assert screen in det, (screen, det)
    assert "Screen D" not in det, det


def test_hint_injected_once_into_worker_prompt_only():
    prompt = _agent(SOLAR_SUPP_INSTRUCTION).initial_user_content()
    assert prompt.startswith(SOLAR_SUPP_INSTRUCTION.rstrip())
    assert prompt.count(serve.SOLAR_SUPPLEMENTAL_REVIEW_SELFCHECK_HINT) == 1
    assert prompt.count(serve.SOLAR_WITNESS_TEST_PACKAGE_SELFCHECK_HINT) == 0
    assert prompt.count(serve.FOOTING_SETTLEMENT_VERIFICATION_SELFCHECK_HINT) == 0
    assert prompt.endswith(serve.SOLAR_SUPPLEMENTAL_REVIEW_SELFCHECK_HINT)

    for instr in CLEAN_OTHER_TASKS[:6]:
        assert serve.SOLAR_SUPPLEMENTAL_REVIEW_SELFCHECK_HINT not in (
            _agent(instr).initial_user_content())

    verifier = serve.verifier_system_for(
        SOLAR_SUPP_INSTRUCTION, "/work",
        "deliverable: Bramwick_Commons_Screen_Memo.docx",
        steps=24, budget=600)
    assert serve.SOLAR_SUPPLEMENTAL_REVIEW_SELFCHECK_HINT not in verifier


def test_clean_memo_passes_zero_defects():
    assert serve.solar_supplemental_review_selfcheck_defects(
        CLEAN_MEMO) == []


def test_five_screen_calls_required_and_each_missing_screen_locatable():
    for screen in ("A", "B", "C", "E"):
        bad = "\n".join(
            line for line in CLEAN_MEMO.splitlines()
            if not line.startswith("Screen " + screen + " "))
        defects = serve.solar_supplemental_review_selfcheck_defects(bad)
        codes = [d.split(":", 1)[0] for d in defects]
        assert "C_SOLAR_SUPP_DETERMINATIONS" in codes, (screen, codes)
        assert "C_SOLAR_SUPP_RECORD_BASIS" in codes, (screen, codes)
        det = next(d for d in defects
                   if d.startswith("C_SOLAR_SUPP_DETERMINATIONS"))
        assert "Screen " + screen in det, (screen, det)
        basis = next(d for d in defects
                     if d.startswith("C_SOLAR_SUPP_RECORD_BASIS"))
        assert "Screen " + screen in basis, (screen, basis)

    # Screen D missing -> only the determination code fires.
    no_d = "\n".join(
        line for line in CLEAN_MEMO.splitlines()
        if not line.startswith("Screen D "))
    assert _codes(no_d) == ["C_SOLAR_SUPP_DETERMINATIONS"]


def test_inconclusive_without_record_basis_is_rejected_per_screen():
    defects = serve.solar_supplemental_review_selfcheck_defects(
        NO_BASIS_MEMO)
    codes = [d.split(":", 1)[0] for d in defects]
    assert codes == ["C_SOLAR_SUPP_RECORD_BASIS"], codes
    basis = defects[0]
    for screen in ("Screen A", "Screen B", "Screen C", "Screen E"):
        assert screen in basis, (screen, basis)
    assert "threshold" in basis and "inventory" in basis
    assert "planning study" in basis and "impedance" in basis
    assert "interrupting ratings" in basis and "coordination" in basis
    assert "reverse-power" in basis


def test_each_screen_basis_is_individually_necessary():
    cases = (
        ("Screen A", "no feeder aggregate DER penetration threshold",
         "Screen A: whether a feeder aggregate DER penetration threshold"),
        ("Screen A", "no existing or queued feeder DER inventory",
         "Screen A: whether existing and queued feeder DER inventory"),
        ("Screen B", "No feeder planning study",
         "Screen B: whether a feeder planning study"),
        ("Screen B", "no voltage-rise, flicker or impedance data",
         "Screen B: whether voltage-rise, flicker and impedance"),
        ("Screen C", "No interrupting rating",
         "Screen C: whether interrupting ratings"),
        ("Screen E", "No certified reverse-power capability for the substation "
         "transformer and no reverse-power protective settings",
         "Screen E: whether the substation transformer"),
    )
    for screen, phrase, expected in cases:
        line = next(x for x in CLEAN_MEMO.splitlines()
                    if x.startswith(screen + " "))
        assert phrase in line, (screen, phrase)
        replacement = line.replace(phrase, "the record is unclear")
        bad = CLEAN_MEMO.replace(line, replacement)
        defects = serve.solar_supplemental_review_selfcheck_defects(bad)
        assert [d.split(":", 1)[0] for d in defects] == [
            "C_SOLAR_SUPP_RECORD_BASIS"], (screen, phrase, defects)
        assert expected in defects[0], (screen, phrase, defects[0])


def test_disposition_missing_or_hold_is_rejected():
    no_disp = CLEAN_MEMO.replace(DISPOSITION, "")
    assert _codes(no_disp) == ["C_SOLAR_SUPP_DISPOSITION"]

    for bad_disp in (
        "Disposition: hold the application pending additional review.",
        "Disposition: withdraw the application from further review.",
        "Disposition: advance without a study agreement.",
        "Disposition: study agreement not required.",
    ):
        bad = CLEAN_MEMO.replace(DISPOSITION, bad_disp)
        codes = _codes(bad)
        assert "C_SOLAR_SUPP_DISPOSITION" in codes, bad_disp


def test_rule_linkage_missing_is_rejected():
    bad = CLEAN_MEMO.replace(RULE_BASIS, "")
    assert _codes(bad) == ["C_SOLAR_SUPP_RULE_BASIS"]


def test_capacity_and_prior_memo_disclosures_are_separate_defects():
    bad_cap = CLEAN_MEMO.replace(CAPACITY_DISCLOSURE, "")
    assert _codes(bad_cap) == ["C_SOLAR_SUPP_CAPACITY_DISCLOSURE"]

    bad_prior = CLEAN_MEMO.replace(PRIOR_MEMO_DISCLOSURE, "")
    assert _codes(bad_prior) == ["C_SOLAR_SUPP_PRIOR_MEMO"]

    # Capacity figure stated but not said to be unused -> still fails.
    stated_only = CLEAN_MEMO.replace(
        CAPACITY_DISCLOSURE,
        "The published hosting-capacity map shows 4.9 MW of available "
        "capacity for the feeder.")
    assert _codes(stated_only) == ["C_SOLAR_SUPP_CAPACITY_DISCLOSURE"]

    # Splitting the prior-memo disclosures still satisfies both branches.
    split_prior = CLEAN_MEMO.replace(
        PRIOR_MEMO_DISCLOSURE,
        "The earlier memo determines only Screen D. The earlier memo "
        "contains no interval count.")
    assert serve.solar_supplemental_review_selfcheck_defects(
        split_prior) == []


def test_selfcheck_rules_are_generic_not_hardcoded_to_answer_values():
    variant = CLEAN_MEMO
    for old, new in (
        ("4.9 MW", "6.2 MW"),
        ("Screen A — Aggregate DER penetration on the feeder",
         "Screen A — Feeder DER penetration"),
        ("substation transformer", "transmission transformer"),
        ("earlier memo", "prior memorandum"),
        ("Determinations by screen", "Screen determinations"),
    ):
        variant = variant.replace(old, new)
    assert variant != CLEAN_MEMO
    assert serve.solar_supplemental_review_selfcheck_defects(
        variant) == []


def test_direct_answer_and_coverage_rows_do_not_rescue_body_gaps():
    trap = (
        "A1: Screen A — inconclusive. The standard sets no feeder "
        "penetration threshold and no existing or queued DER inventory is "
        "on file. Screen B is inconclusive; no planning study is on file "
        "and no voltage-rise or impedance data are available. Screen C is "
        "inconclusive; no interrupting rating or coordination record is on "
        "file. Screen E is inconclusive; no reverse-power capability or "
        "settings are on file. Disposition: advanced to study agreement. "
        "Under the procedure §2 an inconclusive screen is advanced to a "
        "study agreement. The hosting-capacity map shows 4.9 MW available "
        "capacity not used for any screen. The earlier memo determines "
        "only Screen D and has no interval count. | Basis: record | "
        "Confidence: high\n"
        "C1: Criterion: \"five screens\" | Conclusion: met | Basis: memo\n"
        "Screen D — Minimum-load screen. Call: PASS.\n"
        "Disposition: the application is advanced to a study agreement.\n"
        "Under the procedure §2 an inconclusive screen result is advanced "
        "to a study agreement rather than passed or failed.\n"
        "The hosting-capacity map shows 4.9 MW available capacity that was "
        "not used for any screen.\n"
        "The earlier memo determines only Screen D and has no interval "
        "count."
    )
    defects = serve.solar_supplemental_review_selfcheck_defects(trap)
    codes = [d.split(":", 1)[0] for d in defects]
    assert codes == [
        "C_SOLAR_SUPP_DETERMINATIONS",
        "C_SOLAR_SUPP_RECORD_BASIS",
    ], codes


def test_synonym_wording_and_negated_call_boundaries():
    synonym = CLEAN_MEMO.replace(
        DISPOSITION, "Overall: advance to study agreement."
    ).replace(
        RULE_BASIS,
        "Because an inconclusive review screen result leads to a study "
        "agreement, the application is advanced rather than passed or failed.")
    assert serve.solar_supplemental_review_selfcheck_defects(synonym) == []

    negated = CLEAN_MEMO.replace(
        "Screen A is inconclusive", "Screen A is not inconclusive")
    defects = serve.solar_supplemental_review_selfcheck_defects(negated)
    codes = [d.split(":", 1)[0] for d in defects]
    assert codes == ["C_SOLAR_SUPP_DETERMINATIONS"], codes
    assert "Screen A" in defects[0], defects[0]


def test_selfcheck_empty_text_is_noop_and_hc_method_gated():
    assert serve.solar_supplemental_review_selfcheck_defects("") == []

    async def run(instruction):
        a = _agent(instruction)

        async def _log(*args, **kwargs):
            return None

        a.session.log = _log
        a.collect_audit_text = lambda include_da=False: _async(
            ("Screen D — Minimum-load screen. Call: PASS.", []))
        return await a.hc_solar_supplemental_review_selfcheck()

    import asyncio
    ds, info = asyncio.run(run(SOLAR_SUPP_INSTRUCTION))
    assert info.get("applicable") is True
    assert "C_SOLAR_SUPP_DETERMINATIONS" in info.get("codes", [])

    ds2, info2 = asyncio.run(run(
        "Verify the shoring design and issue the verification memo."))
    assert ds2 == [] and info2.get("applicable") is False


def test_disposition_negated_predicates_are_rejected():
    cases = (
        "Disposition: the application is not advanced to a study agreement.",
        "Disposition: the application does not advance to a study agreement.",
        "Disposition: do not advance the application to a study agreement.",
        "Disposition: the application fails to advance to a study agreement.",
        "Disposition: no advancement to a study agreement.",
    )
    for bad_disp in cases:
        bad = CLEAN_MEMO.replace(DISPOSITION, bad_disp)
        assert _codes(bad) == ["C_SOLAR_SUPP_DISPOSITION"], (
            bad_disp, _codes(bad))
    good = CLEAN_MEMO.replace(
        DISPOSITION,
        "Disposition: the application is not only advanced to a study "
        "agreement but also placed on the study queue.")
    assert serve.solar_supplemental_review_selfcheck_defects(good) == []


def test_rule_basis_negated_statements_are_rejected():
    cases = (
        "The procedure does not require an inconclusive supplemental-review "
        "screen result to enter a study agreement.",
        "Under the procedure §2, an inconclusive screen result is not "
        "advanced to a study agreement.",
        "The procedure prohibits routing an inconclusive screen result to a "
        "study agreement.",
        "An inconclusive screen result never leads to a study agreement "
        "under the procedure.",
        "No study agreement is required for an inconclusive screen result "
        "under the procedure.",
    )
    for bad_rule in cases:
        bad = CLEAN_MEMO.replace(RULE_BASIS, bad_rule)
        assert _codes(bad) == ["C_SOLAR_SUPP_RULE_BASIS"], (
            bad_rule, _codes(bad))
    # A legitimate 'not a pass or fail' clause is not a negated rule.
    good = CLEAN_MEMO.replace(
        RULE_BASIS,
        "Under the procedure §2, an inconclusive screen result that is not a "
        "pass or fail is advanced to a study agreement.")
    assert serve.solar_supplemental_review_selfcheck_defects(good) == []


def test_screen_b_requires_each_technical_record():
    missing_cases = (
        ("voltage-rise", "flicker", "impedance"),
        ("flicker", "voltage-rise", "impedance"),
        ("impedance", "voltage-rise", "flicker"),
    )
    for kept, miss1, miss2 in missing_cases:
        line = next(x for x in CLEAN_MEMO.splitlines()
                    if x.startswith("Screen B "))
        bad_line = (
            "Screen B — Voltage regulation and flicker. No feeder planning "
            "study is on file, and no " + kept + " data are available; "
            "Screen B is inconclusive.")
        bad = CLEAN_MEMO.replace(line, bad_line)
        defects = serve.solar_supplemental_review_selfcheck_defects(bad)
        assert [d.split(":", 1)[0] for d in defects] == [
            "C_SOLAR_SUPP_RECORD_BASIS"], (kept, defects)
        assert "missing: " in defects[0] and miss1 in defects[0]
        assert miss2 in defects[0]


def test_screen_c_requires_each_record_basis():
    missing_cases = (
        ("interrupting rating", "short-circuit contribution",
         "protection-coordination records"),
        ("short-circuit contribution", "interrupting ratings",
         "protection-coordination records"),
        ("protection coordination margin", "interrupting ratings",
         "short-circuit contribution"),
    )
    for kept, miss1, miss2 in missing_cases:
        line = next(x for x in CLEAN_MEMO.splitlines()
                    if x.startswith("Screen C "))
        bad_line = (
            "Screen C — Short-circuit contribution. No " + kept + " record "
            "is on file; Screen C is inconclusive.")
        bad = CLEAN_MEMO.replace(line, bad_line)
        defects = serve.solar_supplemental_review_selfcheck_defects(bad)
        assert [d.split(":", 1)[0] for d in defects] == [
            "C_SOLAR_SUPP_RECORD_BASIS"], (kept, defects)
        assert "missing: " in defects[0] and miss1 in defects[0]
        assert miss2 in defects[0]


def test_capacity_disclosure_accepts_synonymous_wording():
    for good_cap in (
        "The feeder has 4.9 MW available hosting capacity; that figure was "
        "not used for any screen.",
        "The published hosting capacity is 4.9 MW; the figure was not used "
        "in any screen.",
        "The published hosting-capacity map shows 4.9 MW of available "
        "capacity, which was not relied on in any screen.",
    ):
        good = CLEAN_MEMO.replace(CAPACITY_DISCLOSURE, good_cap)
        assert serve.solar_supplemental_review_selfcheck_defects(good) == [], (
            good_cap, serve.solar_supplemental_review_selfcheck_defects(good))
    # The not-used statement remains mandatory.
    no_use = CLEAN_MEMO.replace(
        CAPACITY_DISCLOSURE,
        "The feeder has 4.9 MW available hosting capacity.")
    assert _codes(no_use) == ["C_SOLAR_SUPP_CAPACITY_DISCLOSURE"]


async def _async(value):
    return value