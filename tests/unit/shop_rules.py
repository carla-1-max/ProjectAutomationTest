"""Règles métier isolées pour l'exercice TDD (T1, T2, T3)."""

MIN_ORDER_QUANTITY = 1
MAX_ORDER_QUANTITY = 10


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
    if isinstance(amount, bool) or not isinstance(amount, (int, float)):
        raise TypeError("amount must be a number")
    if amount <= 0:
        raise ValueError("amount must be strictly positive")
    return amount


def validate_problem_details(details: str, min_length: int = 10) -> str:
    """Valide une description problem_details (longueur minimale après strip)."""
    if isinstance(details, bool) or not isinstance(details, str):
        raise TypeError("details must be a string")
    if len(details.strip()) < min_length:
        raise ValueError(f"details must be at least {min_length} characters long")
    return details