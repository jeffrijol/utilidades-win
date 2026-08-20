import pytest

from app.core.errors import EmptyRangeInputError, InvalidRangeError
from app.core.models import PageRange
from app.modules.pdf.application.range_parser import parse_ranges


def test_single_page_token():
    assert parse_ranges("4") == [PageRange(4, 4)]


def test_range_token():
    assert parse_ranges("1-3") == [PageRange(1, 3)]


def test_mixed_ranges_creates_expected_groups():
    assert parse_ranges("1-3, 4") == [PageRange(1, 3), PageRange(4, 4)]


def test_individual_pages():
    assert parse_ranges("1, 2, 3") == [PageRange(1, 1), PageRange(2, 2), PageRange(3, 3)]


def test_spaces_are_tolerated():
    assert parse_ranges("  1 - 3 , 4  ") != []
    assert parse_ranges("1, , 2") == [PageRange(1, 1), PageRange(2, 2)]


def test_empty_tokens_are_ignored():
    assert parse_ranges("1,,,2") == [PageRange(1, 1), PageRange(2, 2)]


def test_empty_input_raises():
    with pytest.raises(EmptyRangeInputError):
        parse_ranges("   ,  ")


def test_letters_raise_with_token_and_position():
    with pytest.raises(InvalidRangeError) as exc_info:
        parse_ranges("1, a-3")
    assert exc_info.value.token == "a-3"
    assert exc_info.value.position == 2


def test_multiple_hyphens_raise():
    with pytest.raises(InvalidRangeError) as exc_info:
        parse_ranges("2-3-4")
    assert exc_info.value.token == "2-3-4"
    assert exc_info.value.position == 1


def test_descending_range_raises():
    with pytest.raises(InvalidRangeError) as exc_info:
        parse_ranges("5-3")
    assert exc_info.value.token == "5-3"


def test_negative_numbers_raise():
    with pytest.raises(InvalidRangeError):
        parse_ranges("-3")


def test_zero_page_raises():
    with pytest.raises(InvalidRangeError):
        parse_ranges("0")


def test_page_range_rejects_invalid_values():
    with pytest.raises(ValueError):
        PageRange(0, 3)
    with pytest.raises(ValueError):
        PageRange(4, 2)