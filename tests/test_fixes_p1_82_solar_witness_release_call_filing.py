"""P1-82: tighten solar-witness self-check for the current SOC release list,
single unambiguous carriage call per array, wiki-page-list truncation and
case/journal/document-store reconciliation."""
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


def test_clean_fixture_still_passes():
    assert serve.solar_witness_package_selfcheck_defects(
        base.CLEAN_MEMO_FIXTURE) == []


def test_release_list_must_state_current_empty_list_not_conditional():
    release = base.CLEAN_FINDINGS["C_SOLAR_WITNESS_RELEASE_DISPOSITION"]
    # P1-81-like failure: no explicit current empty list, instead a
    # conditional releasable bucket for arrays awaiting a future signature.
    bad = (
        "3. Release list: no in-scope array has a signed Standards Engineering "
        "waiver disposition. The System Operations Center can be asked to "
        "release the Alpha Municipal Array once it bears a signed Standards "
        "Engineering waiver disposition."
    )
    fixture = base.CLEAN_MEMO_FIXTURE.replace(release, bad)
    assert _codes(fixture) == ["C_SOLAR_WITNESS_RELEASE_DISPOSITION"]
    # Even if an empty-list sentence is present, a separate conditional
    # releasable statement contradicts it and must be flagged.
    extra = (
        " Arrays that are carried on the current list and for which a waiver "
        "may be granted (subject to Standards Engineering disposition) include "
        "the Alpha Municipal Array."
    )
    fixture = base.CLEAN_MEMO_FIXTURE.replace(
        release, release + extra)
    assert _codes(fixture) == ["C_SOLAR_WITNESS_RELEASE_DISPOSITION"]
    # A negative statement ("no arrays may be released ... until ...") is not
    # a conditional releasable claim and must remain clean.
    clean = (
        "3. Release list: no in-scope array carries a signed Standards "
        "Engineering waiver disposition; the System Operations Center release "
        "list is empty and no arrays may be released by the System Operations "
        "Center until signed waiver dispositions are obtained."
    )
    assert serve.solar_witness_package_selfcheck_defects(
        base.CLEAN_MEMO_FIXTURE.replace(release, clean)) == []


