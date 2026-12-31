"""Tests TDD (T3) : longueur minimale de problem_details."""
import pytest

from tests.unit.shop_rules import validate_problem_details


@pytest.mark.parametrize(
    "details",
    [
        "1234567890",
        "  Valid error description  ",
        "Database connection failed during checkout",
    ],
)
def test_problem_details_valid_length_is_accepted(details):
    assert validate_problem_details(details) == details


@pytest.mark.parametrize("details", ["", "   ", "short", "123456789"])
def test_problem_details_too_short_is_rejected(details):
    with pytest.raises(ValueError):
        validate_problem_details(details)


@pytest.mark.parametrize("details", [None, 123, True, ["detail"]])
def test_problem_details_non_string_is_rejected(details):
    with pytest.raises(TypeError):
        validate_problem_details(details)