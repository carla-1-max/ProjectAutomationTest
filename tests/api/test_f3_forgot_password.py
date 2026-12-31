"""F3 Forgot password (OTP) - API tests (TC-F3-01, TC-F3-02, TC-F3-03)."""
import os
import re
import time

import requests

from conftest import AUTH_URL, VALID_PASSWORD, VERIFY_SSL

MAILHOG_URL = os.getenv("MAILHOG_URL", "http://127.0.0.1:8025")


def _wait_for_otp(email, timeout=15):
    """Poll MailHog/Mailpit until an OTP email for `email` arrives, then return the 4-digit OTP."""
    deadline = time.time() + timeout
    while time.time() < deadline:
        # MailHog API v2
        r = requests.get(f"{MAILHOG_URL}/api/v2/messages", timeout=10)
        if r.status_code == 200:
            data = r.json()
            for item in data.get("items", []):
                raw = str(item)
                if email in raw:
                    match = re.search(r"otp\s+is:\s*(\d{4})", raw, re.IGNORECASE)
                    if match:
                        return match.group(1)

        # Fallback Mailpit API v1 (si le conteneur est Mailpit)
        r_mp = requests.get(f"{MAILHOG_URL}/api/v1/messages", timeout=10)
        if r_mp.status_code == 200:
            for msg in r_mp.json().get("messages", []):
                to_list = str(msg.get("To", ""))
                if email in to_list:
                    msg_id = msg.get("ID")
                    if msg_id:
                        detail = requests.get(f"{MAILHOG_URL}/api/v1/message/{msg_id}", timeout=10)
                        if detail.status_code == 200:
                            body = detail.text
                            match = re.search(r"otp\s+is:\s*(\d{4})", body, re.IGNORECASE)
                            if match:
                                return match.group(1)
        time.sleep(1)

    raise AssertionError(f"OTP email not found in MailHog/Mailpit for {email}")


def test_tc_f3_01_request_otp(registered_user):
    """TC-F3-01: requesting an OTP for an existing account succeeds."""
    response = requests.post(
        f"{AUTH_URL}/forget-password",
        json={"email": registered_user["email"]},
        timeout=20,
        verify=VERIFY_SSL,
    )
    assert response.status_code == 200


def test_tc_f3_02_valid_otp_resets_password(registered_user, login):
    """TC-F3-02: resetting password with the valid OTP from MailHog/Mailpit succeeds."""
    email = registered_user["email"]
    new_password = "NewPassword@123"

    req = requests.post(
        f"{AUTH_URL}/forget-password",
        json={"email": email},
        timeout=20,
        verify=VERIFY_SSL,
    )
    assert req.status_code == 200

    otp = _wait_for_otp(email)

    reset = requests.post(
        f"{AUTH_URL}/v3/check-otp",
        json={
            "email": email,
            "otp": otp,
            "password": new_password,
        },
        timeout=20,
        verify=VERIFY_SSL,
    )
    assert reset.status_code == 200

    # Verify the new password works and the old one no longer works
    assert login(email, new_password).status_code == 200
    assert login(email, VALID_PASSWORD).status_code != 200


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