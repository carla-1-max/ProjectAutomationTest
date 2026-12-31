"""F4 Add vehicle - API tests (TC-F4-01, TC-F4-02, TC-F4-03)."""
import os
import quopri
import re
import time

import pytest
import requests

from conftest import BASE_URL, VALID_PASSWORD, VERIFY_SSL

MAILHOG_URL = os.getenv("MAILHOG_URL", "http://127.0.0.1:8025")


def _auth_headers(registered_user, login):
    resp = login(registered_user["email"], VALID_PASSWORD)
    assert resp.status_code == 200
    token = resp.json()["token"]
    return {"Authorization": f"Bearer {token}"}


def _decode_blob(raw_text):
    text = quopri.decodestring(raw_text.encode("utf-8", errors="ignore")).decode(
        "utf-8", errors="ignore"
    )
    return f"{raw_text}\n{text}"


def _wait_for_vehicle_details(email, timeout=25):
    """Poll MailHog/Mailpit for the welcome email containing VIN and Pincode."""
    deadline = time.time() + timeout
    pattern = re.compile(
        r"VIN[^A-Z0-9]*([A-Z0-9]{10,20}).*?Pin(?:\s*code)?[^0-9]*(\d{4})",
        re.IGNORECASE | re.DOTALL,
    )

    while time.time() < deadline:
        # MailHog API v2
        r = requests.get(f"{MAILHOG_URL}/api/v2/messages", timeout=10)
        if r.status_code == 200:
            for item in r.json().get("items", []):
                raw = _decode_blob(str(item))
                if email.lower() in raw.lower():
                    match = pattern.search(raw)
                    if match:
                        return match.group(1), match.group(2)

        # Fallback Mailpit / MailHog API v1
        r_mp = requests.get(f"{MAILHOG_URL}/api/v1/messages", timeout=10)
        if r_mp.status_code == 200:
            payload = r_mp.json()
            messages = payload.get("messages", []) if isinstance(payload, dict) else payload
            for msg in messages:
                raw_msg = _decode_blob(str(msg))
                if email.lower() in raw_msg.lower():
                    match = pattern.search(raw_msg)
                    if match:
                        return match.group(1), match.group(2)
                    msg_id = msg.get("ID") if isinstance(msg, dict) else None
                    if msg_id:
                        detail = requests.get(
                            f"{MAILHOG_URL}/api/v1/message/{msg_id}", timeout=10
                        )
                        if detail.status_code == 200:
                            decoded_detail = _decode_blob(detail.text)
                            match = pattern.search(decoded_detail)
                            if match:
                                return match.group(1), match.group(2)
        time.sleep(1)

    return None, None


def test_tc_f4_01_valid_vin_and_pin_adds_vehicle(registered_user, login):
    """TC-F4-01: adding a vehicle with valid VIN and PIN from MailHog/Mailpit succeeds."""
    email = registered_user["email"]
    headers = _auth_headers(registered_user, login)

    vin, pincode = _wait_for_vehicle_details(email)
    if not vin or not pincode:
        # Vérifie si crAPI n'envoie pas le mail véhicule sur un signup API direct
        vehicles_resp = requests.get(
            f"{BASE_URL}/identity/api/v2/vehicle/vehicles",
            headers=headers,
            timeout=20,
            verify=VERIFY_SSL,
        )
        pytest.skip(
            f"No VIN/PIN email received in MailHog for {email} "
            f"(GET /vehicles status={vehicles_resp.status_code})"
        )

    response = requests.post(
        f"{BASE_URL}/identity/api/v2/vehicle/add_vehicle",
        json={"vin": vin, "pincode": pincode},
        headers=headers,
        timeout=20,
        verify=VERIFY_SSL,
    )
    assert response.status_code == 200


def test_tc_f4_02_wrong_pin_refused(registered_user, login):
    """TC-F4-02: adding a vehicle with a wrong PIN is refused."""
    headers = _auth_headers(registered_user, login)
    response = requests.post(
        f"{BASE_URL}/identity/api/v2/vehicle/add_vehicle",
        json={"vin": "7714S983EDL31M15L", "pincode": "0000"},
        headers=headers,
        timeout=20,
        verify=VERIFY_SSL,
    )
    assert response.status_code in (400, 403, 404)


def test_tc_f4_03_invalid_vin_refused(registered_user, login):
    """TC-F4-03: adding a vehicle with an unknown VIN is refused."""
    headers = _auth_headers(registered_user, login)
    response = requests.post(
        f"{BASE_URL}/identity/api/v2/vehicle/add_vehicle",
        json={"vin": "INVALIDVIN0000000", "pincode": "1234"},
        headers=headers,
        timeout=20,
        verify=VERIFY_SSL,
    )
    assert response.status_code in (400, 403, 404)