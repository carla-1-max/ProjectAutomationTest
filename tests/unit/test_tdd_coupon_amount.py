"""Tests TDD (T2) : montant de coupon strictement positif."""
import pytest

from tests.unit.shop_rules import validate_coupon_amount


@pytest.mark.parametrize("amount", [0.01, 1, 10.5, 50])
def test_coupon_amount_positive_is_accepted(amount):
    assert validate_coupon_amount(amount) == amount


@pytest.mark.parametrize("amount", [0, 0.0, -5, -0.01])
def test_coupon_amount_zero_or_negative_is_rejected(amount):
    with pytest.raises(ValueError):
        validate_coupon_amount(amount)


@pytest.mark.parametrize("amount", [True, False, "10", None])
def test_coupon_amount_non_number_is_rejected(amount):
    with pytest.raises((TypeError, ValueError)):
        validate_coupon_amount(amount)