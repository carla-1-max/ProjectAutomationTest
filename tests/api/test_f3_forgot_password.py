"""F3 Forgot password (OTP) - API tests (TC-F3-01, TC-F3-03)."""
import requests

from conftest import AUTH_URL, BASE_URL, VALID_PASSWORD, VERIFY_SSL


def test_tc_f3_01_request_otp(registered_user):
    """TC-F3-01: requesting an OTP for an existing account succeeds."""
    response = requests.post(
        f"{AUTH_URL}/forget-password",
        json={"email": registered_user["email"]},
        timeout=20,
        verify=VERIFY_SSL,
    )
    assert response.status_code == 200


def test_tc_f3_03_wrong_otp_refused(registered_user, login):
    """TC-F3-03: resetting password with a wrong OTP is refused and old password still works."""
    requests.post(
        f"{AUTH_URL}/forget-password",
        json={"email": registered_user["email"]},
        timeout=20,
        verify=VERIFY_SSL,
    )
    reset = requests.post(
        f"{AUTH_URL}/v3/check-otp",
        json={
            "email": registered_user["email"],
            "otp": "0000",
            "password": "NewPassword@123",
        },
        timeout=20,
        verify=VERIFY_SSL,
    )
    assert reset.status_code in (400, 401, 403, 500)
    # Verify old password still works
    login_resp = login(registered_user["email"], VALID_PASSWORD)
    assert login_resp.status_code == 200