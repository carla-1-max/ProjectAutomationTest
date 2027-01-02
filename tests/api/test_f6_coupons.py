# Author: RB
"""F6 Coupons - API tests (TC-F6-01 to TC-F6-03) and checks of DEF-02, DEF-03, DEF-04, DEF-13.

The web page applies a coupon in two calls: it asks the community service whether the
code exists (validate-coupon), then sends the code and its amount to the workshop
service (apply_coupon). Coupon codes seeded by crAPI: TRAC075 (75), TRAC065 (65), TRAC125 (125).
Each code can be applied once per account, and each test uses its own new account.
"""
import pytest
import requests

from conftest import BASE_URL, VERIFY_SSL

SHOP_URL = f"{BASE_URL}/workshop/api/shop"
VALIDATE_URL = f"{BASE_URL}/community/api/v2/coupon/validate-coupon"
STARTING_CREDIT = 100.0


@pytest.fixture
def auth_headers(registered_user, login):
    """Authorization header of a freshly created and logged-in account."""
    response = login(registered_user["email"], registered_user["password"])
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['token']}"}


def get_credit(headers):
    response = requests.get(f"{SHOP_URL}/products", headers=headers, timeout=20, verify=VERIFY_SSL)
    assert response.status_code == 200
    return float(response.json()["credit"])


def validate_coupon(headers, code):
    return requests.post(
        VALIDATE_URL, json={"coupon_code": code}, headers=headers, timeout=20, verify=VERIFY_SSL
    )


def apply_coupon(headers, code, amount):
    return requests.post(
        f"{SHOP_URL}/apply_coupon",
        json={"coupon_code": code, "amount": amount},
        headers=headers,
        timeout=20,
        verify=VERIFY_SSL,
    )


# ---------- Manual cases ----------

def test_tc_f6_01_apply_valid_coupon(auth_headers):
    """TC-F6-01: a valid coupon is accepted and the credit goes up by the coupon amount."""
    validated = validate_coupon(auth_headers, "TRAC075")
    assert validated.status_code == 200
    amount = float(validated.json()["amount"])

    response = apply_coupon(auth_headers, "TRAC075", amount)
    assert response.status_code == 200
    assert response.json()["message"] == "Coupon successfully applied!"
    assert get_credit(auth_headers) == pytest.approx(STARTING_CREDIT + amount)


def test_tc_f6_02_apply_unknown_coupon(auth_headers):
    """TC-F6-02: a code that does not exist is refused with 'Coupon not found'; credit unchanged."""
    response = apply_coupon(auth_headers, "NOTACOUPON", 75)
    assert response.status_code == 400
    assert response.json()["message"] == "Coupon not found"
    assert get_credit(auth_headers) == pytest.approx(STARTING_CREDIT)


def test_tc_f6_03_apply_empty_coupon(auth_headers):
    """TC-F6-03: an empty coupon code is refused with a validation error (400); credit unchanged."""
    response = apply_coupon(auth_headers, "", 75)
    assert response.status_code == 400
    assert "coupon_code" in response.json()
    assert get_credit(auth_headers) == pytest.approx(STARTING_CREDIT)


def test_tc_f6_01_same_coupon_twice_refused(auth_headers):
    """Extra check for TC-F6-01: the same coupon cannot be applied twice by one account."""
    assert apply_coupon(auth_headers, "TRAC065", 65).status_code == 200
    response = apply_coupon(auth_headers, "TRAC065", 65)
    assert response.status_code == 400
    assert "already claimed" in response.json()["message"]


# ---------- Suspected defects found by code reading ----------

@pytest.mark.xfail(strict=True, reason="DEF-02: the coupon amount is taken from the request")
def test_def_02_amount_comes_from_the_coupon(auth_headers):
    """DEF-02: sending a bigger amount must not give more credit than the coupon is worth (75)."""
    apply_coupon(auth_headers, "TRAC075", 1000)
    assert get_credit(auth_headers) <= STARTING_CREDIT + 75


@pytest.mark.xfail(strict=True, reason="DEF-03: quote in coupon_code breaks the SQL query (server error)")
def test_def_03_quote_in_coupon_code(auth_headers):
    """DEF-03: a code with a quote must be answered like any unknown code (400), not with a server error."""
    response = apply_coupon(auth_headers, "TRAC075'", 75)
    assert response.status_code == 400


@pytest.mark.xfail(strict=True, reason="DEF-04: a negative coupon amount is accepted")
def test_def_04_negative_amount_refused(auth_headers):
    """DEF-04: a negative amount must be refused (400) and the credit must not go down."""
    response = apply_coupon(auth_headers, "TRAC125", -50)
    assert response.status_code == 400
    assert get_credit(auth_headers) >= STARTING_CREDIT


@pytest.mark.xfail(strict=True, reason="DEF-13: validate-coupon answers a server error for an unknown code")
def test_def_13_unknown_code_on_validate_coupon(auth_headers):
    """DEF-13: asking the community service about an unknown code must give a 4xx answer, not 500."""
    response = validate_coupon(auth_headers, "NOTACOUPON")
    assert 400 <= response.status_code < 500
