"""Tests TDD (T1) : validation de quantité entre 1 et 10."""
import pytest

from tests.unit.shop_rules import validate_order_quantity


@pytest.mark.parametrize("qty", [1, 5, 10])
def test_quantity_within_bounds_is_accepted(qty):
    assert validate_order_quantity(qty) == qty


@pytest.mark.parametrize("qty", [0, -1, -100, 11, 99])
def test_quantity_outside_bounds_is_rejected(qty):
    with pytest.raises(ValueError):
        validate_order_quantity(qty)


@pytest.mark.parametrize("qty", [True, False, "3", 2.5, None])
def test_quantity_non_int_is_rejected(qty):
    with pytest.raises((TypeError, ValueError)):
        validate_order_quantity(qty)