"""Step definitions for BDD scenarios (isolated, no Docker required)."""
from dataclasses import dataclass
from pathlib import Path
import pytest
from pytest_bdd import given, parsers, scenarios, then, when

FEATURES_DIR = Path(__file__).resolve().parents[1] / "features"

scenarios(
    str(FEATURES_DIR / "signup_login.feature"),
    str(FEATURES_DIR / "purchase_credit.feature"),
    str(FEATURES_DIR / "community_post.feature"),
)


@dataclass
class AuthState:
    users: dict[str, str]
    signed_up: bool = False
    token: str | None = None


@dataclass
class ShopState:
    balance: float = 0.0
    last_ok: bool = False
    last_error: str | None = None


@dataclass
class ForumState:
    logged_in_user: str | None = None
    posts: list[tuple[str, str, str]] = None

    def __post_init__(self):
        if self.posts is None:
            self.posts = []


@pytest.fixture
def auth_state():
    return AuthState(users={})


@pytest.fixture
def shop_state():
    return ShopState()


@pytest.fixture
def forum_state():
    return ForumState()


# --- Signup & Login ---
@given("a clean authentication service")
def clean_auth(auth_state):
    auth_state.users.clear()
    auth_state.signed_up = False
    auth_state.token = None


@when(parsers.parse('the user signs up with email "{email}" and password "{password}"'))
def sign_up(auth_state, email, password):
    if len(password) >= 8 and "@" in email:
        auth_state.users[email] = password
        auth_state.signed_up = True


@when(parsers.parse('the user logs in with email "{email}" and password "{password}"'))
def log_in(auth_state, email, password):
    if auth_state.users.get(email) == password:
        auth_state.token = f"token-{email}"


@then("the registration should succeed")
def check_registration(auth_state):
    assert auth_state.signed_up is True


@then("the user should receive an active session token")
def check_token(auth_state):
    assert auth_state.token is not None


# --- Purchase & Credit ---
@given(parsers.parse("a user with credit balance {balance:f}"))
def user_with_balance(shop_state, balance):
    shop_state.balance = balance


@when(parsers.parse("the user buys a product costing {cost:f}"))
def buy_product_ok(shop_state, cost):
    if shop_state.balance >= cost:
        shop_state.balance -= cost
        shop_state.last_ok = True
    else:
        shop_state.last_ok = False
        shop_state.last_error = "insufficient_credit"


@when(parsers.parse("the user tries to buy a product costing {cost:f}"))
def buy_product_try(shop_state, cost):
    buy_product_ok(shop_state, cost)


@then("the purchase should succeed")
def check_purchase_ok(shop_state):
    assert shop_state.last_ok is True


@then("the purchase should be refused with insufficient credit")
def check_purchase_refused(shop_state):
    assert shop_state.last_ok is False
    assert shop_state.last_error == "insufficient_credit"


@then(parsers.parse("the remaining credit balance should be {expected:f}"))
def check_balance(shop_state, expected):
    assert shop_state.balance == pytest.approx(expected)


# --- Community Post ---
@given(parsers.parse('a logged-in user "{email}"'))
def logged_in_user(forum_state, email):
    forum_state.logged_in_user = email


@when(parsers.parse('the user publishes a post with title "{title}" and body "{body}"'))
def publish_post(forum_state, title, body):
    assert forum_state.logged_in_user is not None
    forum_state.posts.append((forum_state.logged_in_user, title, body))


@then("the post should be published")
def check_post_published(forum_state):
    assert len(forum_state.posts) >= 1


@then(parsers.parse('the forum should contain {count:d} post by "{email}"'))
def check_posts_by_user(forum_state, count, email):
    matching = [p for p in forum_state.posts if p[0] == email]
    assert len(matching) == count