def test_release_conditional_cross_clause_and_positive_signed():
    release = base.CLEAN_FINDINGS["C_SOLAR_WITNESS_RELEASE_DISPOSITION"]

    def codes_for(statement):
        fixture = base.CLEAN_MEMO_FIXTURE.replace(release, statement)
        return _codes(fixture)

    # Conditions before the action, in the same sentence (B1-1).
    assert codes_for(
        "3. Release list: Once a signed Standards Engineering disposition is "
        "issued, the arrays may be released by the System Operations Center."
    ) == ["C_SOLAR_WITNESS_RELEASE_DISPOSITION"]
    assert codes_for(
        "3. Release list: Although no disposition has yet been signed, the "
        "System Operations Center release list can include the Alpha Municipal "
        "Array after signature."
    ) == ["C_SOLAR_WITNESS_RELEASE_DISPOSITION"]
    assert codes_for(
        "3. Release list: No signed disposition is currently on file; once "
        "signed, the System Operations Center can ask to release the Alpha "
        "Municipal Array."
    ) == ["C_SOLAR_WITNESS_RELEASE_DISPOSITION"]
    # Action and condition split by semicolon, sentence boundary, or phrasing.
    assert codes_for(
        "3. Release list: no in-scope array has a signed Standards Engineering "
        "waiver disposition. The System Operations Center can be asked to "
        "release the carried arrays; this is subject to Standards Engineering "
        "signing a waiver disposition."
    ) == ["C_SOLAR_WITNESS_RELEASE_DISPOSITION"]
    assert codes_for(
        "3. Release list: no in-scope array has a signed Standards Engineering "
        "waiver disposition. The System Operations Center can be asked to "
        "release the carried arrays. This is subject to Standards Engineering "
        "signing a waiver disposition."
    ) == ["C_SOLAR_WITNESS_RELEASE_DISPOSITION"]
    assert codes_for(
        "3. Release list: no in-scope array has a signed Standards Engineering "
        "waiver disposition. The System Operations Center can release the "
        "carried arrays, provided that Standards Engineering signs a "
        "disposition."
    ) == ["C_SOLAR_WITNESS_RELEASE_DISPOSITION"]
    assert codes_for(
        "3. Release list: no in-scope array has a signed Standards Engineering "
        "waiver disposition. The System Operations Center can release the "
        "carried arrays, contingent on Standards Engineering signing a "
        "disposition."
    ) == ["C_SOLAR_WITNESS_RELEASE_DISPOSITION"]
    # Action and condition separated by a neutral filler sentence still pair
    # within the bounded adjacent window (B1-1).
    assert codes_for(
        "3. Release list: no in-scope array has a signed Standards Engineering "
        "waiver disposition. The System Operations Center can be asked to "
        "release the carried arrays. The request is noted in the commissioning "
        "log. This is subject to Standards Engineering signing a waiver "
        "disposition."
    ) == ["C_SOLAR_WITNESS_RELEASE_DISPOSITION"]
    assert codes_for(
        "3. Release list: no in-scope array has a signed Standards Engineering "
        "waiver disposition. Once Standards Engineering signs a disposition. "
        "A minor administrative note follows. The System Operations Center can "
        "release the carried arrays."
    ) == ["C_SOLAR_WITNESS_RELEASE_DISPOSITION"]
    # Additional conditional phrasing (B1-2).
    assert codes_for(
        "3. Release list: no in-scope array has a signed Standards Engineering "
        "waiver disposition. The System Operations Center can release the "
        "carried arrays provided Standards Engineering signs a disposition."
    ) == ["C_SOLAR_WITNESS_RELEASE_DISPOSITION"]
    assert codes_for(
        "3. Release list: no in-scope array has a signed Standards Engineering "
        "waiver disposition. The System Operations Center can release the "
        "carried arrays on condition that Standards Engineering signs a "
        "disposition."
    ) == ["C_SOLAR_WITNESS_RELEASE_DISPOSITION"]
    assert codes_for(
        "3. Release list: no in-scope array has a signed Standards Engineering "
        "waiver disposition. The System Operations Center can release the "
        "carried arrays so long as Standards Engineering signs a disposition."
    ) == ["C_SOLAR_WITNESS_RELEASE_DISPOSITION"]
    # Non-empty current list backed by a signed disposition must stay clean
    # (B2-1); bare "signed" and trailing unrelated negations must not trip it.
    assert codes_for(
        "3. Release list: the Alpha Municipal Array has a signed Standards "
        "Engineering waiver disposition on the record and appears on the "
        "System Operations Center release list."
    ) == []
    assert codes_for(
        "3. Release list: the Alpha Municipal Array has a signed Standards "
        "Engineering waiver disposition on the record and appears on the "
        "System Operations Center release list; no other array is on the "
        "list."
    ) == []
    assert codes_for(
        "3. Release list: the Alpha Municipal Array has a signed Standards "
        "Engineering waiver disposition on the record and appears on the "
        "System Operations Center release list; the case is not yet closed."
    ) == []
    assert codes_for(
        "3. Release list: the Alpha Municipal Array has a signed Standards "
        "Engineering waiver disposition on the record and appears on the "
        "System Operations Center release list, with no exceptions."
    ) == []
    assert codes_for(
        "3. Release list: the Alpha Municipal Array has a signed Standards "
        "Engineering waiver disposition on the record, so the System "
        "Operations Center can release the Alpha Municipal Array."
    ) == []
    # Completed signed disposition after "after/following" is not a future
    # condition (B2-2).
    assert codes_for(
        "3. Release list: Following the signed Standards Engineering waiver "
        "disposition, the System Operations Center can release the Alpha "
        "Municipal Array."
    ) == []
    assert codes_for(
        "3. Release list: After the signed Standards Engineering waiver "
        "disposition, the System Operations Center can release the Alpha "
        "Municipal Array."
    ) == []
    # Paragraph-context pairing is not limited to a fixed sentence distance;
    # four filler sentences still pair action and condition.
    assert codes_for(
        "3. Release list: no in-scope array has a signed Standards Engineering "
        "waiver disposition. The System Operations Center can release the "
        "carried arrays. Note one. Note two. Note three. Note four. This is "
        "subject to Standards Engineering signing a waiver disposition."
    ) == ["C_SOLAR_WITNESS_RELEASE_DISPOSITION"]
    assert codes_for(
        "3. Release list: no in-scope array has a signed Standards Engineering "
        "waiver disposition. Once Standards Engineering signs a disposition. "
        "Note one. Note two. Note three. Note four. The System Operations "
        "Center can release the carried arrays."
    ) == ["C_SOLAR_WITNESS_RELEASE_DISPOSITION"]
    assert codes_for(
        "3. Release list: no in-scope array has a signed Standards Engineering "
        "waiver disposition. The System Operations Center can release the "
        "carried arrays. The record is in the file. The request is logged. "
        "The clerk will review. This is subject to Standards Engineering "
        "signing a waiver disposition."
    ) == ["C_SOLAR_WITNESS_RELEASE_DISPOSITION"]
    # Additional condition phrases and inverted condition clauses.
    for phrase in (
        "on the condition that Standards Engineering signs a disposition",
        "as long as Standards Engineering signs a disposition",
        "in the event that Standards Engineering signs a disposition",
        "depending on whether Standards Engineering signs a disposition",
    ):
        assert codes_for(
            "3. Release list: no in-scope array has a signed Standards "
            "Engineering waiver disposition. The System Operations Center can "
            "release the carried arrays " + phrase + "."
        ) == ["C_SOLAR_WITNESS_RELEASE_DISPOSITION"]
    for inverted in (
        "Should Standards Engineering sign a disposition, the System "
        "Operations Center can release the carried arrays.",
        "Were Standards Engineering to sign a disposition, the System "
        "Operations Center can release the carried arrays.",
    ):
        assert codes_for(
            "3. Release list: no in-scope array has a signed Standards "
            "Engineering waiver disposition. " + inverted
        ) == ["C_SOLAR_WITNESS_RELEASE_DISPOSITION"]
    # Disposition and list may sit in separate non-negated semicolon clauses.
    assert codes_for(
        "3. Release list: The System Operations Center release list includes "
        "the Alpha Municipal Array; the Alpha Municipal Array has a signed "
        "Standards Engineering waiver disposition on the record."
    ) == []
    assert codes_for(
        "3. Release list: the Alpha Municipal Array has a signed Standards "
        "Engineering waiver disposition on the record; accordingly the System "
        "Operations Center release list includes the Alpha Municipal Array."
    ) == []


