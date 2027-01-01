"""Règles métier isolées pour l'exercice TDD (T1, T2, T3)."""

MIN_ORDER_QUANTITY = 1
MAX_ORDER_QUANTITY = 10
MIN_COUPON_AMOUNT = 0
DEFAULT_MIN_PROBLEM_DETAILS_LENGTH = 10


def _ensure_real_number(value: int | float, field_name: str) -> None:
    """Lève une TypeError si la valeur est un booléen ou n'est pas un nombre."""
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise TypeError(f"{field_name} must be a number")


def validate_order_quantity(quantity: int) -> int:
    """Valide une quantité de commande (attendu : entier entre 1 et 10)."""
    if isinstance(quantity, bool) or not isinstance(quantity, int):
        raise TypeError("quantity must be an int")
    if not MIN_ORDER_QUANTITY <= quantity <= MAX_ORDER_QUANTITY:
        raise ValueError(
            f"quantity must be between {MIN_ORDER_QUANTITY} and {MAX_ORDER_QUANTITY}"
        )
    return quantity


def validate_coupon_amount(amount: int | float) -> int | float:
    """Valide un montant de coupon (attendu : nombre strictement positif)."""
    _ensure_real_number(amount, "amount")
    if amount <= MIN_COUPON_AMOUNT:
        raise ValueError("amount must be strictly positive")
    return amount


def validate_problem_details(
    details: str, min_length: int = DEFAULT_MIN_PROBLEM_DETAILS_LENGTH
) -> str:
    """Valide une description problem_details (longueur minimale après strip)."""
    if isinstance(details, bool) or not isinstance(details, str):
        raise TypeError("details must be a string")
    if len(details.strip()) < min_length:
        raise ValueError(f"details must be at least {min_length} characters long")
    return details