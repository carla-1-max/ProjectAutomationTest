"""F4 Add vehicle - API tests (TC-F4-02, TC-F4-03)."""
import requests

from conftest import BASE_URL, VALID_PASSWORD, VERIFY_SSL


def _auth_headers(registered_user, login):
    resp = login(registered_user["email"], VALID_PASSWORD)
    assert resp.status_code == 200
    token = resp.json()["token"]
    return {"Authorization": f"Bearer {token}"}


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