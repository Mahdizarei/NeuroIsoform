import pytest

from neuroisoform.workflow.input_compatibility import (
    InputCompatibilityAssessment,
    assess_input_compatibility,
)


def test_all_requested_formats_are_supported():
    result = assess_input_compatibility(
        supported_inputs=("STAR_SJ_OUT_TAB", "STAR_SJ_OUT_TAB_GZ"),
        planned_inputs=("BAM", "CRAM"),
        requested_input_formats=("STAR_SJ_OUT_TAB", "STAR_SJ_OUT_TAB_GZ"),
    )

    assert result == InputCompatibilityAssessment(
        assessed=True,
        satisfied=True,
        requested_formats=("STAR_SJ_OUT_TAB", "STAR_SJ_OUT_TAB_GZ"),
        supported_formats=("STAR_SJ_OUT_TAB", "STAR_SJ_OUT_TAB_GZ"),
        planned_formats=(),
        unsupported_formats=(),
    )


def test_planned_and_unsupported_formats_are_distinguished():
    result = assess_input_compatibility(
        supported_inputs=("STAR_SJ_OUT_TAB",),
        planned_inputs=("BAM",),
        requested_input_formats=("BAM", "FASTQ"),
    )

    assert not result.satisfied
    assert result.planned_formats == ("BAM",)
    assert result.unsupported_formats == ("FASTQ",)


def test_unknown_format_is_unsupported():
    result = assess_input_compatibility(
        supported_inputs=("STAR_SJ_OUT_TAB",),
        planned_inputs=(),
        requested_input_formats=("GFF3",),
    )

    assert not result.satisfied
    assert result.unsupported_formats == ("GFF3",)


def test_mixed_supported_and_planned_formats_fail_compatibility():
    result = assess_input_compatibility(
        supported_inputs=("STAR_SJ_OUT_TAB",),
        planned_inputs=("BAM",),
        requested_input_formats=("STAR_SJ_OUT_TAB", "BAM"),
    )

    assert not result.satisfied
    assert result.supported_formats == ("STAR_SJ_OUT_TAB",)
    assert result.planned_formats == ("BAM",)


def test_mixed_supported_and_unsupported_formats_fail_compatibility():
    result = assess_input_compatibility(
        supported_inputs=("STAR_SJ_OUT_TAB",),
        planned_inputs=(),
        requested_input_formats=("STAR_SJ_OUT_TAB", "FASTQ"),
    )

    assert not result.satisfied
    assert result.supported_formats == ("STAR_SJ_OUT_TAB",)
    assert result.unsupported_formats == ("FASTQ",)


def test_no_requested_formats_is_unassessed():
    result = assess_input_compatibility(
        supported_inputs=("STAR_SJ_OUT_TAB",),
        planned_inputs=("BAM",),
    )

    assert not result.assessed
    assert result.satisfied
    assert result.requested_formats == ()
    assert result.supported_formats == ()
    assert result.planned_formats == ()
    assert result.unsupported_formats == ()


def test_duplicate_requested_formats_raise_value_error():
    with pytest.raises(ValueError, match="duplicate"):
        assess_input_compatibility(
            supported_inputs=("STAR_SJ_OUT_TAB",),
            planned_inputs=(),
            requested_input_formats=("STAR_SJ_OUT_TAB", "STAR_SJ_OUT_TAB"),
        )


@pytest.mark.parametrize(
    ("supported", "planned", "requested"),
    [
        (("",), (), ()),
        ((), ("",), ()),
        ((), (), ("",)),
    ],
)
def test_empty_format_names_raise_value_error(supported, planned, requested):
    with pytest.raises(ValueError, match="empty"):
        assess_input_compatibility(supported, planned, requested)


def test_duplicate_supported_formats_raise_value_error():
    with pytest.raises(ValueError, match="duplicate"):
        assess_input_compatibility(
            supported_inputs=("BAM", "BAM"),
            planned_inputs=(),
        )


def test_duplicate_planned_formats_raise_value_error():
    with pytest.raises(ValueError, match="duplicate"):
        assess_input_compatibility(
            supported_inputs=(),
            planned_inputs=("BAM", "BAM"),
        )


def test_format_cannot_be_both_supported_and_planned():
    with pytest.raises(ValueError, match="both supported and planned"):
        assess_input_compatibility(
            supported_inputs=("BAM",),
            planned_inputs=("BAM",),
        )


def test_result_order_matches_requested_format_order():
    result = assess_input_compatibility(
        supported_inputs=("STAR_SJ_OUT_TAB", "GTF"),
        planned_inputs=("BAM",),
        requested_input_formats=("BAM", "GTF", "STAR_SJ_OUT_TAB", "CRAM"),
    )

    assert result.requested_formats == (
        "BAM",
        "GTF",
        "STAR_SJ_OUT_TAB",
        "CRAM",
    )
    assert result.supported_formats == ("GTF", "STAR_SJ_OUT_TAB")
    assert result.planned_formats == ("BAM",)
    assert result.unsupported_formats == ("CRAM",)
