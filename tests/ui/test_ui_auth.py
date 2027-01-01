# Author: RB
"""UI tests with Playwright for the crAPI web app: sign up (F1) and login (F2).

crAPI must be running (http://localhost:8888 by default).
Run:  python -m pytest tests/ui -v
Watch the browser:  HEADED=1 python -m pytest tests/ui -v
A screenshot of the final screen of each test is saved in reports/ui-screenshots/.
"""
import os
import random
import re
import uuid
from pathlib import Path

import pytest
import requests
from playwright.sync_api import expect, sync_playwright

BASE_URL = os.getenv("CRAPI_BASE_URL", "http://localhost:8888")
VALID_PASSWORD = "Test@1234"  # test password for the local crAPI only
SCREENSHOT_DIR = Path("reports/ui-screenshots")


def new_user(password=VALID_PASSWORD):
    """Sign-up data with a unique email and a phone number the web form accepts."""
    return {
        "name": "Roaa Test",
        "email": f"ui.{uuid.uuid4().hex[:10]}@example.com",
        "number": "".join(random.choices("0123456789", k=10)),
        "password": password,
    }


def create_account_via_api(user):
    """Create the account through the API so login tests start from a known user."""
    response = requests.post(
        f"{BASE_URL}/identity/api/auth/signup", json=user, timeout=20, verify=False
    )
    assert response.status_code == 200, response.text


# ---------- Fixtures ----------

@pytest.fixture(scope="module")
def browser():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=not os.getenv("HEADED"))
        yield browser
        browser.close()


@pytest.fixture
def page(browser, request):
    context = browser.new_context(ignore_https_errors=True)
    page = context.new_page()
    page.set_default_timeout(15000)
    yield page
    SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
    page.screenshot(path=SCREENSHOT_DIR / f"{request.node.name}.png", full_page=True)
    context.close()


def submit(page):
    """Click the form's submit button (the navbar also has Login/Signup buttons)."""
    page.locator("form button[type=submit]").click()


def fill_login(page, email, password):
    page.goto(f"{BASE_URL}/login")
    page.get_by_placeholder("Email").fill(email)
    page.get_by_placeholder("Password").fill(password)
    submit(page)


def fill_signup(page, user, confirm=None):
    page.goto(f"{BASE_URL}/signup")
    page.get_by_placeholder("Full Name").fill(user["name"])
    page.get_by_placeholder("Email").fill(user["email"])
    page.get_by_placeholder("Phone No.").fill(user["number"])
    page.get_by_placeholder("Password", exact=True).fill(user["password"])
    page.get_by_placeholder("Re-enter Password").fill(confirm or user["password"])
    submit(page)


# ---------- F1 Sign up ----------

def test_ui_f1_01_valid_signup(page):
    """UI-F1-01: a valid sign-up shows the Success window, then OK goes to the login page."""
    fill_signup(page, new_user())
    expect(page.locator(".ant-modal-confirm-title")).to_have_text("Success")
    page.get_by_role("button", name="OK").click()
    expect(page).to_have_url(re.compile(r"/login$"))


def test_ui_f1_02_passwords_do_not_match(page):
    """UI-F1-02: different passwords are refused by the form before anything is sent."""
    fill_signup(page, new_user(), confirm="Other@1234")
    expect(page.get_by_text("Passwords do not match!")).to_be_visible()
    expect(page).to_have_url(re.compile(r"/signup$"))


def test_ui_f1_03_weak_password(page):
    """UI-F1-03: a password that breaks the rules shows the password rules message."""
    fill_signup(page, new_user(password="Te@1"))
    expect(page.get_by_text("Password should contain at least one digit")).to_be_visible()
    expect(page).to_have_url(re.compile(r"/signup$"))


# ---------- F2 Login ----------

def test_ui_f2_01_valid_login(page):
    """UI-F2-01: valid credentials open the dashboard."""
    user = new_user()
    create_account_via_api(user)
    fill_login(page, user["email"], user["password"])
    expect(page).to_have_url(re.compile(r"/dashboard$"))


def test_ui_f2_02_wrong_password(page):
    """UI-F2-02: a wrong password shows an error and stays on the login page."""
    user = new_user()
    create_account_via_api(user)
    fill_login(page, user["email"], "Wrong@1234")
    expect(page.locator(".error-message")).to_be_visible()
    expect(page).to_have_url(re.compile(r"/login$"))


def test_ui_f2_03_dashboard_needs_login(page):
    """UI-F2-03: opening the dashboard without logging in sends the user to the login page."""
    page.goto(f"{BASE_URL}/dashboard")
    expect(page).to_have_url(re.compile(r"/login$"))