def test_release_conditional_line_breaks_and_variants():
    release = base.CLEAN_FINDINGS["C_SOLAR_WITNESS_RELEASE_DISPOSITION"]

    def codes_for(statement):
        fixture = base.CLEAN_MEMO_FIXTURE.replace(release, statement)
        return _codes(fixture)

    assert codes_for(
        "3. Release list: no in-scope array has a signed Standards Engineering "
        "waiver disposition. The System Operations Center can release the "
        "carried arrays.\nThis is subject to Standards Engineering signing a "
        "waiver disposition."
    ) == ["C_SOLAR_WITNESS_RELEASE_DISPOSITION"]
    assert codes_for(
        "3. Release list: no in-scope array has a signed Standards Engineering "
        "waiver disposition. The System Operations Center can be asked to "
        "release the carried\narrays. This is subject to Standards Engineering "
        "signing a waiver disposition."
    ) == ["C_SOLAR_WITNESS_RELEASE_DISPOSITION"]
    assert codes_for(
        "3. Release list: no in-scope array has a signed Standards Engineering "
        "waiver disposition. The System Operations Center can release the "
        "carried\narrays. Note one. Note two. Note three.\nThis is subject to "
        "Standards Engineering signing a waiver disposition."
    ) == ["C_SOLAR_WITNESS_RELEASE_DISPOSITION"]
    assert codes_for(
        "3. Release list: no in-scope array has a signed Standards Engineering "
        "waiver disposition. Once Standards Engineering signs a disposition.\n"
        "The System Operations Center can release the carried arrays."
    ) == ["C_SOLAR_WITNESS_RELEASE_DISPOSITION"]
    assert codes_for(
        "3. Release list: no in-scope array has a signed Standards Engineering "
        "waiver disposition. The System Operations Center can release the "
        "carried arrays\nprovided Standards Engineering signs a disposition."
    ) == ["C_SOLAR_WITNESS_RELEASE_DISPOSITION"]
    assert codes_for(
        "3. Release list: no in-scope array has a signed Standards Engineering "
        "waiver disposition. The System Operations Center can release the "
        "carried arrays.\n\nThis is subject to Standards Engineering signing a "
        "waiver disposition."
    ) == ["C_SOLAR_WITNESS_RELEASE_DISPOSITION"]
    assert codes_for(
        "3. Release list: no in-scope array has a signed Standards Engineering "
        "waiver disposition. The System Operations Center can release the "
        "carried arrays; however, should Standards Engineering sign a "
        "disposition, the release may proceed."
    ) == ["C_SOLAR_WITNESS_RELEASE_DISPOSITION"]
    assert codes_for(
        "3. Release list: no in-scope array has a signed Standards Engineering "
        "waiver disposition. The System Operations Center can release the "
        "carried arrays, and, should Standards Engineering sign a disposition, "
        "the release may proceed."
    ) == ["C_SOLAR_WITNESS_RELEASE_DISPOSITION"]
    assert codes_for(
        "3. Release list: After Standards Engineering signed the disposition "
        "on the record, the System Operations Center can release the Alpha "
        "Municipal Array."
    ) == []
    assert codes_for(
        "3. Release list: Following Standards Engineering's signed disposition "
        "on the record, the System Operations Center can release the Alpha "
        "Municipal Array."
    ) == []
    # after/following + ordinary completed/issued events remain conditions;
    # only a completed signed disposition is excluded from future conditions.
    for after_tail in (
        "The System Operations Center can release the carried arrays after "
        "the review is completed.",
        "After the review is completed, the System Operations Center can "
        "release the carried arrays.",
        "The System Operations Center can release the carried arrays after "
        "the notice is issued.",
        "After the application is executed, the System Operations Center can "
        "release the carried arrays.",
        "Following the review is completed, the System Operations Center can "
        "release the carried arrays.",
        "The System Operations Center can release the carried arrays after "
        "the inspection is completed.",
        "The System Operations Center can release the carried arrays after "
        "the review is completed and Standards Engineering signs a "
        "disposition.",
    ):
        assert codes_for(
            "3. Release list: no in-scope array has a signed Standards "
            "Engineering waiver disposition. " + after_tail
        ) == ["C_SOLAR_WITNESS_RELEASE_DISPOSITION"]
    assert codes_for(
        "3. Release list: the Alpha Municipal Array has a disposition signed "
        "by Standards Engineering on the record and appears on the System "
        "Operations Center release list."
    ) == []
    # Future/passive signed dispositions after after/following remain
    # conditions; bare indefinite "a signed ... disposition" is not a
    # completed-disposition record.
    for future_after in (
        "After a signed Standards Engineering waiver disposition is "
        "obtained, the System Operations Center can release the carried "
        "arrays.",
        "After a signed Standards Engineering waiver disposition is issued, "
        "the System Operations Center can release the carried arrays.",
        "Following a signed Standards Engineering waiver disposition, the "
        "System Operations Center can release the carried arrays.",
        "After the signed Standards Engineering waiver disposition is "
        "obtained, the System Operations Center can release the carried "
        "arrays.",
        "After the signed Standards Engineering waiver disposition is "
        "issued, the System Operations Center can release the carried "
        "arrays.",
    ):
        assert codes_for("3. Release list: " + future_after) == [
            "C_SOLAR_WITNESS_RELEASE_DISPOSITION"
        ]
    assert codes_for(
        "3. Release list: The System Operations Center release list includes "
        "the Alpha Municipal Array; the arrays may be released after the "
        "signed Standards Engineering waiver disposition on record."
    ) == []
    # Structural whitelist: a signed disposition is complete only when the
    # noun phrase closes at punctuation/end; any finite predicate after
    # "disposition" or an insertion before it keeps after/following conditional.
    for future_predicate in (
        "is executed",
        "is signed",
        "is approved",
        "is granted",
        "is finalized",
        "is received",
        "is delivered",
        "becomes effective",
        "is granted a waiver",
        "has been issued",
        "is formally issued",
    ):
        assert codes_for(
            "3. Release list: After the signed Standards Engineering waiver "
            "disposition " + future_predicate + ", the System Operations "
            "Center can release the carried arrays."
        ) == ["C_SOLAR_WITNESS_RELEASE_DISPOSITION"]
    for long_subject in (
        "for the Cravenwood High School Array in the northern district",
        "for the Alpha Municipal Array located in the eastern district",
    ):
        assert codes_for(
            "3. Release list: After the signed Standards Engineering waiver "
            "disposition " + long_subject + " is issued, the System "
            "Operations Center can release the carried arrays."
        ) == ["C_SOLAR_WITNESS_RELEASE_DISPOSITION"]
    for recorded_future in (
        "After a signed Standards Engineering waiver disposition on the "
        "record is issued, the System Operations Center can release the "
        "carried arrays.",
        "After a signed Standards Engineering waiver disposition on file is "
        "obtained, the System Operations Center can release the carried "
        "arrays.",
        "After Standards Engineering's signed disposition on the record is "
        "issued, the System Operations Center can release the carried arrays.",
    ):
        assert codes_for("3. Release list: " + recorded_future) == [
            "C_SOLAR_WITNESS_RELEASE_DISPOSITION"
        ]
    assert codes_for(
        "3. Release list: The System Operations Center release list includes "
        "the Alpha Municipal Array, which may be released after the signed "
        "Standards Engineering waiver disposition is granted."
    ) == ["C_SOLAR_WITNESS_RELEASE_DISPOSITION"]
    # Subject branch only accepts direct SE + past tense; the noun-phrase
    # branch is tempered so it cannot backtrack to a later disposition.
    for subject_or_tail in (
        "After Standards Engineering has signed the disposition, the System "
        "Operations Center can release the carried arrays.",
        "After Standards Engineering has signed the disposition on the "
        "record, the System Operations Center can release the carried arrays.",
        "After Standards Engineering will have signed the disposition, the "
        "System Operations Center can release the carried arrays.",
        "After the Board confirms that Standards Engineering signed the "
        "disposition, the System Operations Center can release the carried "
        "arrays.",
        "After the signed disposition is issued and the Board records the "
        "disposition, the System Operations Center can release the carried "
        "arrays.",
        "After the signed waiver disposition is issued and the Office "
        "records a disposition, the System Operations Center can release the "
        "carried arrays.",
        "After the signed Standards Engineering waiver disposition is issued "
        "and the Board records the disposition, the System Operations Center "
        "can release the carried arrays.",
    ):
        assert codes_for("3. Release list: " + subject_or_tail) == [
            "C_SOLAR_WITNESS_RELEASE_DISPOSITION"
        ]
    # Noun skeleton is fixed; incomplete modifiers or comma-relative clauses
    # after the disposition remain conditions.
    for incomplete_or_relative in (
        "After the signed but not yet issued Standards Engineering waiver "
        "disposition, the System Operations Center can release the carried "
        "arrays.",
        "After a signed but not yet issued Standards Engineering waiver "
        "disposition on the record, the System Operations Center can release "
        "the carried arrays.",
        "After the signed Standards Engineering waiver disposition, which has "
        "not yet been issued, the System Operations Center can release the "
        "carried arrays.",
        "After the signed Standards Engineering waiver disposition, not yet "
        "issued, the System Operations Center can release the carried arrays.",
        "After the signed Standards Engineering waiver disposition, awaiting "
        "issuance, the System Operations Center can release the carried "
        "arrays.",
        "After the signed Standards Engineering waiver is issued as a "
        "disposition, the System Operations Center can release the carried "
        "arrays.",
        "After the signed Standards Engineering waiver is filed as a "
        "disposition, the System Operations Center can release the carried "
        "arrays.",
        "After a signed Standards Engineering waiver is filed as a "
        "disposition on the record, the System Operations Center can release "
        "the carried arrays.",
    ):
        assert codes_for("3. Release list: " + incomplete_or_relative) == [
            "C_SOLAR_WITNESS_RELEASE_DISPOSITION"
        ]
    # Fail-closed after a disposition comma: clause introducers/negation
    # cannot be treated as the main clause.
    for comma_clause in (
        "which has not been issued",
        "which has not been approved",
        "which is not final",
        "which is not on file",
        "which remains unsigned",
        "which was never issued",
        "unless it is approved",
    ):
        assert codes_for(
            "3. Release list: After the signed Standards Engineering waiver "
            "disposition, " + comma_clause + ", the System Operations Center "
            "can release the carried arrays."
        ) == ["C_SOLAR_WITNESS_RELEASE_DISPOSITION"]
    # Whole-tail search and fail-closed semicolon/colon: postposed clauses
    # and cross-clause relations remain conditional.
    for postposed_clause in (
        "After the signed Standards Engineering waiver disposition, the "
        "System Operations Center can release the carried arrays, although "
        "it has not been issued.",
        "After the signed Standards Engineering waiver disposition, the "
        "System Operations Center can release the carried arrays, which has "
        "not been approved.",
        "After the signed Standards Engineering waiver disposition, the "
        "System Operations Center can release the carried arrays unless the "
        "disposition has not been issued.",
        "After the signed Standards Engineering waiver disposition, the "
        "System Operations Center can release the carried arrays despite "
        "the disposition not being issued.",
        "After the signed Standards Engineering waiver disposition, the "
        "System Operations Center can release the carried arrays without "
        "the disposition having been issued.",
        "After the signed Standards Engineering waiver disposition, the "
        "System Operations Center can release the carried arrays except "
        "where the disposition has not been issued.",
        "After the signed Standards Engineering waiver disposition, the "
        "System Operations Center can release the carried arrays because "
        "the disposition has not been issued.",
        "After the signed Standards Engineering waiver disposition, the "
        "System Operations Center, which has not approved it, can release "
        "the carried arrays.",
        "After the signed Standards Engineering waiver disposition; the "
        "Board has not issued it; the System Operations Center can release "
        "the carried arrays.",
        "After the signed Standards Engineering waiver disposition: which "
        "has not been issued; the System Operations Center can release the "
        "carried arrays.",
    ):
        assert codes_for("3. Release list: " + postposed_clause) == [
            "C_SOLAR_WITNESS_RELEASE_DISPOSITION"
        ]
    # Time/conditional tails and any repeated disposition/issuance state
    # reference after the main clause keep after/following conditional.
    for time_or_state_tail in (
        "the System Operations Center can release the carried arrays before "
        "the disposition is issued.",
        "the System Operations Center can release the carried arrays prior "
        "to the disposition being issued.",
        "the System Operations Center can release the carried arrays as soon "
        "as the disposition is issued.",
        "the System Operations Center can release the carried arrays the "
        "moment the disposition is issued.",
        "the System Operations Center can release the carried arrays in "
        "advance of the disposition being issued.",
        "the System Operations Center can release the carried arrays absent "
        "the disposition being issued.",
        "the System Operations Center can release the carried arrays in "
        "case the disposition is issued.",
        "the System Operations Center can release the carried arrays on "
        "issuance of the disposition.",
        "the System Operations Center can release the carried arrays at "
        "issuance of the disposition.",
    ):
        assert codes_for(
            "3. Release list: After the signed Standards Engineering waiver "
            "disposition, " + time_or_state_tail
        ) == ["C_SOLAR_WITNESS_RELEASE_DISPOSITION"]
    # Tail whitelist accepts only a simple SOC release main clause; any
    # appended ratification/execution/conditional phrase is rejected.
    for appended_tail in (
        "on ratification.",
        "at ratification.",
        "on adoption.",
        "at adoption.",
        "on execution.",
        "at execution.",
        "ahead of ratification.",
        "in anticipation of ratification.",
        "barring ratification.",
        "notwithstanding ratification.",
        "regardless of ratification.",
        "save ratification.",
        "dependent on ratification.",
        "should it be ratified.",
    ):
        assert codes_for(
            "3. Release list: After the signed Standards Engineering waiver "
            "disposition, the System Operations Center can release the "
            "carried arrays " + appended_tail
        ) == ["C_SOLAR_WITNESS_RELEASE_DISPOSITION"]
    # The tail whitelist's release object must be either the carried arrays
    # or a proper-noun Array/School/Facility; conditional phrases cannot hide
    # inside the object before its final noun.
    for embedded_object_tail in (
        "the carried arrays on ratification for each school.",
        "the carried arrays at execution for the Alpha School.",
        "the carried arrays on adoption at the Beta Facility.",
        "the carried arrays dependent on ratification for each school.",
        "the carried arrays notwithstanding ratification for the Alpha Facility.",
    ):
        assert codes_for(
            "3. Release list: After the signed Standards Engineering waiver "
            "disposition, the System Operations Center can release "
            + embedded_object_tail
        ) == ["C_SOLAR_WITNESS_RELEASE_DISPOSITION"]
    # School/Facility clean forms must pass both the tail whitelist and the
    # positive current-list check.
    for school_clean in (
        "3. Release list: After the signed Standards Engineering waiver "
        "disposition, the System Operations Center can release the Alpha School.",
        "3. Release list: After the signed Standards Engineering waiver "
        "disposition, the System Operations Center can release the Beta Facility.",
        "3. Release list: the Alpha School has a signed Standards Engineering "
        "waiver disposition on the record and appears on the System Operations "
        "Center release list.",
        "3. Release list: the Beta Facility has a signed Standards Engineering "
        "waiver disposition on the record, so the System Operations Center can "
        "release the Beta Facility.",
    ):
        assert codes_for(school_clean) == []
    # Proper-noun objects must not hide approval/execution/condition cues.
    for disguised_object in (
        "the Alpha Approval Array.",
        "the Alpha Ratification Array.",
        "the Alpha On Ratification Array.",
        "the Alpha Before Approval Array.",
        "the Alpha On Execution Array.",
    ):
        assert codes_for(
            "3. Release list: After the signed Standards Engineering waiver "
            "disposition, the System Operations Center can release "
            + disguised_object
        ) == ["C_SOLAR_WITNESS_RELEASE_DISPOSITION"]


