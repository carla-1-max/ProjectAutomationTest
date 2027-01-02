# Author: RB
"""F5 Shop and orders - API tests (TC-F5-01 to TC-F5-03) and checks of DEF-01, DEF-05, DEF-06, DEF-07.

Every new account starts with a credit of 100. Each test uses its own new account.
Tests marked xfail(strict=True) describe the behaviour we expect; they fail today
because of the defect named in the reason, and turn red if the defect is fixed.
"""
import pytest
import requests

from conftest import BASE_URL, VERIFY_SSL

SHOP_URL = f"{BASE_URL}/workshop/api/shop"
STARTING_CREDIT = 100.0


@pytest.fixture
def auth_headers(registered_user, login):
    """Authorization header of a freshly created and logged-in account."""
    response = login(registered_user["email"], registered_user["password"])
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['token']}"}


def get_shop(headers):
    """Return (products, credit) as the shop page shows them."""
    response = requests.get(f"{SHOP_URL}/products", headers=headers, timeout=20, verify=VERIFY_SSL)
    assert response.status_code == 200
    data = response.json()
    return data["products"], float(data["credit"])


def cheapest_product(headers):
    products, _ = get_shop(headers)
    assert products, "the shop has no product"
    return min(products, key=lambda p: float(p["price"]))


def place_order(headers, product_id, quantity):
    return requests.post(
        f"{SHOP_URL}/orders",
        json={"product_id": product_id, "quantity": quantity},
        headers=headers,
        timeout=20,
        verify=VERIFY_SSL,
    )


# ---------- Manual cases ----------

def test_tc_f5_01_buy_with_enough_credit(auth_headers):
    """TC-F5-01: an order is created and the credit goes down by the product price."""
    product = cheapest_product(auth_headers)
    price = float(product["price"])
    _, credit_before = get_shop(auth_headers)
    assert credit_before == STARTING_CREDIT

    response = place_order(auth_headers, product["id"], 1)
    assert response.status_code == 200
    assert response.json()["message"] == "Order sent successfully."

    _, credit_after = get_shop(auth_headers)
    assert credit_after == pytest.approx(credit_before - price)


def test_tc_f5_02_buy_with_insufficient_credit(auth_headers):
    """TC-F5-02: when the credit is lower than the price, the order is refused and the credit does not change."""
    product = cheapest_product(auth_headers)
    price = float(product["price"])
    # Spend the credit until what is left is lower than one unit price
    quantity = int(STARTING_CREDIT // price)
    assert place_order(auth_headers, product["id"], quantity).status_code == 200
    _, credit_before = get_shop(auth_headers)
    assert credit_before < price

    response = place_order(auth_headers, product["id"], 1)
    assert response.status_code == 400
    assert "Insufficient Balance" in response.json()["message"]

    _, credit_after = get_shop(auth_headers)
    assert credit_after == pytest.approx(credit_before)


def test_tc_f5_03_order_in_history(auth_headers):
    """TC-F5-03: the new order is listed with the right product, quantity and status."""
    product = cheapest_product(auth_headers)
    order_id = place_order(auth_headers, product["id"], 2).json()["id"]

    response = requests.get(f"{SHOP_URL}/orders/all", headers=auth_headers, timeout=20, verify=VERIFY_SSL)
    assert response.status_code == 200
    orders = {o["id"]: o for o in response.json()["orders"]}
    assert order_id in orders
    assert orders[order_id]["product"]["id"] == product["id"]
    assert orders[order_id]["quantity"] == 2
    assert orders[order_id]["status"] == "delivered"


# ---------- Suspected defects found by code reading ----------

@pytest.mark.xfail(strict=True, reason="DEF-01: order details readable without authentication")
def test_def_01_order_details_need_a_token(auth_headers):
    """DEF-01: reading an order without a token must be refused (401)."""
    product = cheapest_product(auth_headers)
    order_id = place_order(auth_headers, product["id"], 1).json()["id"]
    response = requests.get(f"{SHOP_URL}/orders/{order_id}", timeout=20, verify=VERIFY_SSL)
    assert response.status_code == 401


@pytest.mark.xfail(strict=True, reason="DEF-05: credit can become negative with a large quantity")
def test_def_05_large_quantity_cannot_make_credit_negative(auth_headers):
    """DEF-05: an order that costs more than the credit must be refused, and the credit must never go below 0."""
    product = cheapest_product(auth_headers)
    price = float(product["price"])
    quantity = int(STARTING_CREDIT // price) + 10   # total price clearly above the credit
    response = place_order(auth_headers, product["id"], quantity)
    _, credit_after = get_shop(auth_headers)
    assert response.status_code == 400
    assert credit_after >= 0


@pytest.mark.xfail(strict=True, reason="DEF-06: order with quantity 0 is accepted")
def test_def_06_quantity_zero_refused(auth_headers):
    """DEF-06: an order with quantity 0 must be refused (400)."""
    product = cheapest_product(auth_headers)
    response = place_order(auth_headers, product["id"], 0)
    assert response.status_code == 400


@pytest.mark.xfail(strict=True, reason="DEF-07: quantity changed without recalculating the credit")
def test_def_07_changing_quantity_updates_credit(auth_headers):
    """DEF-07: changing the quantity of an order must either be refused or change the credit."""
    product = cheapest_product(auth_headers)
    order_id = place_order(auth_headers, product["id"], 1).json()["id"]
    _, credit_before = get_shop(auth_headers)

    response = requests.put(
        f"{SHOP_URL}/orders/{order_id}",
        json={"quantity": 5},
        headers=auth_headers,
        timeout=20,
        verify=VERIFY_SSL,
    )
    _, credit_after = get_shop(auth_headers)
    assert response.status_code >= 400 or credit_after != pytest.approx(credit_before)
