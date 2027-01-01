Feature: Community forum posting
  As a logged-in user
  I want to publish a post in the community forum
  So that other members can read it

  Scenario: A logged-in user publishes a post in the community forum
    Given a logged-in user "carla@example.com"
    When the user publishes a post with title "Hello" and body "First community message"
    Then the post should be published
    And the forum should contain 1 post by "carla@example.com"