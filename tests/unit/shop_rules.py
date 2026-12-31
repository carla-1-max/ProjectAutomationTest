"""Règles métier isolées pour l'exercice TDD (T1 : quantité boutique)."""


def validate_order_quantity(quantity: int) -> int:
    """Valide une quantité de commande (attendu : entier entre 1 et 10)."""
    if isinstance(quantity, bool) or not isinstance(quantity, int):
        raise TypeError("quantity must be an int")
    if not 1 <= quantity <= 10:
        raise ValueError("quantity must be between 1 and 10")
    return quantity

