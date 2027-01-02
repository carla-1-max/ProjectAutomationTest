# Author: RB
"""F8 Mechanic service request - API tests (TC-F8-01 to TC-F8-03) and checks of DEF-08, DEF-14, DEF-15.

The web page sends the request to the workshop service (contact_mechanic), which
forwards it to the mechanic API (receive_report). Inside Docker the workshop service
reaches that API through the crapi-web container, so the tests pass that address as
mechanic_api (change it with the MECHANIC_API_URL variable if needed).
A vehicle is needed first: its VIN and PIN are read from the welcome e-mail in MailHog,
with the helper already written for F4.
"""
import os

import pytest
import requests

from conftest import BASE_URL, VERIFY_SSL, new_user
from test_f4_add_vehicle import _wait_for_vehicle_details

WORKSHOP_URL = f"{BASE_URL}/workshop/api"
MECHANIC_API_URL = os.getenv(
    "MECHANIC_API_URL", "http://crapi-web/workshop/api/mechanic/receive_report"
)


def logged_in_user_with_vehicle(signup, login):
    """Create an account, log in and add the vehicle sent by e-mail. Returns (headers, vin)."""
    user = new_user()
    assert signup(user).status_code == 200
    response = login(user["email"], user["password"])
    assert response.status_code == 200
    headers = {"Authorization": f"Bearer {response.json()['token']}"}

    vin, pincode = _wait_for_vehicle_details(user["email"])
    assert vin and pincode, "welcome e-mail with VIN and PIN not found in MailHog"
    added = requests.post(
        f"{BASE_URL}/identity/api/v2/vehicle/add_vehicle",
        json={"vin": vin, "pincode": pincode},
        headers=headers,
        timeout=20,
        verify=VERIFY_SSL,
    )
    assert added.status_code == 200
    return headers, vin


@pytest.fixture
def owner(signup, login):
    return logged_in_user_with_vehicle(signup, login)


def first_mechanic_code(headers):
    response = requests.get(f"{WORKSHOP_URL}/mechanic", headers=headers, timeout=20, verify=VERIFY_SSL)
    assert response.status_code == 200
    return response.json()["mechanics"][0]["mechanic_code"]


def contact_mechanic(headers, vin, problem_details="The engine makes a loud noise when starting"):
    """Same request as the Contact Mechanic page."""
    return requests.post(
        f"{WORKSHOP_URL}/merchant/contact_mechanic",
        json={
            "mechanic_code": first_mechanic_code(headers),
            "problem_details": problem_details,
            "vin": vin,
            "mechanic_api": MECHANIC_API_URL,
            "repeat_request_if_failed": False,
            "number_of_repeats": 1,
        },
        headers=headers,
        timeout=30,
        verify=VERIFY_SSL,
    )


def service_requests_of(headers, vin):
    response = requests.get(
        f"{WORKSHOP_URL}/merchant/service_requests/{vin}", headers=headers, timeout=20, verify=VERIFY_SSL
    )
    assert response.status_code == 200
    return response.json()["service_requests"]


# ---------- Manual cases ----------

def test_tc_f8_01_send_service_request(owner):
    """TC-F8-01: a service request for the user's own vehicle is created."""
    headers, vin = owner
    response = contact_mechanic(headers, vin)
    assert response.status_code == 200, response.text
    answer = response.json()["response_from_mechanic_api"]
    assert answer["sent"] is True
    assert isinstance(answer["id"], int)


def test_tc_f8_02_service_request_listed(owner):
    """TC-F8-02: the new request is listed for the vehicle with the status 'pending'."""
    headers, vin = owner
    request_id = contact_mechanic(headers, vin).json()["response_from_mechanic_api"]["id"]
    listed = {r["id"]: r for r in service_requests_of(headers, vin)}
    assert request_id in listed
    assert listed[request_id]["status"] == "pending"
    assert listed[request_id]["problem_details"] == "The engine makes a loud noise when starting"


@pytest.mark.xfail(strict=True, reason="DEF-15: unknown VIN answered with a server error page instead of 4xx")
def test_tc_f8_03_unknown_vehicle_refused(owner):
    """TC-F8-03: a request for a VIN that does not exist is refused with a 4xx error."""
    headers, _ = owner
    response = contact_mechanic(headers, "UNKNOWNVIN0000000")
    assert 400 <= response.status_code < 500, response.text


@pytest.mark.xfail(strict=True, reason="DEF-14: a service request is accepted for another user's vehicle")
def test_tc_f8_03_vehicle_of_another_user_refused(owner, signup, login):
    """TC-F8-03 (second form of the step): a request for a vehicle that belongs to another user is refused."""
    headers, _ = owner
    _, other_vin = logged_in_user_with_vehicle(signup, login)
    response = contact_mechanic(headers, other_vin)
    assert 400 <= response.status_code < 500, response.text


# ---------- Suspected defect found by code reading ----------
# TC-F8-03 found DEF-14 and DEF-15 on 02/01/2027 (both forms of the case failed); they are marked xfail above.

@pytest.mark.xfail(strict=True, reason="DEF-08: no minimum length on problem_details")
def test_def_08_problem_details_too_short(owner):
    """DEF-08: a 3-character description must be refused (400), as rule T3 says."""
    headers, vin = owner
    response = contact_mechanic(headers, vin, problem_details="abc")
    assert response.status_code == 400


@pytest.mark.xfail(strict=True, reason="DEF-08: no maximum length check on problem_details (model limit 500)")
def test_def_08_problem_details_too_long(owner):
    """DEF-08: a 600-character description must be refused with 400, not accepted or answered with a server error."""
    headers, vin = owner
    response = contact_mechanic(headers, vin, problem_details="x" * 600)
    assert response.status_code == 400
