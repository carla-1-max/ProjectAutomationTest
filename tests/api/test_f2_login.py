# Author: CN
"""F2 Login - API tests (manual cases TC-F2-01 to TC-F2-03)."""
import pytest


def test_tc_f2_01_valid_login(registered_user, login):
    """TC-F2-01: valid credentials return a token."""
    response = login(registered_user["email"], registered_user["password"])
    assert response.status_code == 200
    assert response.json()["token"]


def test_tc_f2_02_wrong_password(registered_user, login):
    """TC-F2-02: a wrong password is refused, no token."""
    response = login(registered_user["email"], "Wrong@1234")
    assert response.status_code == 401
    assert response.json()["token"] is None


def test_tc_f2_03_unknown_email(login):
    """TC-F2-03: an unknown email is refused, no token."""
    response = login("unknown.user@example.com", "Test@1234")
    assert response.status_code == 401
    assert response.json()["token"] is None


@pytest.mark.xfail(strict=True, reason="DEF-12: unknown email gets a different message")
def test_tc_f2_03_same_message_as_wrong_password(registered_user, login):
    """TC-F2-03: the API should not reveal whether an email exists."""
    wrong_password = login(registered_user["email"], "Wrong@1234").json()["message"]
    unknown_email = login("unknown.user@example.com", "Test@1234").json()["message"]
    assert wrong_password == unknown_email
    