"""F4 Add vehicle - API tests (TC-F4-01, TC-F4-02, TC-F4-03)."""
import base64
import json
import os
import quopri
import re
import time
import html

import pytest
import requests
import email.policy

from conftest import BASE_URL, VALID_PASSWORD, VERIFY_SSL

MAILHOG_URL = os.getenv("MAILHOG_URL", "http://127.0.0.1:8025")
MAILHOG_WAIT_TIMEOUT = float(os.getenv("MAILHOG_WAIT_TIMEOUT", "45"))
MAILHOG_POLL_INTERVAL = float(os.getenv("MAILHOG_POLL_INTERVAL", "2"))


def _auth_headers(registered_user, login):
    resp = login(registered_user["email"], VALID_PASSWORD)
    assert resp.status_code == 200
    token = resp.json()["token"]
    return {"Authorization": f"Bearer {token}"}


def _decode_blob(raw_text):
    qp_decoded = quopri.decodestring(
        raw_text.encode("utf-8", errors="ignore")
    ).decode("utf-8", errors="ignore")

    b64_chunks = []
    for match in re.findall(r"[A-Za-z0-9+/=]{24,}", raw_text):
        try:
            padded = match + "=" * (-len(match) % 4)
            decoded = base64.b64decode(padded, validate=False).decode(
                "utf-8", errors="ignore"
            )
            if any(k in decoded.lower() for k in ("vin", "pin", "vehicle", "welcome")):
                b64_chunks.append(decoded)
        except Exception:
            continue

    return "\n".join([raw_text, qp_decoded, *b64_chunks])


def _extract_vin_and_pin(blob):
    vin_match = re.search(
        r"\bVIN\b[^A-Z0-9\n]{0,20}([A-Z0-9]{10,20})", blob, re.IGNORECASE
    )
    pin_match = re.search(
        r"\bPin(?:\s*code)?\b[^0-9\n]{0,20}(\d{4})", blob, re.IGNORECASE
    )
    if vin_match and pin_match:
        return vin_match.group(1), pin_match.group(1) if False else pin_match.group(1)
    combined = re.search(
        r"VIN[^A-Z0-9]*([A-Z0-9]{10,20}).*?Pin(?:\s*code)?[^0-9]*(\d{4})",
        blob,
        re.IGNORECASE | re.DOTALL,
    )
    if combined:
        return combined.group(1), combined.group(2)
    return None, None

def _message_text(item):
    """Readable text of a MailHog message.

    Reads the raw message (Raw.Data): on GitHub Actions the Content.Body field
    is empty, while the raw message always holds the full e-mail. The email
    module decodes it whatever its encoding (quoted-printable, base64) or structure.
    """
    if not isinstance(item, dict):
        return ""
    raw = item.get("Raw", {}).get("Data", "")
    parts = []
    if raw:
        msg = email.message_from_string(raw, policy=email.policy.default)
        for part in msg.walk():
            if part.get_content_maintype() == "text":
                parts.append(part.get_content())
    if not parts:
        body = item.get("Content", {}).get("Body", "")
        parts.append(
            quopri.decodestring(body.encode("utf-8", errors="ignore")).decode(
                "utf-8", errors="ignore"
            )
        )
    text = html.unescape(re.sub(r"<[^>]+>", " ", " ".join(parts)))
    return re.sub(r"\s+", " ", text)

def _get_json_safe(url, timeout=10):
    try:
        resp = requests.get(url, timeout=timeout)
        if resp.status_code == 200:
            return resp.json(), resp.text
    except requests.RequestException:
        return None, ""
    return None, ""


def _wait_for_vehicle_details(email, timeout=MAILHOG_WAIT_TIMEOUT, interval=MAILHOG_POLL_INTERVAL):
    """Poll MailHog/Mailpit for the welcome email containing VIN and Pincode."""
    deadline = time.monotonic() + timeout
    target_email = email.lower()

    while time.monotonic() < deadline:
        # MailHog API v2
        payload, _ = _get_json_safe(f"{MAILHOG_URL}/api/v2/messages", timeout=10)
        if isinstance(payload, dict):
            for item in payload.get("items", []):
                raw = _decode_blob(json.dumps(item, ensure_ascii=False))
                if target_email in raw.lower():
                    vin, pincode = _extract_vin_and_pin(_message_text(item))
                    if not (vin and pincode):
                        vin, pincode = _extract_vin_and_pin(raw)
                    if vin and pincode:
                        return vin, pincode

        # Fallback Mailpit / MailHog API v1
        payload_mp, _ = _get_json_safe(f"{MAILHOG_URL}/api/v1/messages", timeout=10)
        if payload_mp is not None:
            messages = (
                payload_mp.get("messages", [])
                if isinstance(payload_mp, dict)
                else payload_mp
            )
            for msg in messages:
                raw_msg = _decode_blob(json.dumps(msg, ensure_ascii=False))
                if target_email in raw_msg.lower():
                    vin, pincode = _extract_vin_and_pin(raw_msg)
                    if vin and pincode:
                        return vin, pincode
                    msg_id = msg.get("ID") if isinstance(msg, dict) else None
                    if msg_id:
                        _, detail_text = _get_json_safe(
                            f"{MAILHOG_URL}/api/v1/message/{msg_id}", timeout=10
                        )
                        if detail_text:
                            vin, pincode = _extract_vin_and_pin(
                                _decode_blob(detail_text)
                            )
                            if vin and pincode:
                                return vin, pincode

        remaining = deadline - time.monotonic()
        if remaining <= 0:
            break
        time.sleep(min(interval, remaining))

    return None, None


def test_tc_f4_01_valid_vin_and_pin_adds_vehicle(registered_user, login):
    """TC-F4-01: adding a vehicle with valid VIN and PIN from MailHog/Mailpit succeeds."""
    email = registered_user["email"]
    headers = _auth_headers(registered_user, login)

    vin, pincode = _wait_for_vehicle_details(email)
    if not vin or not pincode:
        vehicles_resp = requests.get(
            f"{BASE_URL}/identity/api/v2/vehicle/vehicles",
            headers=headers,
            timeout=20,
            verify=VERIFY_SSL,
        )
        pytest.fail(
            f"No VIN/PIN email received in MailHog within {MAILHOG_WAIT_TIMEOUT}s "
            f"for {email} (GET /vehicles status={vehicles_resp.status_code})"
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
