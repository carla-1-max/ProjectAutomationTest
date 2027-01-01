Feature: User sign up and login
  As a new user
  I want to register with a valid password and log in
  So that I can access my account

  Scenario: A new user signs up with a valid password, then logs in
    Given a clean authentication service
    When the user signs up with email "carla@example.com" and password "StrongPassword123!"
    And the user logs in with email "carla@example.com" and password "StrongPassword123!"
    Then the registration should succeed
    And the user should receive an active session token