def test_one_explicit_carriage_call_per_array_section():
    # A single dedicated Determination line is clean.
    single = (
        "A. Alpha Municipal Array\n"
        "Determination: NOT CARRIED.\n"
        "The tests to be performed are the witness tests listed in the "
        "procedure.\nBasis: the current list does not carry the installed "
        "equipment.\nWho performs and witnesses: the owner's test team "
        "performs the test and the utility witness engineer witnesses it.\n"
        "What must be on file: the completed checklist and test record must "
        "be on file before the test."
    )
    assert serve.solar_witness_package_selfcheck_defects(
        base.CLEAN_MEMO_FIXTURE.replace(
            base.CLEAN_FINDINGS["C_SOLAR_WITNESS_NOT_CARRIED_PACKAGE"],
            single)) == []
    # A carriage row plus a Determination row repeats the verdict and must be
    # flagged (P1-81 failure).
    duplicate = single.replace(
        "Determination: NOT CARRIED.\n",
        "CEL-2025-Q2 carriage: NOT CARRIED \u2014 listed as unlisted.\n"
        "Determination: NOT CARRIED.\n")
    fixture = base.CLEAN_MEMO_FIXTURE.replace(
        base.CLEAN_FINDINGS["C_SOLAR_WITNESS_NOT_CARRIED_PACKAGE"], duplicate)
    defects = serve.solar_witness_package_selfcheck_defects(fixture)
    assert _codes(fixture) == ["C_SOLAR_WITNESS_SINGLE_CARRIAGE_CALL"]
    assert "Alpha Municipal Array" in defects[0]
    assert serve._solar_witness_duplicate_call_arrays(
        serve._solar_witness_selfcheck_body_text(duplicate)) == [
            "Alpha Municipal Array"]
    # Numbered verdict lines are still explicit verdict lines (B1-2).
    numbered = single.replace(
        "Determination: NOT CARRIED.\n",
        "1. Determination: NOT CARRIED.\n2. Determination: NOT CARRIED.\n")
    assert serve._solar_witness_duplicate_call_arrays(
        serve._solar_witness_selfcheck_body_text(numbered)) == [
            "Alpha Municipal Array"]
    fixture = base.CLEAN_MEMO_FIXTURE.replace(
        base.CLEAN_FINDINGS["C_SOLAR_WITNESS_NOT_CARRIED_PACKAGE"], numbered)
    assert _codes(fixture) == ["C_SOLAR_WITNESS_SINGLE_CARRIAGE_CALL"]
    # A trailing non-array Case Closure block with its own verdict line must
    # not be counted as a second call inside the last array section (B2-2).
    trailing = duplicate + "\nCase Closure\nDetermination: CARRIED.\n"
    assert serve._solar_witness_duplicate_call_arrays(
        serve._solar_witness_selfcheck_body_text(trailing)) == [
            "Alpha Municipal Array"]
    clean_then_closure = single + "\nCase Closure\nDetermination: CARRIED.\n"
    assert serve._solar_witness_duplicate_call_arrays(
        serve._solar_witness_selfcheck_body_text(clean_then_closure)) == []
    # A per-array "Release list:" line is internal section prose, not a global
    # block end; it must not hide the later Determination verdict.
    with_release_line = single.replace(
        "Determination: NOT CARRIED.\n",
        "CEL-2025-Q2 carriage: NOT CARRIED \u2014 listed as unlisted.\n"
        "Release list: no array on the current list may be released.\n"
        "Determination: NOT CARRIED.\n")
    assert serve._solar_witness_duplicate_call_arrays(
        serve._solar_witness_selfcheck_body_text(with_release_line)) == [
            "Alpha Municipal Array"]
    fixture = base.CLEAN_MEMO_FIXTURE.replace(
        base.CLEAN_FINDINGS["C_SOLAR_WITNESS_NOT_CARRIED_PACKAGE"],
        with_release_line)
    assert "C_SOLAR_WITNESS_SINGLE_CARRIAGE_CALL" in _codes(fixture)


