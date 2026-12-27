# Author: CN
"""F1 Sign up - API tests (manual cases TC-F1-01 to TC-F1-06)."""
import pytest

from conftest import new_user


def test_tc_f1_01_valid_signup(signup):
    """TC-F1-01: valid data creates an account."""
    response = signup(new_user())
    assert response.status_code == 200
    assert "registered successfully" in response.json()["message"]


def test_tc_f1_02_duplicate_email(signup):
    """TC-F1-02: an email that is already registered is refused."""
    user = new_user()
    assert signup(user).status_code == 200
    second = new_user()
    second["email"] = user["email"]
    response = signup(second)
    assert response.status_code == 403
    assert "Email already registered" in response.json()["message"]


@pytest.mark.xfail(strict=True, reason="DEF-11: server accepts a password without capital letter")
def test_tc_f1_03_password_without_uppercase(signup):
    """TC-F1-03: a password without a capital letter must be refused."""
    response = signup(new_user(password="test@1234"))
    assert response.status_code == 400


def test_tc_f1_04_password_too_short(signup):
    """TC-F1-04: a 4-character password is refused."""
    response = signup(new_user(password="Te@1"))
    assert response.status_code == 400
    assert response.json()["message"] == "Validation failed"


@pytest.mark.xfail(strict=True, reason="DEF-11: server accepts the character ^ in a password")
def test_tc_f1_05_disallowed_special_character(signup):
    """TC-F1-05: a password with ^ must be refused."""
    response = signup(new_user(password="Test^1234"))
    assert response.status_code == 400


def test_tc_f1_06_name_too_short(signup):
    """TC-F1-06: a 2-character name is refused, and the server names the field."""
    response = signup(new_user(name="la"))
    assert response.status_code == 400
    assert "'name'" in response.json()["details"]