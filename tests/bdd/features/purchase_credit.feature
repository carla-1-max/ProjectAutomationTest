Feature: Product purchase with account credit
  As a shopper
  I want to buy products only when my credit covers the total
  So that my balance stays consistent

  Scenario: A user buys a product with sufficient credit
    Given a user with credit balance 100.0
    When the user buys a product costing 40.0
    Then the purchase should succeed
    And the remaining credit balance should be 60.0

  Scenario: A user is refused with insufficient credit
    Given a user with credit balance 20.0
    When the user tries to buy a product costing 40.0
    Then the purchase should be refused with insufficient credit
    And the remaining credit balance should be 20.0