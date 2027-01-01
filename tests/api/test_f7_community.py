# Author: CN
"""API tests for F7 Community forum (TC-F7-01 to TC-F7-03)."""
import uuid

import pytest
import requests

from conftest import BASE_URL, VERIFY_SSL

COMMUNITY_URL = f"{BASE_URL}/community/api/v2/community"


@pytest.fixture
def auth_headers(registered_user, login):
    """Authorization header of a freshly created and logged-in account."""
    response = login(registered_user["email"], registered_user["password"])
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['token']}"}


def _create_post(headers, title=None):
    title = title or f"Test F7 {uuid.uuid4().hex[:8]}"
    response = requests.post(
        f"{COMMUNITY_URL}/posts",
        json={"title": title, "content": "Post created for an automated F7 test"},
        headers=headers,
        timeout=20,
        verify=VERIFY_SSL,
    )
    return title, response


def test_tc_f7_01_create_post(auth_headers):
    title, response = _create_post(auth_headers)
    assert response.status_code in (200, 201)

    recent = requests.get(
        f"{COMMUNITY_URL}/posts/recent",
        headers=auth_headers,
        timeout=20,
        verify=VERIFY_SSL,
    )
    assert recent.status_code == 200
    assert title in recent.text


def test_tc_f7_02_add_comment(auth_headers):
    _, response = _create_post(auth_headers)
    assert response.status_code in (200, 201)
    post_id = response.json()["id"]

    comment = f"Comment {uuid.uuid4().hex[:8]}"
    added = requests.post(
        f"{COMMUNITY_URL}/posts/{post_id}/comment",
        json={"content": comment},
        headers=auth_headers,
        timeout=20,
        verify=VERIFY_SSL,
    )
    assert added.status_code in (200, 201)

    post = requests.get(
        f"{COMMUNITY_URL}/posts/{post_id}",
        headers=auth_headers,
        timeout=20,
        verify=VERIFY_SSL,
    )
    assert post.status_code == 200
    assert comment in post.text


def test_tc_f7_03_read_forum_without_token():
    response = requests.get(
        f"{COMMUNITY_URL}/posts/recent",
        timeout=20,
        verify=VERIFY_SSL,
    )
    assert response.status_code == 401
    assert "Unauthorized" in response.text
    assert "posts" not in response.text