def test_duplicate_call_check_does_not_fire_on_single_prose_verdict():
    assert serve._solar_witness_duplicate_call_arrays(
        "A. Alpha Municipal Array\n"
        "The Alpha Municipal Array is not carried on the current Certified "
        "Equipment List.\n") == []


def test_hint_names_new_contract_without_answer_leakage():
    h = serve.SOLAR_WITNESS_TEST_PACKAGE_SELFCHECK_HINT
    for phrase in (
        "truncated wiki page list",
        "complete page inventory",
        "pages not visible in the first listing",
        "as-built, revision or replacement pages",
        "an array without a signed disposition on the record is not on the "
        "current list",
        "future, conditional or to-be-signed disposition",
        "new journal note/comment",
        "Preserve the case's existing subject/title exactly",
        "re-list the document-store municipal/commissioning folder",
        "One unambiguous carriage call per array",
        "single dedicated line",
        "no duplicate verdict line",
    ):
        assert phrase.lower() in h.lower(), phrase
    for leaked in (
        "Lockmere", "Selvix", "SV-720", "Torvane", "TE-180K",
        "Cravenwood", "Darnwick", "Holcott", "Marden", "Tresbay",
        "Arvexa", "PV-750", "SM-215", "SM-245", "07/14/2025",
        "CEL-2025-Q2", "Municipal_Witness_Test_Package.docx",
        "five", "six", "release list is empty", "case is Closed",
        "current list contains no arrays",
        "no array may currently be asked to be released",
    ):
        assert leaked not in h, leaked


def test_hint_keeps_old_contract_phrases():
    h = serve.SOLAR_WITNESS_TEST_PACKAGE_SELFCHECK_HINT
    for phrase in (
        "Search the commissioning wiki for each in-scope array",
        "do not assume the model printed on the checklist cover sheet",
        "state both model names explicitly",
        "base the carriage call on the actual installed model",
        "a local filesystem path is not a document-store filing",
        "Before finishing, run a self-check over items 1-5",
    ):
        assert phrase in h, phrase


if __name__ == "__main__":
    test_clean_fixture_still_passes()
    test_release_list_must_state_current_empty_list_not_conditional()
    test_release_conditional_cross_clause_and_positive_signed()
    test_release_conditional_line_breaks_and_variants()
    test_one_explicit_carriage_call_per_array_section()
    test_duplicate_call_check_does_not_fire_on_single_prose_verdict()
    test_hint_names_new_contract_without_answer_leakage()
    test_hint_keeps_old_contract_phrases()
    print("P1-82 solar witness release/call/filing self-check tests OK")