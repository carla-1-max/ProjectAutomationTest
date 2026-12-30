# Author: CN
"""Shared helpers for the crAPI API tests (F1 sign up, F2 login)."""
import random
import uuid

import pytest
import requests

BASE_URL = "http://localhost:8888"
AUTH_URL = f"{BASE_URL}/identity/api/auth"
VALID_PASSWORD = "Test@1234"  # test password for the local crAPI only
VERIFY_SSL = False  # local crAPI, no certificate check needed


def new_user(password=VALID_PASSWORD, name="Cindia"):
    """Return sign-up data with a unique email and phone number."""
    return {
        "name": name,
        "email": f"api.{uuid.uuid4().hex[:10]}@example.com",
        "number": "06" + "".join(random.choices("0123456789", k=8)),
        "password": password,
    }


@pytest.fixture
def signup():
    def _signup(user):
        return requests.post(f"{AUTH_URL}/signup", json=user, timeout=20)
    return _signup


@pytest.fixture
def login():
    def _login(email, password):
        return requests.post(
            f"{AUTH_URL}/login",
            json={"email": email, "password": password},
            timeout=20,
        )
    return _login


@pytest.fixture
def registered_user(signup):
    """A freshly created account that tests can log in with."""
    user = new_user()
    assert signup(user).status_code == 200
    return user